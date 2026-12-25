"""How a film arrives at the real place, thing or screen: which clip it ends on, how the two are joined, and one blind look at every real clip before it is used.
Two joins ("build": {"landing": ...}): "today" (the film closes, then the clip begins) and "lead" (the film's music runs on, the clip's own chord and air begin
under the last drawn picture, the name comes later). "none": no clip is joined on.

  python -B -X utf8 scripts/batch_landing.py RUN      one blind viewer looks at the real clips of a run's brief and ranks them. Each clip is looked at once, for every run"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import core, batch_film as F, endcard

SEEN = Path(__file__).resolve().parents[1] / "state/clip-viewer.json"
LOOK = """These are {n} short real video clips of {brand} ({kind}). Each picture named below is one clip: four moments of it, left to right and top to bottom.
{rows}

Open every picture once, open nothing else, and look closely. For each clip answer:
- "face": is there a person whose face somebody who knows them would recognise? A back, a far figure or a blurred face is no. "yes" or "no".
- "young": is there anybody who looks younger than 18? "yes" or "no".
- "others": is there a name, a logo, a mark, a user name or words that belong to somebody other than {brand}? Its own sign or name is no. "yes" or "no".
- "where": only when one of them is yes: which of the four moments, and what you saw.
- "dull": would you look away: too dark, blurred, nothing in it? "yes" or "no".
Then "best": the clips you would most want to be at, hold or use yourself, best first, three at most.

Shape: {{"opened":"yes or no","clips":{{"clip name":{{"face":"","young":"","others":"","where":"","dull":""}}}},"best":["clip names"]}}"""


# ---- the join
def clip_of(batch, film):
    """The real clip this film ends on, or nothing."""
    return None if batch.card else batch.clips[film["platform"]].get(film.get("lands_on")) or batch.cfg.get("landing")


def way(batch, film=None):
    """The join of this run. A film whose viewers stumbled over its end may have its own."""
    return (film or {}).get("landing") or (getattr(batch, "build", None) or {}).get("landing", "today")


def landing(batch, film):
    """The same, as this run wants it: with "none" no clip is joined on."""
    return None if way(batch, film) == "none" else clip_of(batch, film)


def lead_in(folder):
    """The film is mixed to run on into its clip: no closing chord of its own."""
    path = Path(folder) / "cues.json"; core.write_json(path, dict(core.read(path), lands=True), replace=True)


def said_until(att):
    """The second in which the last spoken word ends, from the voice itself. 0 when nobody speaks."""
    import batch_facts
    return (batch_facts.speech(att / "voice.wav") or [(0, 0)])[-1][1] if (att / "voice.wav").is_file() else 0


def join(batch, video, real, key, lead=False, said=0, out=None):
    """The real clip joined on. Returns the new length."""
    with F.step("landing", key):
        return endcard.land(video, batch.root / str(real["file"]), batch.brief["brand"], str(real.get("words") or batch.brief.get("product_kind") or ""), float(real.get("from", 0)), float(real.get("seconds", 3)), float(real.get("speed", 1)), out=out,
                            shows=str(real.get("shows") or ""), name_at=float(real.get("name_at", .625)), named=real.get("name") is not False, lead=lead, said=said)


def told(real, lead):
    """What the maker of the pictures must know about what follows their last frame."""
    shows = real.get("shows") or "a real clip"
    more = " Your last drawn picture may lead into it, when the story lets it: somebody looks towards it, the same sign or thing stands in it, a move goes the way the clip goes. A choice, no duty." if lead else ""
    return f"Code itself adds about three seconds of the real thing with the name on it ({shows}). End on your own last drawn picture: never put a real photo or a name card at the end yourself" + ("." + more if more else "")


# ---- one look at every real clip
def sheet(clip, out):
    """Four moments of a clip on one picture."""
    from PIL import Image
    long = endcard.facts(clip)[3]; page = Image.new("RGB", (1080, 1440), "black")
    with tempfile.TemporaryDirectory() as t:
        for i in range(4):
            one = Path(t) / f"{i}.png"; subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0, min(long - .1, long * (i + .5) / 4)):.2f}", "-i", str(clip), "-frames:v", "1", str(one)], check=True)
            with Image.open(one) as got: got = got.convert("RGB"); got.thumbnail((536, 716)); page.paste(got, (i % 2 * 540 + 2, i // 2 * 720 + 2))
    page.save(out, quality=92)


STRICT = ("face", "young", "others")  # what may hurt the brand: only a plain no clears a clip


def look(clips, brand, kind, ask):
    """What one blind viewer says of each clip nobody looked at yet: {name: row}. `ask(folder, prompt)` gives the answer as a record. Kept by the file itself, so a clip is looked at once."""
    known = core.read(SEEN) if SEEN.is_file() else {}; new = {k: p for k, p in clips.items() if core.file_id(p) not in known or known[core.file_id(p)].get("unsure")}
    if new:
        room = Path(tempfile.mkdtemp(prefix="clips-"))
        try:
            for k, p in new.items(): sheet(p, room / f"{k}.jpg")
            got = ask(room, LOOK.format(n=len(new), brand=brand, kind=kind, rows="\n".join(f"- {k}.jpg: the clip {k}" for k in new)))
        finally:
            shutil.rmtree(room, ignore_errors=True)
        core.check(str(got.get("opened")).lower().startswith("yes") and set(new) <= set(got.get("clips") or {}), "The viewer of the clips did not look at all of them")
        best = [k for k in got.get("best") or [] if k in new]
        for k, p in new.items():
            row = got["clips"][k] if isinstance(got["clips"][k], dict) else {}; said = {x: {True: "yes", False: "no"}.get(row.get(x)) if isinstance(row.get(x), bool) else str(row.get(x) or "").strip().lower() for x in ("face", "young", "others", "dull")}
            unsure = any(not re.match(r"(yes|no)\b(?! idea)", said[x]) for x in STRICT)  # "maybe, one looks about 16" is no no: not used now, and asked again next time
            known[core.file_id(p)] = dict({x: not re.match(r"no\b(?! idea)", said[x]) if x in STRICT else said[x].startswith("yes") for x in said}, where=str(row.get("where") or "")[:300], brand=brand, clip=k, rank=best.index(k) + 1 if k in best else 0, **(dict(unsure=True) if unsure else {}))
        SEEN.parent.mkdir(parents=True, exist_ok=True); core.write_json(SEEN, known, replace=True)
    return {k: known[core.file_id(p)] for k, p in clips.items()}


def refused(row):
    """Why a clip may hurt the brand, or nothing. It is one of the two strict things."""
    why = [word for key, word in (("face", "a face somebody could recognise"), ("young", "somebody who looks under 18"), ("others", "somebody else's name, mark or words")) if row[key]]
    return " and ".join(why) + (f" ({row['where']})" if row["where"] else "") if why else ""


def usable(real, name):
    """A clip that a blind viewer refused is on no film, also when somebody asks for it by its name."""
    known = core.read(SEEN) if SEEN.is_file() else {}; path = Path(str(real["file"])); why = refused(known[core.file_id(path)]) if path.is_file() and core.file_id(path) in known else ""
    core.check(not why, f"The clip {name} is not used: a blind viewer saw {why}. Cut another one with adapters/brand_clip.py")


def report(batch, films):
    """Which real clip ended each film and why, and what only this brand has but no clip shows."""
    rows = [f"- {f['slot']}: ends on {f.get('lands_on') or 'the clip of the order'}" + (f", {f['lands_why']}" if f.get("lands_why") else "") for f in films if f.get("landed")]
    rows += [f"- No real clip shows this yet: {o['what']}" for o in (batch.up.only if getattr(batch, "up", None) else []) if o["shown_by"] == "no clip"]
    return ["", "## The real shots at the end", "", *rows] if rows else []


def order(names, rows):
    """The ones a stranger would most like to be at first, the dull ones last. Nobody's choice is taken away."""
    return sorted(names, key=lambda k: (rows[k]["dull"], rows[k]["rank"] or 9) if k in rows else (False, 9))


def looked(batch):
    """Before the first idea: with the reader clip_viewer a clip that may hurt the brand is not offered, with clip_rank the strongest stand first. A viewer who fails costs nothing."""
    want = {x for x in ("clip_viewer", "clip_rank") if x in batch.build["readers"]}; found = {k: Path(batch.root / str(c["file"])) for rows in batch.clips.values() for k, c in rows.items() if Path(str(c["file"])).suffix.lower() in (".mp4", ".mov", ".webm")}
    if not want or not found: return {}
    import batch_jobs as J
    try:
        rows = look(found, batch.brief["brand"], str(batch.brief.get("product_kind") or ""), lambda room, prompt: batch.jobs.ask("clip viewer", "all", prompt, ["opened", "clips"], kind="reader", folder=room, tools="Read", blind=True))
    except (J.Limit, J.Stop): raise
    except Exception as error:
        batch.note("faults.jsonl", film="all", fault="Nobody could look at the real clips: " + str(error)[-300:]); return {}
    if "clip_viewer" in want:
        for k, why in {k: refused(r) for k, r in rows.items()}.items():
            if why:
                for some in batch.clips.values(): some.pop(k, None)
                batch.note("decisions.jsonl", film="all", title="", about="real clip", found=[k], decision="not used", reason="A blind viewer saw " + why)
        if not any(batch.clips.values()): batch.note("faults.jsonl", film="all", fault="A blind viewer cleared none of the real clips, so these films end without the real place. Cut others with adapters/brand_clip.py")
    if "clip_rank" in want:
        for p, some in batch.clips.items(): batch.clips[p] = {k: some[k] for k in order(some, rows)}
        page = batch.root / "brief-more.json"; have = core.read(page) if page.is_file() else {}; core.write_json(page, dict(have, clip_order=order(found, rows)), replace=True)
    return rows


def main(name):
    """The clips of a run's brief, looked at now."""
    sys.path.insert(0, str(core.HOME / "adapters")); import claude_reviews as R
    root = core.HOME / "runs" / core.identifier(name); brief = core.read(root / "brief.json"); clips = {k: root / r["file"] for k, r in (brief.get("assets") or {}).items() if r.get("type") == "clip" and (root / str(r.get("file"))).is_file()}
    rows = look(clips, brief["brand"], str(brief.get("product_kind") or ""), lambda room, prompt: R.parse(R.ask(str(room), "sonnet", prompt, look=True)["result"]))
    return {k: dict(rows[k], refused=refused(rows[k])) for k in order(clips, rows)}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), ensure_ascii=False, indent=1))
