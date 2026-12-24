"""The report of a batch: what was made, what was decided for the owner, what failed, what was paid for and what nobody checked."""
import hashlib, json, time
from pathlib import Path
import core

SKILL = Path(__file__).resolve().parents[1]
OWN = ("SKILL.md", "README.md", "ready.py", "scripts/*.py", "adapters/*.py", "references/*.md", "studio-kit/*.mjs", "studio-kit/*.py", "studio-kit/src/*.tsx")


def rounds(film):
    """How often it was read and watched before it was good: one round and one check is the aim."""
    reads, seen = film.get("reads"), len(film.get("seen") or [])
    return f", script read {reads} {'time' if reads == 1 else 'times'}, film watched {seen} {'time' if seen == 1 else 'times'}" if reads and seen else ""


def understood(film):
    """How much of the story reached somebody who knew nothing, for the version that goes out."""
    share = film.get("shown")
    return "" if share is None else f" (a stranger understood {share:.0%} of what the story lives from)"


def skill_mark():
    """A fingerprint of the skill's own files. A run makes films, it never edits the skill: the report compares this from start to end."""
    return {p.relative_to(SKILL).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for pattern in OWN for p in sorted(SKILL.glob(pattern)) if p.is_file()}


def write(self, t0):
    import batch
    HOME = batch.HOME  # the same home the batch works in
    films = self.mine; done = [f for f in films if f["state"] == "done"]
    before = [f for f in self.s["films"].values() if f["state"] == "done" and f not in films]  # made in an earlier sitting with --only: they belong into the list and the posting file as well
    jobs = [json.loads(x) for x in (self.dir / "jobs.jsonl").read_text(encoding="utf-8").splitlines()] if (self.dir / "jobs.jsonl").is_file() else []
    read = lambda name: [json.loads(x) for x in (self.dir / name).read_text(encoding="utf-8").splitlines()] if (self.dir / name).is_file() else []
    core.write_json(self.root / "films/posting.json", {f["slot"]: dict(platform=f["platform"], file=f"{f['slot']}.mp4", seconds=f["seconds"], idea=f["idea"]["title"], **(f.get("post") or {})) for f in sorted(done + before, key=lambda f: f["slot"])}, replace=True)
    made = HOME / "state/made.jsonl"; known = made.read_text(encoding="utf-8") if made.is_file() else ""
    with made.open("a", encoding="utf-8") as out:
        for f in done:
            row = dict(brand=self.brief["brand"], run=self.root.name, slot=f["slot"], platform=f["platform"], title=f["idea"]["title"], subject=f["idea"]["subject"], turn=f["idea"]["turn"], ending=f["idea"]["ending"])
            if json.dumps(row, ensure_ascii=False) not in known:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
    minutes = sum(j["seconds"] for j in jobs) / 60
    lines = [f"# Batch {self.root.name}: {len(done)} of {len(films)} films made", "",
             f"This sitting: {(time.time() - t0) / 60:.0f} min on the clock. All sittings: {len(jobs)} AI jobs ({len(jobs) / max(1, len(done)):.1f} a finished film), "
             f"{minutes:.0f} min of AI work, {sum(j['tokens_out'] for j in jobs):,} tokens written, {sum(j['tokens_in'] for j in jobs):,} read new.", ""]
    if self.stop:
        lines += [f"PAUSED, nothing is broken: {self.stop}", "Start the same command again. It goes on where it stopped.", ""] if self.paused else \
                 [f"STOPPED: {self.stop}", "Start the same command again once: it goes on where it stopped. If it stops the same way again, a part of the skill is broken and is fixed in a separate job, never during a run.", ""]
    lines += ["## Films", ""] + [f"- {f['slot']} ({f['platform']}, {f['seconds']:.0f} s, idea {f['tries']} of its slot): {f.get('post', {}).get('title') or f['title']}{understood(f)}{rounds(f)}" for f in done]
    lines += [f"- {f['slot']}: NOT made, {f.get('why') or 'it ran out of ideas'}. See the decisions below" if f["state"] == "short" else f"- {f['slot']}: NOT made, stopped at: {f['state']}"
              for f in films if f["state"] != "done"]
    lines += [f"- {f['slot']} ({f['platform']}, {f['seconds']:.0f} s, made in an earlier sitting): {(f.get('post') or {}).get('title') or f['title']}" for f in before]
    said = [(f["slot"], x) for f in done + before for x in f.get("remarks") or []]
    if said:
        lines += ["", "## What viewers still said about the films that went out. Nobody found anything broken in them: look and decide", ""] + [f"- {k}: {x[:700]}" for k, x in said]
    agreed = self.root / ".work/agreed.json"
    planned, used = int((core.read(agreed).get("order") or {}).get("formats") or 0) if agreed.is_file() else 0, len({c["group"] for c in self.cards.values()})
    if used < planned and len(self.cards) >= planned:
        lines += ["", f"The plan allowed {planned} formats, {used} were used: the scout found no more good ones, and a weak format is never used to reach a number."]
    lines += ["", "## Decided for you", ""] + [f"- {d['film']} {d.get('title', '')}, {d['about']}: {d['decision']}. {d.get('fix') or ''} {d.get('reason', '')}".strip() for d in read("decisions.jsonl")]
    lines += ["", "## Faults written down", ""] + ([f"- {x['film']}: {x['fault'][:200]}" for x in read("faults.jsonl")] or ["- none"])
    if str(self.cfg.get("art_style_by") or "").strip():
        lines.append(f"- The look ({str(self.cfg.get('art_style'))[:120]}) was chosen for you, not by you: {str(self.cfg['art_style_by'])[:300]}")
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
              "- The viewers are AI readers told to be 12 years old. They saw small still pictures, one a second, and the words, never the moving film with its sound. Only a person can say how it really feels.",
              "- The titles, descriptions and hashtags were written by one writer and read once by one blind reader; what that reader stopped at was written again once and is listed above. Dashes and web addresses were removed by rule.",
              "- Nothing was uploaded. " + team_list(self)]
    before, now = getattr(self, "skill", None), skill_mark()
    edited = sorted(k for k in set(before or {}) | set(now) if (before or {}).get(k) != now.get(k)) if before is not None else []
    if edited:  # by this run or by somebody else at the same time: either way a person must look before the next run
        lines += ["", "## The skill's own files changed while this ran", "", "A run never edits the skill. These changed between its start and its end; if nobody was working on the skill at the same time, undo them and report it:", ""] + ["- " + k for k in edited[:40]]
    if getattr(self, "card", False):
        lines.insert(lines.index("## Not checked") + 2, "- The end card was added by code after the viewer saw the film: nobody looked at it.")
    (self.root / "films/report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dict(state="PAUSED" if self.paused else "STOPPED" if self.stop else "DONE" if len(done) == len(films) else "SHORT", made=len(done), asked=len(films), report=str(self.root / "films/report.md"), films=str(self.root / "films"),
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
    for x in steps:
        n, sec, wait = rows.get(x["step"], (0, 0, 0)); rows[x["step"]] = (n + 1, sec + x["seconds"], wait + x.get("waited", 0))
    if not rows:
        return []
    out = ["", "## Where the time went", "", "Added up over all films, so with several films at once it is more than the clock time. Waiting = standing in line for a step other films were using.", ""]
    for name, (n, sec, wait) in sorted(rows.items(), key=lambda r: -(r[1][1] + r[1][2])):
        out.append(f"- {name}: {n} times, {sec / 60:.1f} min" + (f", plus {wait / 60:.1f} min waiting" if wait >= 30 else "") + (f" ({sec / 60 / done:.1f} min a finished film)" if done else ""))
    return out
