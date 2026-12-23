"""The last step after the films are made: show the user every title and caption, then upload or cancel. Nothing in between.

  python -B -X utf8 adapters/deliver.py RUN [RUN ...]                      the screen: every film with its title, caption and hashtags. Changes nothing.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --claim --yes "the user's words"
                                                                           writes the films into the team's list as built, so nobody makes the same ones.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --upload --yes "the user's words"
                                                                           checks every file, uploads, reads each one back, and marks the rows shared.
  python -B -X utf8 adapters/deliver.py RUN [RUN ...] --cancel             uploads nothing. Rows claimed for these films and not uploaded are marked dropped.

Several runs are the parts of one order. Run the first form, show the user what it prints, and ask one thing: upload or cancel.
An upload cannot be undone and the team's list is other people's too, so --upload and --claim need the user's own words (--claim also runs
without them when the brand's notes say "claim": true). A film is only taken when its batch finished it. A row that is shared or posted is never
set back, a row somebody else made is never touched, and no row is ever deleted.

Where it uploads to and under whose name comes from the brand's standing notes, one machine line (the notes are private, never in the repository):
  - deliver: {"made_by": "name", "uploader": "path to the upload script", "campaign": "its name", "campaign_id": "its id", "niche": "travel", "claim": true}
The upload script is the team's own. It gets a list file (campaign, campaign_id, niche, folder, videos with key, platform, file, title, description,
realistic_ai_people). Called with the list alone it checks everything, uploads nothing and prints "dry run clean" when all is well; with --go it
uploads and writes one line per film to LIST.log.jsonl (key, asset_id, state "ready"); with --verify it reads everything back. Without "uploader"
in the notes this step only shows the screen and keeps the team's list.
The team's list is the file settings.json names under "registry" (JSON lines). When it lies in a git folder it is brought up to date first, and a
change to it is committed alone and pushed, the way that list's own rules ask. That folder must be clean of other unpushed work, or nothing is written.
"""
import json, re, subprocess, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
import core, paths

VIDEO = ".mp4"
RANK = dict(claimed=0, built=1, shared=2, posted=3)  # a row only ever moves up, or to dropped while it is not out yet


def films(names):
    """Every finished film of the runs, with what the team's list and the upload need, and the films that are not finished yet."""
    rows, waiting, brand = [], [], None
    for name in dict.fromkeys(core.identifier(n) for n in names):
        root = ROOT / "runs" / name
        state = root / "batch/state.json"
        core.check(state.is_file(), f"runs/{name} has no batch yet: its films must be made first")
        brief = core.read(root / "brief.json")
        core.check(brand in (None, brief["brand"]), "These runs are for different brands: deliver one brand at a time")
        brand = brief["brand"]
        for slot, film in core.read(state)["films"].items():
            video = root / "films" / (slot + VIDEO)
            if film.get("state") != "done" or not video.is_file():
                waiting.append(f"{name}/{slot} (at: {film.get('state')})"); continue  # a film sent back to its writer may still have an old file lying there
            p = film.get("post") or {}  # the title and caption written for this version of the film, from the batch's own state
            title = str(p.get("title") or film.get("title") or "").strip()
            core.check(title, f"runs/{name} {slot} has no title")
            try:
                fmt = core.read(root / slot / "slot.json")["direction"]
                fmt = next((str(fmt[s]) for s in ("fresh", "saved", "reference", "campaign") if fmt.get(s)), "format")
            except (OSError, KeyError, ValueError):
                fmt = "format"
            idea, tags = film.get("idea") or {}, [h for h in p.get("hashtags") or []][:3]
            rows.append(dict(key=f"{re.sub(r'[^a-z0-9]+', '', brand.lower().split()[0])}-{name}-{slot}", run=name, slot=slot, platform=film.get("platform") or "instagram",
                             file=str(video), seconds=film.get("seconds"), title=title, description=str(p.get("description") or ""), hashtags=tags,
                             template="other:" + re.sub(r"[^a-z0-9-]+", "-", fmt.lower()).strip("-"), concept=f"{idea.get('subject', '')}. {idea.get('turn', '')}".strip(". ")[:600] or title,
                             hook=next((b["say"] for b in film.get("beats", []) if b.get("say")), "") or title))
    core.check(rows, "No finished film in these runs" + (": " + ", ".join(waiting[:8]) if waiting else ""))
    return brand, rows, waiting


def caption(row):
    """What goes out with the film. A Reel carries one text: title, caption and up to three hashtags. A Short keeps title and description apart."""
    tags = " ".join(row["hashtags"])
    if row["platform"] == "youtube":
        return row["title"][:100], " ".join(x for x in (row["description"], tags) if x)
    return re.sub(r"\s+", " ", " ".join(x for x in (row["title"], row["description"], tags) if x)).strip(), ""


def git(top, *step):
    return subprocess.run(["git", "-C", str(top), *step], capture_output=True, text=True, encoding="utf-8", errors="replace")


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
    have = {json.loads(x)["id"]: i for i, x in enumerate(lines) if x.strip()}
    touched, left = 0, []
    for row in rows:
        extra = {k: (v(row) if callable(v) else v) for k, v in change.items()}
        if row["key"] in have:
            old = json.loads(lines[have[row["key"]]])
            if old.get("made_by") != note["made_by"]:
                left.append(f"{row['key']} belongs to {old.get('made_by')}"); continue
            now, want = old.get("status"), change["status"]
            if want == "dropped" and RANK.get(now, 0) >= RANK["shared"]:
                left.append(f"{row['key']} is {now}, it went out and stays so"); continue
            if want != "dropped" and (now == "dropped" or RANK.get(now, 0) > RANK[want]):
                left.append(f"{row['key']} is already {now}"); continue
            new = dict(old, **extra)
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
        words = f"registry: {change['status']} {re.sub(r'[^a-z0-9]+', '', brand.lower().split()[0])} x{touched} ({', '.join(sorted({r['run'] for r in rows}))})"
        for step in (["add", "--", str(path)], ["commit", "-q", "-m", words, "--", str(path)], ["push", "-q"]):
            done = git(top, *step)
            if done.returncode:
                return said + f", but git {step[0]} failed: {(done.stderr or done.stdout).strip()[:200]}. The change is in the file: commit and push that one file by hand" + kept
        said += ", committed alone and pushed"
    return said + kept


def send(rows, note, yes):
    """Upload run by run, each with its own list file and record, so a film that went up is never sent again. Returns key -> asset id, and what failed."""
    ids, failed, back = {}, [], []
    for name in dict.fromkeys(r["run"] for r in rows):
        mine = [r for r in rows if r["run"] == name]
        manifest = ROOT / "runs" / name / "films/upload.json"
        log = Path(str(manifest) + ".log.jsonl")
        up = {json.loads(x)["key"]: json.loads(x)["asset_id"] for x in (log.read_text(encoding="utf-8").split("\n") if log.is_file() else []) if x.strip() and json.loads(x).get("state") == "ready"}
        ids.update({k: v for k, v in up.items() if any(r["key"] == k for r in mine)})
        todo = [r for r in mine if r["key"] not in up]  # a film that already went up is never sent again, whatever the upload script would do
        if not todo:
            back.append(f"{name}: all of its films were already uploaded"); continue
        core.write_json(manifest, dict(campaign=note["campaign"], campaign_id=note["campaign_id"], niche=note["niche"], folder="", approved_by=yes, videos=[
            dict(key=r["key"], platform=r["platform"], file=r["file"], title=caption(r)[0], description=caption(r)[1], realistic_ai_people=False) for r in todo]), replace=True)
        tool = [sys.executable, "-X", "utf8", str(note["uploader"]), str(manifest)]
        run = lambda *more: subprocess.run([*tool, *more], capture_output=True, text=True, encoding="utf-8", errors="replace")
        dry = run()
        if dry.returncode or "dry run clean" not in (dry.stdout or ""):
            failed.append(f"{name}: the dry run is not clean, nothing of this run was uploaded: {((dry.stdout or '') + (dry.stderr or ''))[-400:].strip()}"); continue
        went = run("--go")
        if went.returncode:
            failed.append(f"{name}: the upload script ended with an error: {((went.stdout or '') + (went.stderr or ''))[-300:].strip()}")
        failed += [f"{name}: {x[:200]}" for x in (went.stdout or "").splitlines() if x.startswith("FAILED")]
        for line in log.read_text(encoding="utf-8").split("\n") if log.is_file() else []:
            if line.strip() and json.loads(line).get("state") == "ready":
                ids[json.loads(line)["key"]] = json.loads(line)["asset_id"]
        seen = run("--verify")
        back.append(f"{name}: " + ((seen.stdout or "").strip().splitlines() or [(seen.stderr or "no answer")[-200:]])[-1])
    return ids, failed, back


def main(args):
    flags = {a for a in args if a.startswith("--")}
    at = args.index("--yes") + 1 if "--yes" in args else -1
    yes = args[at].strip() if 0 < at < len(args) and not args[at].startswith("--") else ""
    names = [a for i, a in enumerate(args) if not a.startswith("--") and i != at]
    if not names or flags - {"--claim", "--upload", "--cancel", "--yes"} or len(flags & {"--claim", "--upload", "--cancel"}) > 1 or ("--yes" in flags and not yes):
        print(__doc__)
        return 2
    try:
        import order
        from ledger import exclusive
        brand, rows, waiting = films(names)
        note = order.noted(brand, "deliver")
        note.setdefault("made_by", "the operator")
        ready = all(note.get(k) for k in ("uploader", "campaign", "campaign_id", "niche"))
        if not flags & {"--claim", "--upload", "--cancel"}:
            screen = [dict(n=i, film=f"{r['run']}/{r['slot']}", platform=r["platform"], seconds=r["seconds"], goes_out_as=caption(r)[0], **({"description": caption(r)[1]} if caption(r)[1] else {})) for i, r in enumerate(rows, 1)]
            print(json.dumps(dict(status="SCREEN", brand=brand, films=screen, **({"not_finished": waiting, "say": "Tell the user these films are not finished and are left out"} if waiting else {}), upload_to=note.get("campaign") if ready else "nowhere: the brand's notes have no complete 'deliver:' line, so this step can only keep the team's list",
                                  ask="Show the user these titles and captions and where they go, and ask one thing: upload or cancel. An upload cannot be undone",
                                  upload='--upload --yes "their words"', cancel="--cancel"), ensure_ascii=False, indent=1))
            return 0
        with exclusive(ROOT / "runs" / rows[0]["run"] / "films/deliver.lock"):  # never two deliveries of the same films at once
            if "--claim" in flags:
                core.check(yes or note.get("claim") is True, 'A claim is written into a list other people use: it needs --yes "the user\'s words", or "claim": true in the brand\'s deliver line')
                print(json.dumps(dict(status="CLAIMED", films=len(rows), team_list=record(rows, brand, dict(status="built"), note, listed())), ensure_ascii=False, indent=1))
                return 0
            if "--cancel" in flags:
                print(json.dumps(dict(status="CANCELLED", films=len(rows), uploaded=0, team_list=record(rows, brand, dict(status="dropped", notes="cancelled by the user before upload"), note, listed()),
                                      next="The films stay in their run folders. Nothing went out"), ensure_ascii=False, indent=1))
                return 0
            core.check(yes and ready, 'An upload needs --yes "the user\'s own words" and a complete deliver line in the brand\'s notes (uploader, campaign, campaign_id, niche). Nothing was uploaded')
            where = listed()  # before anything goes out: a list that cannot be written stops the upload, not the report after it
            ids, failed, back = send(rows, note, yes)
            up = [r for r in rows if r["key"] in ids]
            told = record(up, brand, dict(status="shared", notes=lambda r: f"asset {ids[r['key']]} on {note['campaign']} ({r['platform']}), uploaded {date.today().isoformat()}."), note, where) if up else "nothing went up, the team's list is unchanged"
            missing = [f"{r['run']}/{r['slot']}" for r in rows if r["key"] not in ids]
            print(json.dumps(dict(status="UPLOADED" if not missing and not failed else "PARTLY", uploaded=len(up), asked=len(rows), campaign=note["campaign"], not_uploaded=missing, problems=failed[:12],
                                  read_back=back, team_list=told, next="" if not missing else "Tell the user which films did not go up. Running the same command again sends only those"), ensure_ascii=False, indent=1))
            return 0 if not missing and not failed else 1
    except ValueError as why:
        print(json.dumps(dict(status="HOLD", reason=str(why)), ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
