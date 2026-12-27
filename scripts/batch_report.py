"""The report of a batch: what was made, what was decided for the owner, what failed, what was paid for and what nobody checked."""
import hashlib, json, math, statistics, time
from pathlib import Path
import core, face, batch_facts, batch_guard, batch_landing, batch_ledger, batch_pace, batch_remarks as M, batch_upstream as U, posted

SKILL = Path(__file__).resolve().parents[1]
OWN = ("SKILL.md", "README.md", "ready.py", "scripts/*.py", "adapters/*.py", "references/*.md", "studio-kit/*.mjs", "studio-kit/*.py", "studio-kit/src/*.tsx", "rooms/*/*")


def rounds(film):
    """How often it was read and watched before it was good: one round and one check is the aim."""
    reads, seen = film.get("reads"), len(film.get("seen") or [])
    return f", script read {reads} {'time' if reads == 1 else 'times'}, film watched {seen} {'time' if seen == 1 else 'times'}" if reads and seen else ""


def watched_whole(film):
    """Somebody watched the film, and no remark that stands says something in it is broken."""
    import batch_judge as V
    return bool(film.get("seen") or any(M.starts(x, batch_guard.KEPT) for x in film.get("remarks") or [])) and not V.broken(film.get("remarks") or []) and not M.has(film.get("remarks"), V.UNSEEN) and not any(M.starts(x, V.CARD) for x in film.get("remarks") or [])


def understood(film):
    """How much of the story reached somebody who knew nothing, for the version that goes out."""
    share = film.get("shown")
    return "" if share is None else f" (a stranger understood {share:.0%} of what the story lives from)"


def skill_mark():
    """A fingerprint of the skill's own files. A run makes films, it never edits the skill: the report compares this from start to end."""
    return {p.relative_to(SKILL).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for pattern in OWN for p in sorted(SKILL.glob(pattern)) if p.is_file()}


def told(film, cfg={}):
    """How fast its narrator is played, for whoever wants it slower or faster. Nothing for a film without a voice."""
    at = film.get("speed") or film.get("told_at") or cfg.get("speed", 1.1); at = min(at, 1.2) if "multilingual-v2" in str(cfg.get("voice")) else at; return f", voice at speed {at:g}" if any((b.get("say") or "").strip() for b in film.get("beats") or []) else ""


def guard(home, films):
    """How many AI jobs a batch may use before it stops itself. Twice what a film really took lately (the middle of the last ten finished films on this computer,
    each with its share of all jobs of its run), and never less than sixty a film and ninety for the whole."""
    rows = []
    for path in (home / "runs").glob("*/batch/state.json"):
        try:
            made = json.loads(path.read_text(encoding="utf-8-sig"))["films"]; done = [path.parents[1] / "films" / (k + ".mp4") for k, f in made.items() if f.get("state") == "done"]
            jobs = sum(1 for x in (path.parent / "jobs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip())
            rows += [(p.stat().st_mtime, jobs / len(made)) for p in done if p.is_file()]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return max(60 * films + 90, math.ceil(2 * films * statistics.median(n for _, n in sorted(rows)[-10:])) if rows else 0)


def kept(self, films, path):
    """The list of made films on this computer, one row for one film: the same run, slot and title is never written twice. A test's row stays out of "already made";
    when the owner lifted the test, the film gets a row that counts."""
    known = {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            r = json.loads(line); known.setdefault((r["run"], r["slot"], r["title"]), []).append(bool(r.get("test")))
        except (ValueError, KeyError, TypeError):
            continue
    test = core.is_test(self.cfg)
    with path.open("a", encoding="utf-8") as out:
        for f in films:
            idea, had = f["idea"], known.get((self.root.name, f["slot"], f["idea"]["title"]))
            if had and (test or not all(had)):
                continue
            row = dict(id=f"{self.root.name}/{f['slot']}/{f.get('idea_no', f['tries'])}", date=time.strftime("%Y-%m-%d"), brand=self.brief["brand"], run=self.root.name, slot=f["slot"], platform=f["platform"], title=idea["title"],
                       subject=idea["subject"], turn=idea["turn"], ending=idea["ending"], format=self.cards[f["slot"]]["name"], kind=idea.get("kind") or "", look=str(self.cfg.get("look") or "bought") if self.paint else "3D high fidelity" if self.fine else "3D plain",
                       voice=str(self.cfg.get("voice") or "free"), seconds=f.get("seconds"), landing_clip=(f.get("lands_on") or "the order's clip") if f.get("landed") else "", posted_id="", test=test, **posted.guess(f), **U.record(self, f))
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def write(self, t0):
    import batch
    HOME = batch.HOME  # the same home the batch works in
    films = self.mine; done = [f for f in films if f["state"] == "done"]
    before = [f for f in self.s["films"].values() if f["state"] == "done" and f not in films]  # made in an earlier sitting with --only: they belong into the list and the posting file as well
    jobs = batch_pace.rows_of(self.dir / "jobs.jsonl")
    read = lambda name: batch_pace.rows_of(self.dir / name)  # a line a stop cut in two is left out
    core.write_json(self.root / "films/posting.json", {f["slot"]: dict(platform=f["platform"], file=f"{f['slot']}.mp4", seconds=f["seconds"], idea=f["idea"]["title"], **(f.get("post") or {})) for f in sorted(done + before, key=lambda f: f["slot"])}, replace=True)
    kept(self, done, HOME / "state/made.jsonl"); U.keep_names(self, done); face.keep(self, done)
    minutes = sum(j["seconds"] for j in jobs) / 60
    lines = [f"# Batch {self.root.name}: {len(done)} of {len(films)} films made", "",
             f"This sitting: {(time.time() - t0) / 60:.0f} min on the clock. All sittings: {len(jobs)} AI jobs ({len(jobs) / max(1, len(done)):.1f} a finished film), "
             f"{minutes:.0f} min of AI work, {sum(j['tokens_out'] for j in jobs):,} tokens written, {sum(j['tokens_in'] for j in jobs):,} read new.", ""]
    if self.stop:
        lines += [f"PAUSED, nothing is broken: {self.stop}", "Start the same command again. It goes on where it stopped.", ""] if self.paused else \
                 [f"STOPPED: {self.stop}", "Start the same command again once: it goes on where it stopped. If it stops the same way again, a part of the skill is broken and is fixed in a separate job, never during a run.", ""]
    lines += ["## Films", ""] + [f"- {f['slot']} ({f['platform']}, {f['seconds']:.0f} s, idea {f['tries']} of its slot{told(f, self.cfg)}): {f.get('post', {}).get('title') or f['title']}{understood(f)}{rounds(f)}" + (f". ITS TITLE OR CAPTION: {f['post_said']}" if f.get("post_said") else "") for f in done]
    lines += [f"- {f['slot']}: NOT made, {f.get('why') or 'it ran out of ideas'}. See the decisions below" if f["state"] == "short" else f"- {f['slot']}: {f['waits']}" if f.get("waits") else f"- {f['slot']}: NOT made, stopped at: {f['state']}"
              for f in films if f["state"] != "done"]
    lines += [f"- {f['slot']} ({f['platform']}, {f['seconds']:.0f} s, made in an earlier sitting): {(f.get('post') or {}).get('title') or f['title']}" for f in before]
    worn = sorted({str((f.get("dress") or {}).get("look3d") or "") for f in done + before})
    if any(worn):
        import look_pick
        lines += ["", "Drawn in " + " and ".join(look_pick.told(x) for x in worn if x) + ("; the others as their setting was made" if "" in worn else "") + "."]
    lines += batch_pace.report(self, jobs, done + before)
    known = [(f["slot"], batch_facts.in_words(core.read(self.root / "films" / f"{f['slot']}.facts.json"))) for f in done + before if (self.root / "films" / f"{f['slot']}.facts.json").is_file()]
    if known: lines += ["", "## Measured, as hints", ""] + [f"- {k}: {x}" for k, x in known if x]
    lines += batch_landing.report(self, done + before) + U.report(self, done + before)
    back = [(f["slot"], f["said_back"]) for f in done + before if f.get("said_back")]
    if back:
        lines += ["", f"## Whose film was it? One stranger saw each among others. Wanted: {self.brief.get('campaign_goal') or 'not said'}. {self.brief.get('takeaway') or ''}".rstrip(), ""]
        lines += [f"- {k}: " + (f"took it for {x['kind'] or 'something they could not name'}; it has: {x['has'] or 'nothing they remember'}; would type: {x['type'] or 'nothing'}" if x["noticed"] else "did not notice that it was made for anybody") for k, x in back]
    picked = [(f["slot"], x) for f in done + before for x in f.get("seats") or []]
    if picked: lines += ["", "## A buyer and the brand's owner looked at the whole order", ""] + [f"- {k}: {x}" for k, x in picked]
    said = [(f["slot"], x) for f in done + before for x in M.texts(f.get("remarks"))]
    whole = [f["slot"] for f in done + before if watched_whole(f)]
    if said:
        lines += ["", "## What viewers still said about the films that went out: tried, and left" if self.build["route"] else "## What viewers still said about the films that went out: look and decide", ""] + [f"- {k}: {x[:700]}" if len(x) <= 700 or M.STAYED not in x else f"- {k}: {x.split(M.STAYED)[0][:450]} ...{M.STAYED}{x.split(M.STAYED, 1)[1][:400]}" for k, x in said]
        if whole: lines += ["", f"Watched, and nobody found anything broken in: {', '.join(whole)}."]
    gone = [(f["slot"], x) for f in done + before for x in {t["text"]: t for t in f.get("trail") or []}.values() if x["text"] not in " ".join(M.texts(f.get("remarks")))]
    if gone: lines += ["", "## Said of an earlier version, and not said again of the one that goes out", ""] + [f"- {k}: {x['text'].split('. Do: ')[0][:300]} ... What was done: {x['what'][:200]}" for k, x in gone]
    lines += batch_ledger.report(done + before)  # nothing for a run without "remark_ledger"
    agreed = self.root / ".work/agreed.json"
    planned, used = int((core.read(agreed).get("order") or {}).get("formats") or 0) if agreed.is_file() else 0, len({c["group"] for c in self.cards.values()})
    if used < planned and len(self.cards) >= planned:
        lines += ["", f"The plan allowed {planned} formats, {used} were used: the scout found no more good ones, and a weak format is never used to reach a number."]
    lines += ["", "## Decided for you", ""] + [f"- {d['film']} {d.get('title', '')}, {d['about']}: {d['decision']}. {d.get('fix') or ''} {d.get('reason', '')}".strip() for d in read("decisions.jsonl")]
    lines += ["", "## Faults written down", ""] + ([f"- {x['film']}: {x['fault'][:200]}" for x in read("faults.jsonl")] or ["- none"])
    if str(self.cfg.get("art_style_by") or "").strip():
        lines.append(f"- The look ({str(self.cfg.get('art_style'))[:120]}) was chosen for you, not by you: {str(self.cfg['art_style_by'])[:300]}")
    gone = batch_pace.cut(self)
    if gone: lines += ["", "## AI jobs that began and left no answer (cut, failed or stopped by a limit)", ""] + gone
    lines += clock(jobs, read("steps.jsonl"), len(done))
    paid = {}
    for x in read("spend.jsonl"):
        try:
            paid[str(x.get("what") or "voice")] = paid.get(str(x.get("what") or "voice"), [0, 0.0]); paid[str(x.get("what") or "voice")][0] += 1; paid[str(x.get("what") or "voice")][1] += float(x.get("usd", 0))
        except (TypeError, ValueError):
            continue
    lines += ["", "## Paid for", ""] + ([f"- {'Voice (' + str(self.cfg.get('voice')) + ')' if what == 'voice' else what.capitalize() + 's, ' + str(n)}: {usd:.2f} US dollars on fal.ai, all sittings." for what, (n, usd) in paid.items() if usd]
                                        + ([f"- In all: {self.spent():.2f} US dollars" + (f", of {float(self.cfg['spend_limit_usd']):.2f} agreed." if self.cfg.get("spend_limit_usd") is not None else ".")] if len(paid) > 1 or self.cfg.get("spend_limit_usd") is not None else [])
                                        if self.spent() else ["- Nothing. The voice was the free one."])
    aside = self.dir / "voice-cache/bought/filter-set-aside.txt"
    if aside.is_file():
        lines += ["", "## Lines the voice maker's own word filter refused, bought again without that filter", ""] + ["- " + x for x in dict.fromkeys(aside.read_text(encoding="utf-8").splitlines()) if x.strip()]
    lines += ["", "## Not checked", "", "- Nobody heard the voice, the music or the effects. The words were checked by speech to text, the loudness was measured.",
              "- The viewers are AI readers told to be 12 years old. " + ("They saw still pictures of the whole film, closer together at its start and near its end, and the words, never the moving film with its sound." if self.build["eyes"] else "They saw small still pictures, one a second, and the words, never the moving film with its sound.") + " Only a person can say how it really feels.",
              "- The titles, descriptions and hashtags were written by one writer and read once by one blind reader; what that reader stopped at was written again once and is listed above" + (", and the new words were read once more" if "title_again" in self.build["readers"] else ", and nobody read the new words") + ". Dashes and web addresses were removed by rule.",
              "- Nothing was uploaded. " + team_list(self)]
    was, now = getattr(self, "skill", None), skill_mark()
    edited = sorted(k for k in set(was or {}) | set(now) if (was or {}).get(k) != now.get(k)) if was is not None else []
    if edited:  # by this run or by somebody else at the same time: either way a person must look before the next run
        lines += ["", "## The skill's own files changed while this ran", "", "A run never edits the skill. These changed between its start and its end; if nobody was working on the skill at the same time, undo them and report it:", ""] + ["- " + k for k in edited[:40]]
    if getattr(self, "card", False) and any(not f.get("card_seen") for f in done + before):
        lines.insert(lines.index("## Not checked") + 2, "- The end card was added by code after the viewer saw the film: nobody looked at it" + (" in " + ", ".join(f["slot"] for f in done + before if not f.get("card_seen")) if any(f.get("card_seen") for f in done + before) else "") + ".")
    (self.root / "films/report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dict(state="PAUSED" if self.paused else "STOPPED" if self.stop else "DONE" if len(done) == len(films) else "WAITS" if any(f.get("waits") for f in films) else "SHORT", made=len(done), asked=len(films), report=str(self.root / "films/report.md"), films=str(self.root / "films"),
                **({"fault": self.stop} if self.stop else {}))


def team_list(self):
    """Said in every report, so nobody has to ask whether the shared list was looked at."""
    import batch_past
    if not getattr(batch_past.paths, "REGISTRY", None):
        return "settings.json names no shared list of the team's videos, so nothing could be compared with what others made."
    return (f"The team's list was read before the ideas were chosen ({len(batch_past.team(self.brief['brand']))} videos of this brand in it), so no idea repeats one of them."
            + (f" It could not be brought up to date first ({self.s['list_not_fresh']}), so it was read as it lay on this computer: say so to the user." if self.s.get("list_not_fresh") else "") + " These films are not in it yet: "
            "the deliver step writes them in, adapters/deliver.py (SKILL.md, step 5).")


def clock(jobs, steps, done):
    """Where the time went, by kind of work: AI jobs by their name, and the computer's own steps with how long they waited for their turn."""
    rows = {}
    for j in jobs:
        name = "AI: " + j["role"].replace(" again", "")
        n, sec, wait = rows.get(name, (0, 0, 0)); rows[name] = (n + 1, sec + j["seconds"], wait)
    stood = {}
    for x in [x for x in steps if x.get("wait_for")]: n, sec = stood.get(x["wait_for"], (0, 0)); stood[x["wait_for"]] = (n + 1, sec + (x.get("lasted") or 0))
    for x in [x for x in steps if not x.get("wait_for")]:
        n, sec, wait = rows.get(x["step"], (0, 0, 0)); rows[x["step"]] = (n + 1, sec + x["seconds"], wait + x.get("waited", 0))
    if not rows:
        return []
    out = ["", "## Where the time went", "", "Added up over all films, so with several films at once it is more than the clock time. Waiting = standing in line for a step other films were using.", ""]
    for name, (n, sec, wait) in sorted(rows.items(), key=lambda r: -(r[1][1] + r[1][2])):
        out.append(f"- {name}: {n} times, {sec / 60:.1f} min" + (f", plus {wait / 60:.1f} min waiting" if wait >= 30 else "") + (f" ({sec / 60 / done:.1f} min a finished film)" if done else ""))
    return out + [f"- Films stood in line for {what}: {n} times, {sec / 60:.1f} min (not work)" for what, (n, sec) in sorted(stood.items(), key=lambda r: -r[1][1]) if sec >= 30]
