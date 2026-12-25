"""The last step after the films are made: show the user every title and caption, then upload or cancel. Nothing in between.

  python -B -X utf8 adapters/deliver.py RUN [RUN ...]                      the screen: every film with its title, caption and hashtags. Changes nothing.
  ... --title N "words"   ... --caption N "words"                          changes one film's title or caption, N is its number on the screen. The screen is shown again.
  ... --only 1,3,4                                                         with any form: only these films, by their numbers on the screen of the same runs.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --claim --yes "the user's words"
                                                                           writes the films into the team's list as built, so nobody makes the same ones.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --upload --yes "the user's words"
                                                                           checks every file, uploads, reads each one back, and marks the rows shared.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --cancel --yes "the user's words"
                                                                           uploads nothing. Rows claimed for these films and not uploaded are marked dropped.

Several runs are the parts of one order. The order's own name stands for all of them: its parts are read from its parts.json, and a part that
is missing or not finished is named. More than 10 films are shown as one list in groups, the films a person should look at first on top. Run the first form, show the user what it prints, and ask one thing: upload or cancel.
An upload takes exactly what the screen last showed: a film, title or caption that changed since is shown again first. Words that say no or wait upload nothing.
An upload cannot be undone and the team's list is other people's too, so --upload, --claim and --cancel each need the user's own words, typed
for this: no line in the brand's notes stands in for them. A film is only taken when its batch finished it. A row that is shared or posted is never
set back, a row dropped by a cancel is taken up again when the same films are claimed or uploaded after all, a row somebody else made is never touched, and no row is ever deleted.

Where it uploads to and under whose name comes from the brand's standing notes, one machine line (the notes are private, never in the repository):
  - deliver: {"made_by": "name", "uploader": "path to the upload script", "campaign": "its name", "campaign_id": "its id", "niche": "your list's word for its kind"}
The upload script is the team's own. It gets a list file (campaign, campaign_id, niche, folder, videos with key, platform, file, title, description,
realistic_ai_people). Called with the list alone it checks everything, uploads nothing and prints "dry run clean" when all is well; with --go it
uploads and writes one line per film to LIST.log.jsonl (key, asset_id, state "ready"); with --verify it reads everything back. Without "uploader"
in the notes this step only shows the screen and keeps the team's list.
The team's list is the file settings.json names under "registry" (JSON lines). When it lies in a git folder it is brought up to date first, and a
change to it is committed alone and pushed, the way that list's own rules ask. That folder must be clean of other unpushed work, or nothing is written.
"""
import json, re, subprocess, sys, time, unicodedata
from contextlib import ExitStack
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
import batch_ask, batch_guard, batch_judge as V, batch_parts, batch_past, posted, batch_remarks as M, core, paths

VIDEO = ".mp4"
SETTLE = 300  # seconds: the upload script refuses a file that changed in the last five minutes
RANK = dict(claimed=0, built=1, shared=2, posted=3)  # a row only ever moves up, or to dropped while it is not out yet


def gathered(names):
    """The name of a large order stands for its parts. Returns the runs to read, the names whose test mark counts, and what of an order is missing or was left out on the user's word."""
    names, runs, missing, skipped, orders = [core.identifier(n) for n in names], [], [], [], []
    for n in names:
        root = ROOT / "runs" / n
        if (root / "parts.json").is_file():
            orders.append(n); continue
        runs.append(n)
        main = str(((core.read(root / "request.json").get("order") or {}).get("part") if (root / "request.json").is_file() else "") or "")
        if main and (ROOT / "runs" / main / "parts.json").is_file(): orders.append(main)
    for main in dict.fromkeys(orders):
        picks = core.read(ROOT / "runs" / main / "formats.json")["picks"] if (ROOT / "runs" / main / "formats.json").is_file() else []
        off = [[p["platform"], p["source"], p["format"]] for p in picks if str(p.get("skip") or "").strip()]
        for part in core.read(ROOT / "runs" / main / "parts.json")["parts"]:
            run, about = part["run"], f"{part['run']} ({part['name']}, {part['videos']} films)"
            if part["pick"] in off:
                skipped.append(about); runs = [r for r in runs if r != run or run in names]
            elif main in names and (ROOT / "runs" / run / "batch/state.json").is_file():
                runs.append(run)
            elif run not in runs:
                missing.append(about + (": its films were never started" if not (ROOT / "runs" / run / "batch/state.json").is_file() else f": a part of {main} that was not named here"))
        agreed, planned = ROOT / "runs" / main / ".work/agreed.json", sum(p["videos"] for p in core.read(ROOT / "runs" / main / "parts.json")["parts"])
        typed = ROOT / "runs" / main / "order.json"  # raised there and not agreed yet: still said
        asked = max(sum(n for n in (d.get("videos") or {}).values() if type(n) is int) for d in ((core.read(agreed).get("order") or {}) if agreed.is_file() else {}, core.read(typed) if typed.is_file() else {}))
        if asked > planned: missing.append(f"{asked - planned} films of {main} have no format yet and were never started: order {main} asks which way")
    core.check(runs, "Nothing of this order is made yet: " + ", ".join(missing[:12]))
    return list(dict.fromkeys(runs)), list(dict.fromkeys([*names, *orders, *runs])), missing, skipped


FIRST = "nobody could watch it, or something in it is broken: look at it yourself first"
GROUPS = (FIRST, "two strangers stopped at the same thing", "a buyer or the brand's owner picked it as the one that puts off", "changed after its last viewer saw it",
          "the speech check did not hear every word", "one sample of each format", "the rest")

BEFORE = "told anew, and strangers liked the film from before better: that one goes out, unless the user wants the new one"


def group(row, seen):
    """The first group this film fits. `seen`: the formats that have their sample already."""
    said = row["said"]
    if any(M.starts(x, (V.UNSEEN, V.UNREAD, V.CARD, batch_ask.UNCHECKED)) for x in said) or V.broken(said) or row.get("moved"): return FIRST
    if any(M.starts(x, batch_guard.KEPT) for x in said): return BEFORE
    if any((M.record(x).get("said_by") or 0) >= 2 for x in said): return GROUPS[1]
    if any(str(x).startswith(("It puts a buyer off", "The brand's owner")) for x in row["seats"]): return GROUPS[2]
    if changed(row): return GROUPS[3]
    if any("the speech check recognised" in M.text(x) for x in said): return GROUPS[4]
    if row["template"] not in seen:
        seen.add(row["template"]); return GROUPS[5]
    return GROUPS[6]


def changed(row):
    """The file is not the one its last viewer saw. None: it was made before that was written down."""
    return None if row["viewing"] is None else not row["viewing"] or row["viewing"] != core.file_id(Path(row["file"]))


def films(names):
    """Every finished film of the runs, with what the team's list and the upload need, and the films that are not finished yet."""
    rows, waiting, brand = [], [], None
    team = getattr(paths, "REGISTRY", None)
    listed_ids = read_list(Path(team).read_text(encoding="utf-8").split("\n")) if team and Path(team).is_file() else {}
    for name in dict.fromkeys(core.identifier(n) for n in names):
        root = ROOT / "runs" / name
        state = root / "batch/state.json"
        core.check(state.is_file(), f"runs/{name} has no batch yet: its films must be made first")
        brief = core.read(root / "brief.json")
        core.check(brand in (None, brief["brand"]), "These runs are for different brands: deliver one brand at a time")
        brand = brief["brand"]
        made = core.read(state)["films"]
        bound = core.read(root / "binding.json").get("slots") or {} if (root / "binding.json").is_file() else {}
        waiting += [f"{name}/{slot} (never started)" for slot in bound if slot not in made]
        for slot, film in made.items():
            video = root / "films" / (slot + VIDEO)
            if film.get("state") != "done" or not video.is_file():
                waiting.append(f"{name}/{slot} (at: {film.get('state')})"); continue  # a film sent back to its writer may still have an old file lying there
            p = film.get("post") or {}  # the title and caption written for this version of the film, from the batch's own state
            up = root / "films/upload.json.log.jsonl"
            old = f"{re.sub(r'[^a-z0-9]+', '', brand.lower().split()[0])}-{name}-{slot}"  # how rows were named before: a film that went up under it keeps it, or it would go up twice
            new = f"{batch_past.mark(brand)}-{name}-{slot}"; sent = up.read_text(encoding="utf-8", errors="replace") if up.is_file() else ""
            key = new if f'"{new}"' in sent else old if old in listed_ids or f'"{old}"' in sent else new
            mine = core.read(root / "films/deliver-words.json").get(slot, {}) if (root / "films/deliver-words.json").is_file() else {}
            if mine.get("film") == core.file_id(video):  # the user's own words for this very film
                p = dict(p, **{k: mine[k] for k in ("title", "description") if k in mine})
            title = str(p.get("title") or film.get("title") or "").strip()
            core.check(title, f"runs/{name} {slot} has no title")
            try:
                fmt = core.read(root / slot / "slot.json")["direction"]
                fmt = next((str(fmt[s]) for s in ("fresh", "saved", "reference", "campaign") if fmt.get(s)), "format")
            except (OSError, KeyError, ValueError):
                fmt = "format"
            idea, tags = film.get("idea") or {}, [h for h in p.get("hashtags") or []][:3]
            rows.append(dict(moved=batch_parts.moved(root, brief, film), key=key, plain=not p.get("title"), run=name, slot=slot, platform=film.get("platform") or "instagram",
                             file=str(video), remarks=[x[:200] for x in M.texts(film.get("remarks"))], said=film.get("remarks") or [], seats=film.get("seats") or [], words_said=film.get("post_said") or "", seconds=film.get("seconds"), title=title, description=str(p.get("description") or ""), hashtags=tags, viewing=film.get("watched"),
                             template="other:" + re.sub(r"[^a-z0-9-]+", "-", fmt.lower()).strip("-"), concept=f"{idea.get('subject', '')}. {idea.get('turn', '')}".strip(". ")[:600] or title,
                             hook=next((b["say"] for b in film.get("beats", []) if b.get("say")), "") or title))
    core.check(rows, "No finished film in these runs" + (": " + ", ".join(waiting[:8]) if waiting else ""))
    return brand, rows, waiting


def near(rows, brand):
    """The team's list is read before the ideas are chosen, and once more here: others may have written a film like one of these into it since. A note for the person who decides, it stops nothing."""
    import batch
    own = [r["key"] for r in rows]; others = [x for x in batch_past.team(brand) if not any(f"({k})" in x for k in own)]
    found = {f"{r['run']}/{r['slot']}": batch.near(dict(title=r["title"], subject=r["concept"]), others, 1, .3) for r in rows}
    return {k: "looks like one the team has: " + v[0] for k, v in found.items() if v}


def lifelike(name):
    """True when a bought look shows people as if they were filmed: the platforms ask for that to be declared. Drawn, anime and toon people are not."""
    cfg = core.read(ROOT / "runs" / name / "batch.json") if (ROOT / "runs" / name / "batch.json").is_file() else {}
    look = " ".join(str(cfg.get(k) or "") for k in ("look", "art_style"))
    if str(cfg.get("way") or "") != "clips": return False
    look = re.sub(r"\b(not|no|never|without)( an?| the)? (cartoons?|anime|drawn|drawings?|animated|illustrat\w*|toon|3d)\b", " ", look, flags=re.I)  # "not a cartoon" names no drawn style
    if re.search(r"real(istic|ism)?\b|photo|footage|film(ed|ic)|cinematic|documentary|phone video|live.action|lifelike|hand.?held|camcorder|vlog|iphone|\b\d\d ?mm\b|\blens\b|\bdslr\b|real people", re.sub(r"\bnot (real\w*|photo\w*)", " ", look, flags=re.I), re.I): return True
    return not re.search(r"anime|cartoon|drawn|drawing|paint|\b2d\b|\bflat (design|colou?rs?|shapes?|style|art)|toon|clay|glossy|3d|illustrat|comic|sketch|vinyl|pixel|watercolou?r|manga|storybook|plasticine|puppet|felt|paper", look, re.I)  # nobody named a drawn style: declared, that costs nothing


def caption(row):
    """What goes out with the film. A Reel carries one text: title, caption and up to three hashtags. A Short keeps title and description apart."""
    tags = " ".join(row["hashtags"])
    if row["platform"] == "youtube":
        return row["title"][:100], " ".join(x for x in (row["description"], tags) if x)
    return re.sub(r"\s+", " ", " ".join(x for x in (row["title"], row["description"], tags) if x)).strip(), ""


def shown(row):
    """What the user saw of one film: the file itself and every word that goes out with it."""
    return core.digest([core.file_id(Path(row["file"])), row["platform"], *caption(row), *(row.get("moved") or [])])


def tests(names):
    """The runs among these that only test the skill: nothing of them ever goes out or into the team's list."""
    cards = {n: ROOT / "runs" / n / "batch.json" for n in names}
    invented = lambda n: (ROOT / "runs" / n / "brief.json").is_file() and core.read(ROOT / "runs" / n / "brief.json").get("made_up")  # an example brand is a test whatever its batch.json says
    return [n for n, card in cards.items() if card.is_file() and core.is_test(core.read(card)) or invented(n)]


def screen_file(name):
    return ROOT / "runs" / name / "films/deliver-screen.json"


def last_screen(names):
    """The last screen the user saw, when it was one of exactly these runs. It lies beside the films of each of them."""
    docs = [core.read(screen_file(n)) if screen_file(n).is_file() else {} for n in names]
    return docs[0] if docs and all(d == docs[0] and sorted(d.get("runs") or []) == sorted(names) for d in docs) else {}


def number(rows, had):
    """A film keeps the number the user saw it under, also when another one is finished later or the runs are named in another order."""
    free = max([0, *map(int, had.values())]) + 1
    for r in rows:
        r["n"] = had.get(f"{r['run']}/{r['slot']}")
        if r["n"] is None:
            r["n"], free = free, free + 1
    rows.sort(key=lambda r: r["n"])


def read_list(lines):
    """The rows of the team's list by id. A line somebody else broke is left as it is: it may not stop or hide what this step did."""
    have = {}
    for i, line in enumerate(lines):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("id"):
            have[str(row["id"])] = i
    return have


def git(top, *step):
    try:
        return subprocess.run(["git", "-C", str(top), *step], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as error:  # no git on this computer: the same as a folder that is not in git
        return subprocess.CompletedProcess(step, 1, "", str(error))


def listed():
    """The team's list, brought up to date and safe to write: its path and its git folder (or nothing). Stops with the reason when it is not safe."""
    path = getattr(paths, "REGISTRY", None)
    if not path:
        return None, None
    path = Path(path)
    core.check(path.is_file(), f"settings.json names a team video list that is not there: {path}")
    found = git(path.parent, "rev-parse", "--show-toplevel")
    if found.returncode:
        return path, None
    top = found.stdout.strip()
    core.check(not git(top, "status", "--porcelain", "--", str(path)).stdout.strip(), f"The team's list has changes of its own that are not committed ({path}). Settle those first, nothing was written")
    pulled = git(top, "pull", "--ff-only", "-q")
    core.check(not pulled.returncode, "The team's list could not be brought up to date (git pull --ff-only): " + (pulled.stderr or pulled.stdout).strip()[:200] + ". Nothing was written")
    ahead = git(top, "rev-list", "--count", "@{u}..HEAD")
    core.check(not ahead.returncode and ahead.stdout.strip() == "0", "The folder of the team's list holds work that is not pushed yet. This step pushes only its own change: push or settle that work first. Nothing was written")
    return path, top


def record(rows, brand, change, note, where):
    """Write the films into the team's list (new rows) or move their status up. `where` is what listed() gave. Returns what was done."""
    path, top = where
    if not path:
        return "no team list is named in settings.json, nothing was written there"
    lines = path.read_text(encoding="utf-8").split("\n")
    have = read_list(lines)
    touched, left = 0, []
    for row in rows:
        extra = {k: (v(row) if callable(v) else v) for k, v in change.items()}
        if row["key"] in have:
            old = json.loads(lines[have[row["key"]]])
            if old.get("made_by") not in (note["made_by"], "the operator"):  # "the operator" is what this step wrote before it knew a name
                left.append(f"{row['key']} belongs to {old.get('made_by')}"); continue
            now, want = old.get("status"), change["status"]
            if want == "dropped" and RANK.get(now, 0) >= RANK["shared"]:
                left.append(f"{row['key']} is {now}, it went out and stays so"); continue
            if want != "dropped" and RANK.get(now, 0) > RANK[want]:
                left.append(f"{row['key']} is already {now}"); continue
            new = dict(old, **extra)
            if now == "dropped" and "notes" not in extra:  # cancelled once, taken up again: the list must say what is true now
                new["notes"] = "taken up again after a cancel"
            if RANK.get(now, 0) < RANK["shared"]:  # a film that was changed or swapped since: the list tells what it is now
                new.update(concept=row["concept"], hook=row["hook"], title=caption(row)[0])
            if new != old:
                lines[have[row["key"]]] = json.dumps(new, ensure_ascii=False); touched += 1
        elif change["status"] != "dropped":
            new = dict(id=row["key"], date=date.today().isoformat(), made_by=note["made_by"], template=row["template"], concept=row["concept"], hook=row["hook"], title=caption(row)[0],
                       status=change["status"], file=Path(row["file"]).name, drive_url="", posted=[], notes="")
            new.update(extra)
            while lines and not lines[-1].strip():
                lines.pop()
            lines.append(json.dumps(new, ensure_ascii=False)); have[row["key"]] = len(lines) - 1; touched += 1
    kept = ("; left as they are: " + "; ".join(left[:6])) if left else ""
    if not touched:
        return "the team's list already says so" + kept
    while lines and not lines[-1].strip():
        lines.pop()
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    said = f"{touched} rows {change['status']} in the team's list"
    if top:  # the list's own rule: this file alone, committed and pushed at once
        words = f"registry: {change['status']} {batch_past.mark(brand)} x{touched} ({', '.join(sorted({r['run'] for r in rows}))})"
        for step in (["add", "--", str(path)], ["commit", "-q", "-m", words, "--", str(path)], ["push", "-q"]):
            done = git(top, *step)
            if done.returncode:
                return said + f", but git {step[0]} failed: {(done.stderr or done.stdout).strip()[:200]}. The change is in the file: commit and push that one file by hand" + kept
        said += ", committed alone and pushed"
    return said + kept


def went_up(log):
    """What the upload script wrote down: key -> asset id, and the lines nobody can read any more (a film named in one of them may be up)."""
    up, unclear = {}, ""
    for line in log.read_text(encoding="utf-8", errors="replace").split("\n") if log.is_file() else []:
        try:
            row = json.loads(line)
            if row.get("state") == "ready": up[row["key"]] = row["asset_id"]
        except (ValueError, KeyError, AttributeError):
            unclear += line
    return up, unclear


def halfway(log, up):
    """Films the upload script took a place for and never finished: key -> asset id. It skips them for ever, so the same command would never send them."""
    out = {}
    for line in log.read_text(encoding="utf-8", errors="replace").split("\n") if log.is_file() else []:
        try: row = json.loads(line)
        except ValueError: continue
        if isinstance(row, dict) and row.get("key") and row["key"] not in up and row.get("state") not in (None, "ready"): out[row["key"]] = str(row.get("asset_id") or "no id")
    return out


def stuck(name, rows, log, up):
    return [f"{name}: {r['key']} got a place in the campaign (asset {i}) but the film never arrived there whole. It is NOT sent again by itself: look for that asset in the campaign, remove it there if it is empty, take its line out of {log.name}, then run the same command" for r in rows if (i := halfway(log, up).get(r["key"]))]


WHOLE = set("yes yep yeah yup ya sure ok okay go upload proceed approve approved confirm confirmed agreed post publish send ship claim absolutely definitely perfect haan han haa ha hanji ji theek thik hai sahi bilkul kar kardo karo kijiye bhejo daalo chalo please pls now thanks boss bro yaar "
            "all everything it them these those the and to on for films videos list sab sabhi saare sare sabko ko inko abhi cancel cancelled drop stop "
            "हाँ हां जी ठीक है सही बिल्कुल कर करो भेजो डालो चलो अपलोड सब सभी सारे को इनको अभी कैंसल रद्द बंद सहमत मैं हूँ हूं \U0001F44D \U0001F44C \u2705".split())
SET = r"\b(looks?|all|sounds?) (good|great|fine|perfect)\b|\bgood to go\b|\bgo ahead\b|\bdo (it|that|this)\b|\b(kar|bhej|daal|dal|band kar) do( na)?\b|(कर|भेज|डाल) दो( ना)?|\b(right away|after all|just upload|no problem|no changes?( needed)?|no more changes?( needed)?|can['\u2019]?t wait)\b"


def names_some(words, rows, names=""):
    """Whether the words could mean only some of these films. For more than one film every word must belong to a plain word for the whole list; "both" needs two films,
    a number the full count, "reels" or "shorts" a list of nothing else. A list of words that mean "some" is never complete, so anything else means: ask, or use --only."""
    if len(rows) < 2:
        return False
    said = re.sub(r"\s+", " ", words.lower()).replace("\ufe0f", "").replace("।", " "); there = {r["platform"] for r in rows}
    known = WHOLE | {str(len(rows))} | ({"both", "dono", "two", "of", "दोनों"} if len(rows) == 2 else set()) | set(re.split(r"[\s_]+", names.lower()))
    known |= {"instagram": {"instagram", "insta", "reels"}, "youtube": {"youtube", "shorts"}}.get(next(iter(there)), set()) if len(there) == 1 else set()
    return any(w not in known for w in re.split(r"[\s,.!;:()\"“”|/_+-]+", re.sub(SET, " ", said)) if w)


def send(rows, note, yes, agreed):
    """Upload run by run, each with its own list file and record, so a film that went up is never sent again. Returns key -> asset id, and what failed."""
    ids, failed, back = {}, [], []
    for name in dict.fromkeys(r["run"] for r in rows):
        mine = [r for r in rows if r["run"] == name]
        manifest = ROOT / "runs" / name / "films/upload.json"
        log = Path(str(manifest) + ".log.jsonl")
        up, unclear = went_up(log)
        ids.update({k: v for k, v in up.items() if any(r["key"] == k for r in mine)})
        proof = Path(str(manifest) + ".sent.json"); sent = json.loads(proof.read_text(encoding="utf-8")) if proof.is_file() else {}  # which bytes went up under which key
        for r in mine:
            if r["key"] in up and (sent[r["key"]] != core.file_id(Path(r["file"])) if r["key"] in sent else Path(r["file"]).stat().st_mtime > log.stat().st_mtime + 1):
                failed.append(f"{name}: {r['key']} was changed after it went up. The old version is what people get, and an upload can never be taken back, so the new one was NOT sent. Ask the user: to have both, it goes up as a film of a new run")
        for r in mine:
            if r["key"] not in up and f'"{r["key"]}"' in unclear:
                failed.append(f"{name}: {r['key']} may be up already, its line in {log.name} is damaged. It was NOT sent again: look into the campaign, then mend or take out that line")
        if unclear and not re.search(r'"key":\s*"[^"]+"', unclear):  # cut off inside the name itself: nobody can say which film it was
            failed.append(f"{name}: a line in {log.name} is cut off, and it does not say which film went up. Nothing more of this run was sent: look into the campaign, then mend or take out that line"); continue
        half = halfway(log, up); failed += stuck(name, mine, log, up)
        todo = [r for r in mine if r["key"] not in up and r["key"] not in half and f'"{r["key"]}"' not in unclear]  # a film that already went up is never sent again, whatever the upload script would do
        if not todo:
            if not half: back.append(f"{name}: all of its films were already uploaded")
            continue
        core.write_json(manifest, dict(campaign=note["campaign"], campaign_id=note["campaign_id"], niche=note["niche"], folder="", approved_by=yes, videos=[
            dict(key=r["key"], platform=r["platform"], file=r["file"], title=caption(r)[0], description=caption(r)[1], realistic_ai_people=lifelike(name)) for r in todo]), replace=True)
        tool = [sys.executable, "-X", "utf8", str(note["uploader"]), str(manifest)]
        run = lambda *more: subprocess.run([*tool, *more], capture_output=True, text=True, encoding="utf-8", errors="replace")
        young = SETTLE - min(time.time() - Path(r["file"]).stat().st_mtime for r in todo)
        if young > 0:  # a film finished a moment ago: wait for it, do not send the user away with an error
            print(f"deliver: the newest film of {name} was finished less than five minutes ago, waiting {young:.0f} s before the upload", file=sys.stderr, flush=True)
            time.sleep(young + 2)
        dry = run()
        if dry.returncode or "dry run clean" not in (dry.stdout or ""):
            failed.append(f"{name}: the dry run is not clean, nothing of this run was uploaded: {((dry.stdout or '') + (dry.stderr or ''))[-400:].strip()}"); continue
        moved = [f"{r['run']}/{r['slot']}" for r in todo if shown(r) != agreed.get(f"{r['run']}/{r['slot']}")]
        if moved:  # changed while the runs before it went up: what goes out is what the user saw, or nothing
            failed.append(f"{name}: {', '.join(moved[:12])} changed after the user saw the screen, so nothing of this run was uploaded. Show the screen again and ask"); continue
        prints = {r["key"]: core.file_id(Path(r["file"])) for r in todo}
        if log.is_file() and not log.read_bytes().endswith(b"\n"):  # a line cut off by a crash: the next one must not be written onto its end
            with log.open("ab") as out:
                out.write(b"\n")
        went = run("--go")
        if went.returncode:
            failed.append(f"{name}: the upload script ended with an error: {((went.stdout or '') + (went.stderr or ''))[-300:].strip()}")
        failed += [f"{name}: {x[:200]}" for x in (went.stdout or "").splitlines() if x.startswith("FAILED")]
        now, unclear = went_up(log); ids.update(now); failed += stuck(name, todo, log, now)
        failed += [f"{name}: {r['key']} may be up, its line in {log.name} is damaged. Look into the campaign" for r in todo if r["key"] not in now and f'"{r["key"]}"' in unclear]
        core.write_json(proof, dict(sent, **{k: v for k, v in prints.items() if k in ids}), replace=True)
        seen = run("--verify")
        back.append(f"{name}: " + ((seen.stdout or "").strip().splitlines() or [(seen.stderr or "no answer")[-200:]])[-1])
    return ids, failed, back


def taken(args):
    """The runs, the flags and the words that belong to them. None when the line makes no sense."""
    names, flags, one, i = [], set(), {}, 0
    want = {"--yes": 1, "--only": 1, "--title": 2, "--caption": 2}
    while i < len(args):
        a = args[i]; i += 1
        if a in want:
            got = args[i:i + want[a]]; i += want[a]
            if a in one or len(got) < want[a] or any(not g.strip() or g.startswith("--") for g in got):
                return None
            one[a] = [g.strip() for g in got]
        elif a in ("--claim", "--upload", "--cancel"):
            flags.add(a)
        elif a.startswith("--"):
            return None
        else:
            names.append(a)
    return (names, flags, one) if names and len(flags) < 2 and not (flags and {"--title", "--caption"} & set(one)) else None


def reword(rows, one):
    """The user's own title or caption for one film, kept beside it and bound to that very file."""
    for flag, field in (("--title", "title"), ("--caption", "description")):
        if flag in one:
            n, words = one[flag]; row = next((r for r in rows if str(r["n"]) == n), None)
            core.check(row, f"{flag} {n}: the screen has no film with this number")
            path = ROOT / "runs" / row["run"] / "films/deliver-words.json"
            kept = core.read(path) if path.is_file() else {}
            film = core.file_id(Path(row["file"])); mine = kept.get(row["slot"], {})
            kept[row["slot"]] = dict(mine if mine.get("film") == film else {}, film=film, **{field: unicodedata.normalize("NFC", words)})
            core.write_json(path, kept, replace=True)


def main(args):
    line = taken(args)
    if not line:
        print(__doc__)
        return 2
    names, flags, one = line
    yes = one.get("--yes", [""])[0]
    try:
        import order
        from ledger import exclusive
        names, every, missing, skipped = gathered(names); trying = tests(every)
        core.check(not (flags and trying), f"runs/{', runs/'.join(trying)} only {'test' if len(trying) > 1 else 'tests'} the skill (\"purpose\": \"test\" in batch.json): nothing of {'them' if len(trying) > 1 else 'it'} is uploaded, claimed or cancelled. Only the owner's own words in \"purpose_lifted\" change that, a plain yes such as \"yes, upload these\". Nothing was done")
        screen = last_screen(names)
        brand, rows, waiting = films(names); number(rows, screen.get("numbers") or {})
        if {"--title", "--caption"} & set(one):
            reword(rows, one); brand, rows, waiting = films(names); number(rows, screen.get("numbers") or {})
        numbers = {**(screen.get("numbers") or {}), **{f"{r['run']}/{r['slot']}": r["n"] for r in rows}}
        if "--only" in one:
            core.check(screen or not flags, "--only takes the numbers of a screen of these same runs. Show it first (the same command without the last step). Nothing was done")
            pick = {x for x in re.split(r"[\s,]+", one["--only"][0]) if x}
            core.check(pick and pick <= {str(r["n"]) for r in rows}, f"--only takes the numbers on the screen: {', '.join(str(r['n']) for r in rows)}")
            rows = [r for r in rows if str(r["n"]) in pick]
        note = order.noted(brand, "deliver")
        if not note.get("made_by"):  # two people without a name in their notes are still two people
            note["made_by"] = (git(ROOT, "config", "user.name").stdout or "").strip() or "the operator"
        to = [str(note.get(k) or "") for k in ("campaign", "campaign_id", "niche", "uploader")]
        ready = all(note.get(k) for k in ("uploader", "campaign", "campaign_id", "niche"))
        waiting = missing + waiting
        left = dict(**(dict(not_finished=waiting, say="Tell the user these are not finished and are left out") if waiting else {}), **(dict(left_out_on_the_users_word=skipped) if skipped else {}))
        if not flags:
            shows = [dict(n=r["n"], film=f"{r['run']}/{r['slot']}", platform=r["platform"], **({"still_said_about_it": r["remarks"]} if r["remarks"] else {}), **({"facts_changed_since_it_was_made": r["moved"]} if r["moved"] else {}), **({"goes_up_marked_as_lifelike_ai": True} if lifelike(r["run"]) else {}), seconds=r["seconds"], **({"too_long": "the platforms take three minutes"} if (r["seconds"] or 0) > 180 else {}), **({"viewing": "made before marks"} if changed(r) is None else {"changed_after_viewing": True} if changed(r) else {}), **({"said_of_its_words": r["words_said"]} if r["words_said"] else {}), goes_out_as=caption(r)[0], **({"description": caption(r)[1]} if caption(r)[1] else {}),
                           **({"no_caption_yet": "its posting text was never written, this is only its working title. Offer the user one, --title and --caption write it down"} if r["plain"] else {})) for r in rows]
            if len(rows) > 10:  # too many to read one by one: what a person should look at first stands on top
                seen = set(); by = {r["n"]: group(r, seen) for r in rows}
                shows = sorted((dict(group=by[x["n"]], **x) for x in shows), key=lambda x: ((FIRST, BEFORE, *GROUPS[1:]).index(x["group"]), x["n"]))
            try:
                listed(); fresh = "looked at again now, brought up to date"
            except Exception as error:  # only looking: a list that cannot be brought up to date is read as it lies here, and that is said
                fresh = "looked at again as it lies on this computer, it could not be brought up to date (" + str(error)[:120] + ")"
            twins = near(rows, brand)
            for name in names:  # it takes the place of the screen before it: a yes is for the last one
                core.write_json(screen_file(name), dict(runs=names, numbers=numbers, to=to, films={f"{r['run']}/{r['slot']}": shown(r) for r in rows}), replace=True)
            print(json.dumps(dict(**({"test": True} if trying else {}), status="SCREEN", brand=brand, films=shows, team_list=dict(read=fresh, like_these=twins or "nothing in it is like one of these films"), **left, upload_to=note.get("campaign") if ready
                                  else "nowhere yet: the brand's notes have no complete deliver line. For uploads from here write one into state/brand-notes/BRAND.md, in this shape: - deliver: {\"made_by\": \"your name\", \"uploader\": \"path to your team's upload script\", \"campaign\": \"its name\", \"campaign_id\": \"its id\", \"niche\": \"travel\"}. Without it the films lie in runs/RUN/films with their texts in posting.json, to be posted by hand",
                                  **(dict(ask="These films only tested the skill. Show them to the user if they want to see them, and never ask for an upload: it is refused") if trying else
                                     dict(ask="Show the user these titles and captions, what was still said about a film, what is not finished, and where they go, and ask one thing: upload or cancel. An upload cannot be undone"
                                               + (f". These are {len(rows)} films: show them as one list in these groups, in this order, with how many are in each. Watching any of them is the user's choice, and one typed yes is for the whole list" if len(rows) > 10 else ""),
                                          upload='--upload --yes "their words"', some_only="--only 1,3", other_words='--title N "words", --caption N "words"', cancel='--cancel --yes "their words"'))), ensure_ascii=False, indent=1))
            return 0
        with ExitStack() as locks:  # never two deliveries of the same films at once: every run named here, always in the same order
            for run in sorted({r["run"] for r in rows}): locks.enter_context(exclusive(ROOT / "runs" / run / "films/deliver.lock"))
            core.check("--only" in one or not names_some(yes, rows, f"{brand} {note.get('campaign', '')}"),
                       f'"{yes[:120]}" may not mean all {len(rows)} films. Ask the user: all of them, or which numbers (--only)? Nothing was done')
            if "--claim" in flags:
                core.check(yes and core.plain_yes(yes, f"{brand} {note.get('campaign', '')}"), 'A claim is written into a list other people use: it needs --yes "the user\'s own words", and they must be a plain yes. Nothing was written')
                print(json.dumps(dict(status="CLAIMED", films=len(rows), team_list=record(rows, brand, dict(status="built"), note, listed()), **left), ensure_ascii=False, indent=1))
                return 0
            if "--cancel" in flags:
                core.check(yes and core.cancels(yes), 'A cancel is written into a list other people use: it needs --yes "the user\'s own words", and they must say cancel, drop or stop. Nothing was written')
                print(json.dumps(dict(status="CANCELLED", films=len(rows), uploaded=0, team_list=record(rows, brand, dict(status="dropped", notes="cancelled by the user before upload"), note, listed()), **left,
                                      next="The films stay in their run folders. Nothing went out"), ensure_ascii=False, indent=1))
                return 0
            core.check(yes and ready, 'An upload needs --yes "the user\'s own words" and a complete deliver line in the brand\'s notes (uploader, campaign, campaign_id, niche). Nothing was uploaded')
            core.check(core.plain_yes(yes, f"{brand} {note['campaign']}"), f'"{yes[:120]}" is not a plain yes: it holds something that is no yes, or nothing that is one. An upload can never be undone, so ask the user again (some films only: --only; another title: --title). Nothing was uploaded')
            new = [str(r["n"]) for r in rows if (screen.get("films") or {}).get(f"{r['run']}/{r['slot']}") != shown(r)]
            core.check(screen and not new, f"The last screen did not show {'film ' + ', '.join(new[:20]) if new else 'these runs'} as it would go up now (left out, never shown, or its film, title or caption changed since). Show the screen again (the same command without --upload) and ask. Nothing was uploaded")
            core.check(screen["to"] == to, "Where the films go changed after the user saw the screen. Show the screen again and ask. Nothing was uploaded")
            where = listed()  # before anything goes out: a list that cannot be written stops the upload, not the report after it
            ids, failed, back = send(rows, note, yes, screen["films"])
            up = [r for r in rows if r["key"] in ids]
            posted.sent(up, brand, ROOT)  # under which title and id each film went out, for the day its numbers come back
            try:
                told = record(up, brand, dict(status="shared", notes=lambda r: f"asset {ids[r['key']]} on {note['campaign']} ({r['platform']}), uploaded {date.today().isoformat()}."), note, where) if up else "nothing went up, the team's list is unchanged"
            except Exception as error:  # the films are out: that is said whatever happens to the list
                told = f"NOT WRITTEN: {str(error)[:200]}. The films are up all the same. Run the same command again, it sends nothing twice and writes the list"
            if ", but git " in told: failed.append("The films are up, but the team's list was not pushed: " + told[:300])
            missing = [f"{r['run']}/{r['slot']}" for r in rows if r["key"] not in ids]
            whole = not missing and not failed and not (waiting and "--only" not in one) and not told.startswith("NOT WRITTEN")
            print(json.dumps(dict(status="UPLOADED" if whole else "PARTLY", uploaded=len(up), asked=len(rows), campaign=note["campaign"], not_uploaded=missing, problems=failed[:12],
                                  read_back=back, team_list=told, **left, next="" if not missing else "Tell the user which films did not go up. Running the same command again sends only those, but for the ones named under problems"), ensure_ascii=False, indent=1))
            return 0 if not missing and not failed and not told.startswith("NOT WRITTEN") else 1
    except ValueError as why:
        print(json.dumps(dict(status="HOLD", reason=str(why)), ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
