"""A film in a bought look whose pictures and clips are handed in as files, made elsewhere, and the blind look at every clip.

batch.json: "way": "clips", "look": "...", "bought_from": "files". Nothing is ever bought then. What a film needs next is written into
runs/RUN/bought/SLOT/wanted.md: which file, how long, made from which reference pictures, in which words. The two sheets of a format go into
runs/RUN/bought/sheets-FORMAT/. A film that lacks a file waits, the others go on, and the same batch command picks it up once the file lies there.
A picture handed in as cast, place, things or p-NN may be .jpg, .png or .webp; a clip is p-NN.mp4. A clip that was made straight from the sheets
needs no first picture: its own first frame is taken."""
import hashlib, shutil, subprocess, sys, threading
from pathlib import Path

import core, batch_jobs as J

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "adapters"))
PICTURES, J_LOCK = (".jpg", ".jpeg", ".png", ".webp"), threading.Lock()


def on(B):
    return str(B.cfg.get("bought_from") or "") == "files"


def reader(B):
    """Whether every clip is seen by a blind viewer: always when it was made elsewhere, else with the reader `clip_viewer`."""
    return on(B) or "clip_viewer" in (getattr(B, "build", None) or {}).get("readers", [])


def mark(*parts):
    seal = hashlib.sha256()
    for p in parts:
        seal.update(p.read_bytes() if isinstance(p, Path) else str(p).encode("utf-8")); seal.update(b"|")
    return seal.hexdigest()[:24]


def folder_of(B, out):
    """Where the files of this film, or of this format's sheets, are handed in."""
    slot = next((p for p in Path(out).parts[::-1] if p in B.cards), None)
    return B.root / "bought" / (slot or Path(out).parent.name)


def frame(video, second, out):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{second:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "3", str(out)], capture_output=True, check=True)


def opened(path, out):
    """A handed-in picture as the jpg the batch works with, or why it cannot be one."""
    from PIL import Image, ImageOps
    try:
        with Image.open(path) as image:
            whole = ImageOps.exif_transpose(image).convert("RGB")
        whole.save(out, quality=95)
    except (OSError, ValueError) as why:
        return f"it cannot be opened as a picture ({str(why)[:80]})"
    return "" if whole.height > whole.width or Path(out).stem in ("cast", "things") else f"it is {whole.width} by {whole.height}, not upright"


def take(B, out, words, refs=(), seconds=None):
    """The handed-in file for `out`, checked and copied there. A file that was already used for other words is an old one and is asked for anew. Raises Waits when it is not there."""
    import fal_media as M
    out = Path(out); home = folder_of(B, out); home.mkdir(parents=True, exist_ok=True)
    book = home / "taken.json"; whole = all(Path(r).is_file() for r in refs)  # a picture it is made from is still missing: nobody can say yet what this file was made for
    asked = mark(words, *[Path(r) for r in refs]) if whole else ""
    clip = out.suffix == ".mp4"
    with J_LOCK:
        rows = core.read(book) if book.is_file() else {}
    used = rows.get(out.name) or {}; stale = lambda p: whole and used.get(mark(p), asked) != asked  # every file ever taken, with what it was made for
    there = sorted((p for s in ((".mp4",) if clip else PICTURES) if (p := home / (out.stem + s)).is_file()), key=lambda p: -p.stat().st_mtime)
    found = next((p for p in there if mark(p) not in used), None) or next((p for p in there if not stale(p)), None) or next(iter(there), None)  # a new file goes before the one that was taken already, whatever its ending
    own = home / (out.stem + ".mp4") if not clip and out.stem.startswith("p-") else None
    if own and not (own.is_file() and (not found or stale(found) and mark(own) not in (rows.get(own.name) or {}))): own = None
    if own: found = None
    why, file = "" if found or own else "it is not there yet", found or own
    if not why:
        now = mark(file)
        if stale(file):
            why = "the file there was made for the words or the picture before this change. Put a new one in its place"
        elif clip:
            shutil.copyfile(file, out)
            try: wide, high, long = M.shape(out)
            except Exception as error: why = f"it cannot be read as a clip ({type(error).__name__})"
            else: why = f"it is {wide} by {high}, not upright" if wide >= high else f"it lasts {long:.1f} s, too short for its beat of {seconds:.1f} s" if seconds and long < seconds * .5 else ""
        elif found: why = opened(found, out)
        else:
            try: frame(own, 0, out)
            except (OSError, subprocess.SubprocessError): why = f"{own.name} is there but its first frame cannot be read"
        if not why:
            if whole:
                with J_LOCK:
                    core.write_json(book, {**(core.read(book) if book.is_file() else {}), out.name: {**used, now: asked}}, replace=True)
            return out
    out.unlink(missing_ok=True)
    raise J.Waits(f"{out.name}: {why}", [dict(file=str(home / out.name), why=why, words=words, seconds=seconds, refs=[str(r) for r in refs])])


def gather(jobs):
    """Every piece is asked for, then all that is missing is said at once, in one list a person can work from."""
    lacking = []
    for job in jobs:
        try: job()
        except J.Waits as error: lacking += error.rows
    if not lacking: return
    lacking = list({r["file"]: r for r in lacking}.values()); home = Path(lacking[0]["file"]).parent
    lines = ["# Wanted for this film", "", "Make these, put them here under exactly these names, and start the batch command again. Nothing here buys anything.", ""]
    for r in lacking:
        lines += [f"## {Path(r['file']).name}", "", f"- Why: {r['why']}", *([f"- At least {r['seconds']:.1f} seconds, upright (9:16)"] if r["seconds"] else ["- Upright (9:16)"]),
                  *([f"- Made from: {', '.join(r['refs'])}"] if r["refs"] else []), "", r["words"], ""]
    (home / "wanted.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    raise J.Waits(f"Waits for {len(lacking)} file{'s' * (len(lacking) != 1)} in {home}: " + ", ".join(Path(r["file"]).name for r in lacking) + f". What each must show is in {home / 'wanted.md'}", lacking)


# ---- the makers' own way of being told
def maker(B):
    """The row of the maker these clips come from: named in batch.json ("maker") when they are handed in, else the one the batch buys from."""
    import makers
    if on(B): return makers.find(B.cfg.get("maker")) if B.cfg.get("maker") else None
    return makers.buys("good" if str(B.cfg.get("clips") or "") == "fine" else "cheap")


def form(B):
    """What the clip writer is asked for besides, when this maker has a way of its own."""
    row = maker(B); tell = (row or {}).get("tell")
    if not tell: return ""
    return (f'\nThese clips are made with {row["name"]}. It wants to be told in this order: {tell["order"]}. So direct every beat like a film, with four more things: "camera": the shot size, the angle and the height of the camera, '
            f'the lens (wide, standard or long) and at most one slow move, in 6 to 20 words' + (f', in the words this maker follows ({tell["camera_words"]})' if tell.get("camera_words") else "")
            + '; "light": where the light comes from, its colour and how hard or soft it is, in 3 to 12 words; "near": one thing close to the lens that gives the picture depth, or empty; "pace": how fast the moment is, and whether it holds '
            'still before something happens, in 2 to 8 words. "motion" then holds only who does what, and "sound" names every sound of the action, the quiet before a hit too.')


def words(B, shot, kit, motion, usual):
    """The words for one clip: in the maker's own order when it has one, else as they always were."""
    tell = (maker(B) or {}).get("tell")
    if not tell: return usual
    who = ", ".join(shot["who"]) if shot.get("who") else ""
    where = f"The place: {kit['place'][:260]}" if shot.get("at_place", True) else ""
    sound = ", ".join(str(s[0]) for s in shot.get("sound") or [])
    have = dict(camera=shot.get("camera"), near=shot.get("near") and f"Close to the lens: {shot['near']}", who=who and f"In the shot: {who}", motion=motion, pace=shot.get("pace") and f"Pace: {shot['pace']}", place=where,
                light=shot.get("light") and f"Light: {shot['light']}", look=f"Look: {kit['look']}", sound=sound and f"Sounds of the action: {sound}")
    order = [k for k in tell.get("parts") or ("camera", "near", "who", "motion", "pace", "place", "light", "look", "sound") if k in have]  # the maker's own order where its guide gives one
    parts = [have[k] for k in order + [k for k in have if k not in order]] + [tell["same"], "The same people, nobody new, nobody's lips move as if speaking. No cut, no writing appears", tell["silent"]]  # what must not appear stands last and stays short: these makers have no field for it
    return "\n".join(str(p).strip().rstrip(".") + "." for p in parts if p)


def with_sheets(B, kit):
    """How this maker takes the sheets instead of a first picture, for whoever makes the clip by hand."""
    tell = (maker(B) or {}).get("tell")
    return "" if not tell or not tell.get("reference") else "\n\nMade from the sheets instead of a first picture: " + " ".join(tell["reference"].format(n=n, what=what) for n, what in ((1, "the faces, hair and clothes of the people"), (2, "the place")))


# ---- every clip is seen before it is joined
SEEN = """The files {names} show ONE moving clip of a few seconds, picture by picture in order, each with its second. It is one part of a short video for {brand}.
cast.jpg shows the people of the video, place.jpg its place{things}.{real} The clip should look like: {look}. In it this should be seen: {show}

Read every file and answer plainly. "ok" is no only when one of these is so, and then "problem" says which, at which second:
- a person has another face, other hair or other clothes than on cast.jpg, or changes within the clip
- the place is another one than on place.jpg although the clip should play there ({at_place}), or it changes within the clip
- a thing jumps, melts, appears or vanishes, goes through something, or stands where it cannot stand; a hand, a face or a body is plainly wrong
- what should be seen does not happen
- somebody looks under 18, a famous or real person is recognisable, another brand is seen, there are letters or a watermark, or the name "{brand}" is written wrong{truth}
A clip you would have filmed differently is fine.
Shape: {{"ok":"yes","problem":""}}"""


def look(B, desk, home, kit, script, shots, n, clip, real=None, lifelike=False, things=None):
    """What a blind viewer finds wrong with one clip, or nothing. They get eight moments of it beside the sheets, and the real photo when the film claims to be filmed."""
    import fal_media as M, media_sheets
    room = Path(desk) / f"clip-{n:02d}"; core.clear(room); room.mkdir(parents=True)
    try:
        long = M.shape(clip)[2]; rows = []
        for i in range(8):
            at = min(long - .05, long * (i + .5) / 8); frame(clip, at, room / f"f{i}.png"); rows.append((f"{at:.1f} s", room / f"f{i}.png"))
        media_sheets.grid(rows, room, "clip", 4, 2, (), 400)
        for _, p in rows: p.unlink(missing_ok=True)
        for name in ("cast.jpg", "place.jpg"): shutil.copyfile(Path(home) / name, room / name)
        if things and Path(things).is_file(): shutil.copyfile(things, room / "things.jpg")
        else: things = None
        there = shots[n - 1].get("at_place", True); hold = bool(real and lifelike and there)
        if hold: shutil.copyfile(real, room / "real.jpg")
        beat = next(b for b in script["beats"] if b["n"] == n)
        said = B.jobs.ask("clip viewer", f"{Path(desk).parent.name} beat {n}", SEEN.format(names=", ".join(sorted(p.name for p in room.glob("clip-*.jpg"))), brand=B.brief["brand"], things=", things.jpg the things that must look the same everywhere" if things else "",
                          real=" real.jpg is a real photo of the brand's own place or product." if hold else "", look=kit["look"], show=beat["show"], at_place="it should" if there else "this one plays somewhere else",
                          truth="\n- the place or product is finer, larger or richer than on real.jpg: it must be the same thing, not a better one" if hold else ""), ["ok"], kind="reader", folder=room, tools="Read", blind=True)
        return "" if J.yes(said["ok"]) else str(said.get("problem") or "it does not fit the film")[:240]
    finally:
        core.clear(room)

