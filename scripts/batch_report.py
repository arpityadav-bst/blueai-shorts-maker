"""The report of a batch: what was made, what was decided for the owner, what failed, what was paid for and what nobody checked."""
import json, time
import core


def write(self, t0):
    import batch
    HOME = batch.HOME  # the same home the batch works in
    films = self.mine; done = [f for f in films if f["state"] == "done"]
    jobs = [json.loads(x) for x in (self.dir / "jobs.jsonl").read_text(encoding="utf-8").splitlines()] if (self.dir / "jobs.jsonl").is_file() else []
    read = lambda name: [json.loads(x) for x in (self.dir / name).read_text(encoding="utf-8").splitlines()] if (self.dir / name).is_file() else []
    core.write_json(self.root / "films/posting.json", {f["slot"]: dict(platform=f["platform"], file=f"{f['slot']}.mp4", seconds=f["seconds"], idea=f["idea"]["title"], **f.get("post", {})) for f in done}, replace=True)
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
    lines += ["## Films", ""] + [f"- {f['slot']} ({f['platform']}, {f['seconds']:.0f} s, idea {f['tries']} of its slot): {f.get('post', {}).get('title') or f['title']}" for f in done]
    lines += [f"- {f['slot']}: NOT made, {f.get('why') or 'it ran out of ideas'}. See the decisions below" if f["state"] == "short" else f"- {f['slot']}: NOT made, stopped at: {f['state']}"
              for f in films if f["state"] != "done"]
    lines += ["", "## Decided for you", ""] + [f"- {d['film']} {d.get('title', '')}, {d['about']}: {d['decision']}. {d.get('fix') or ''} {d.get('reason', '')}".strip() for d in read("decisions.jsonl")]
    lines += ["", "## Faults written down", ""] + ([f"- {x['film']}: {x['fault'][:200]}" for x in read("faults.jsonl")] or ["- none"])
    lines += ["", "## Paid for", "", f"- Voice ({self.cfg.get('voice')}): {self.spent():.2f} US dollars on fal.ai, all sittings." if self.spent() else "- Nothing. The voice was the free one."]
    aside = self.dir / "voice-cache/bought/filter-set-aside.txt"
    if aside.is_file():
        lines += ["", "## Lines the voice maker's own word filter refused, bought again without that filter", ""] + ["- " + x for x in dict.fromkeys(aside.read_text(encoding="utf-8").splitlines()) if x.strip()]
    lines += ["", "## Not checked", "", "- Nobody heard the voice, the music or the effects. The words were checked by speech to text, the loudness was measured.",
              "- The titles, descriptions and hashtags were written by one writer and read by nobody. Dashes and web addresses were removed by rule. Read them before posting.",
              "- Nothing was uploaded or claimed in a registry."]
    (self.root / "films/report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dict(state="PAUSED" if self.paused else "STOPPED" if self.stop else "DONE" if len(done) == len(films) else "SHORT", made=len(done), asked=len(films), report=str(self.root / "films/report.md"), films=str(self.root / "films"),
                **({"fault": self.stop} if self.stop else {}))
