"""The eyes of the blind readers (switch "eyes"): pictures of a film at their true times, each marked with its true second, from the very first frame on.
Dense where a film is won or lost (its first two seconds, and the seconds around the place where the drawing becomes the real clip), one a second between.
Without the switch a reader gets what it always got: batch_clear.glimpses and batch_sheets.sheets. No AI, no judgment."""
import json, shutil, subprocess, tempfile
from pathlib import Path
import batch_film as F

DENSE, OPEN, NEAR = .25, 2.0, 2.0  # seconds between two pictures where it matters, how long that lasts at the start, and on both sides of the join


def facts(video):
    """Frames a second, the number of frames and the length of a film file."""
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=r_frame_rate,nb_read_packets", "-of", "json", str(video)], check=True, capture_output=True, text=True).stdout
    row = json.loads(got)["streams"][0]; a, b = row["r_frame_rate"].split("/"); fps = int(a) / int(b); n = int(row["nb_read_packets"])
    return fps, n, n / fps


def drawn(batch, film, video):
    """The second at which the drawn part ends. A version that was watched knows its frames; else it is the film's length less the clip's."""
    import batch_landing
    known = [v for v in film.get("seen") or [] if v.get("frames")]
    for v in known:
        if v.get("video") == Path(video).name: return v["frames"] / F.FPS
    _, _, long = facts(video); real = batch_landing.clip_of(batch, film) if film.get("landed") else None
    guess = long - float(real.get("seconds", 3)) if real else long
    return next((v["frames"] / F.FPS for v in reversed(known) if abs(v["frames"] / F.FPS - guess) < .25), guess)  # the joined clip's own length is off by a frame or two


def wanted(fps, frames, end, every=1.0):
    """The frames a reader sees: every quarter second at the start and around the end of the drawing, one in `every` seconds between, and always the first and the last."""
    long, times, at = frames / fps, set(), 0.0
    while at < long:
        near = at < OPEN or end - NEAR <= at < end + NEAR
        times.add(round(at, 3)); step = DENSE if near else every
        following = at + step
        if at < end - NEAR < following: following = end - NEAR  # the dense part begins exactly where it should
        at = following
    if 1 < end < long - .5: times |= {end - .23, end - .1}  # the drawing fades into the clip in a third of a second (endcard.BLEND): two pictures from inside it, or it looks like a hard cut
    got = {min(frames - 1, round(t * fps)) for t in times}
    return sorted({n for n in got if n < frames - 1 - fps / 10} | {0, frames - 1})


def pictures(video, numbers, folder, width=540):
    """These very frames of the film, by their numbers: [(frame, file)]."""
    numbers = sorted(set(numbers)); folder.mkdir(parents=True, exist_ok=True)
    pick = "+".join("(" + "+".join(f"eq(n\\,{n})" for n in numbers[i:i + 40]) + ")" for i in range(0, len(numbers), 40))  # ffmpeg gives up on a sum of a hundred
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-vf", f"select='{pick}',scale={width}:-2", "-fps_mode", "passthrough", "-q:v", "2", str(folder / "%04d.jpg")], check=True)
    made = sorted(folder.glob("[0-9][0-9][0-9][0-9].jpg"))
    if len(made) != len(numbers): raise F.Fault(f"{len(numbers)} pictures were asked of {Path(video).name} and {len(made)} came")
    return list(zip(numbers, made))


def sheet(video, out, name, end, every=1.0, cols=5, rows=2, width=230):
    """Sheets of what `wanted` names, each picture marked with its true second. Returns the names of the sheets in order."""
    import media_sheets
    fps, frames, _ = facts(video); out.mkdir(parents=True, exist_ok=True); temp = Path(tempfile.mkdtemp(prefix="eyes-"))
    try:
        got = pictures(video, wanted(fps, frames, end, every), temp)
        media_sheets.grid([(f"{n / fps:.2f}s", p) for n, p in got], out, name, cols, rows, width=width)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return sorted((p.name for p in out.glob(f"{name}-*.jpg")), key=lambda x: int(x[len(name) + 1:-4]))


def strip(video, second, out, name="strip", width=230):
    """A move: six frames at twelve a second, side by side, from this second on. Near the end of the film the strip begins earlier."""
    import media_sheets
    fps, frames, _ = facts(video); step = fps / 12; first = max(0, min(round(second * fps), frames - 1 - round(5 * step)))
    numbers = [min(frames - 1, first + round(i * step)) for i in range(6)]; temp = Path(tempfile.mkdtemp(prefix="strip-")); out.mkdir(parents=True, exist_ok=True)
    try:
        media_sheets.grid([(f"{n / fps:.2f}s", p) for n, p in pictures(video, numbers, temp)], out, name, 6, 1, width=width)
        (out / f"{name}-1.jpg").replace(out / f"{name}.jpg")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return f"{name}.jpg", numbers
