"""Two films side by side, seen by readers who do not know which is which (switch "eyes"; the tool `shorts.py pair` always looks this way).

Each film is shown at its true times (batch_eyes.py), and beside that its moves as strips: for two films of the same length every stretch in which their pictures differ,
for films of different lengths the first two seconds, each cut and the join to the real clip. Each film has its own words. Each film stands first equally often,
as near as the number of readers allows. "About the same" is an answer. The readers hear nothing, so a pair proves nothing about sound."""
import math, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import batch_eyes as E, batch_film as F, batch_jobs as J

FEW, PROOF, MOST = 3, 9, 20  # readers inside a batch, readers for a proof, strips of one film
APART = .5  # two pictures differ from this much of 255 on
NAMES = ("k", "m")  # the folders: letters that say nothing about which film is A or B, or which is newer
LOOK = """You are 12 years old and look at {what}. Version A is in the folder {a}, version B in the folder {b}. In each folder open these files, in this order: {files}. {words}
- The pictures named clip show the whole film from its first frame to its last, with the true second on each. They stand closer together at the start and near the end, that does not mean it is slower there.
- The pictures named moves show moves: each row is one short stretch of six pictures at the seconds written on them, from left to right.

Which one would you rather send to a friend? Look at three things: in which one is the story easier to follow, in which one does something look wrong or odd on the screen, and in which one is the moment that matters funnier or warmer. A small slip that is over in half a second counts less than one that stays in the picture. When you really see no difference that would matter to you, say "same": that is a good answer, never pick one by chance.

Shape: {{"opened":"yes when you opened every picture, else no","better":"A, B or same","why":"one plain sentence","wrong_in_better":"what still looks wrong in the better one, or nothing"}}"""


def small(video):
    """Every frame of a film, small and grey, as numbers."""
    import numpy as np, subprocess
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, "u1").reshape(-1, 160, 90).astype("int16")


def where(videos, beats, ends):
    """The seconds at which a strip of each film begins: (first film's, second film's)."""
    import batch_facts
    sizes = [E.facts(v) for v in videos]
    if abs(sizes[0][1] - sizes[1][1]) <= 2:  # the same length: where do the pictures differ?
        a, b = (small(v) for v in videos); n = min(len(a), len(b)); far = abs(a[:n] - b[:n]).mean((1, 2)); fps = sizes[0][0]
        spans = [(x["start_s"], x["end_s"]) for x in beats or []] or [(i * 2.0, i * 2.0 + 2) for i in range(math.ceil(n / fps / 2))]
        last = max(e for _, e in spans)
        if last < n / fps - .3: spans.append((last, n / fps))  # the real clip after the story
        out = []
        for s, e in spans:
            part = far[int(s * fps):int(e * fps)]
            if len(part) and part.max() > APART: out.append((max(0, s + float(part.argmax()) / fps - .2)))
        return (out[:MOST], out[:MOST])
    each = []
    for video, end in zip(videos, ends):
        open_, new = [0, .5, 1, 1.5], [max(0, c - .2) for c in batch_facts.cuts(video) if c > 2]; room = MOST - len(open_) - bool(end)
        if len(new) > room: new = [new[round(i * (len(new) - 1) / (room - 1))] for i in range(room)]  # more cuts than strips: spread over the whole film, never only its first half
        each.append(sorted(open_ + new + ([end - .3] if end else [])))
    return tuple(each)


def strips(video, seconds, out, width=200):
    """One sheet of moves after another, five rows each: a row is six frames at twelve a second."""
    import media_sheets
    if not seconds: return []
    fps, frames, _ = E.facts(video); step = fps / 12; rows = []
    for s in seconds:
        first = max(0, min(round(s * fps), frames - 1 - round(5 * step))); rows.append([min(frames - 1, first + round(i * step)) for i in range(6)])
    temp = Path(tempfile.mkdtemp(prefix="moves-"))
    try:
        got = dict(E.pictures(video, [n for r in rows for n in r], temp)); media_sheets.grid([(f"{n / fps:.2f}s", got[n]) for r in rows for n in r], out, "moves", 6, 5, width=width)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return sorted((p.name for p in out.glob("moves-*.jpg")), key=lambda x: int(x[6:-4]))


def words(beats):
    if beats is None: return None
    rows = [f"{b['start_s']:.1f} to {b['end_s']:.1f} s, {how}: {b[k].strip()}" for b in beats for k, how in (("say", "heard, and shown as a caption"), ("written", "written on the screen, nobody says it")) if str(b.get(k) or "").strip()]
    return "The words of this video, in order.\n\n" + ("\n".join(rows) or "There are none.") + "\n"


def turns(readers, first=False):
    return [bool(i % 2) ^ first for i in range(readers)]


def compare(ask, films, readers=FEW, what="two versions of the same short video, before and after somebody worked on it", first=False):
    """films: two of dict(video, beats or None, end or None). Returns what every reader who answered said: [(0, 1 or None for about the same, why)]."""
    room = Path(tempfile.mkdtemp(prefix="pair-"))
    try:
        at = where([f["video"] for f in films], films[0]["beats"] or films[1]["beats"], [f.get("end") for f in films]); files, told = [], any(f["beats"] is not None for f in films)
        for name, film, seconds in zip(NAMES, films, at):
            out = room / name; out.mkdir(); end = film.get("end") or E.facts(film["video"])[2]
            files.append(E.sheet(film["video"], out, "clip", end, 1.0, width=300) + strips(film["video"], seconds, out))
            if told: (out / "words.md").write_text(words(film["beats"]) or "Not known for this video.\n", encoding="utf-8")
        def look(turned):
            a, b = (1, 0) if turned else (0, 1); lists = [", ".join(files[i]) for i in (a, b)]
            prompt = LOOK.format(what=what, a=NAMES[a], b=NAMES[b], files=lists[0] if lists[0] == lists[1] else f"in {NAMES[a]}: {lists[0]}; in {NAMES[b]}: {lists[1]}",
                                 words="Each folder has a words.md with the words of that video: read both." if told else "You see the pictures only, without their words.")
            try:
                got = ask(prompt, ["opened", "better"], kind="reader", folder=room, tools="Read", blind=True)
            except (J.Limit, J.Stop):
                raise
            except J.Fault:
                return None
            pick = str(got["better"]).strip().lower()
            if not J.yes(got["opened"]): return None
            return (None, str(got.get("why") or "")) if pick.startswith(("same", "about the same")) else ((a, b)["ab".index(pick[0])], str(got.get("why") or "")) if pick[:1] in ("a", "b") else None
        with ThreadPoolExecutor(readers) as pool:
            return [v for v in pool.map(look, turns(readers, first)) if v]
    finally:
        shutil.rmtree(room, ignore_errors=True)


def said(votes):
    """The count, in words that claim no more than it shows."""
    a, b, same = (sum(v[0] == x for v in votes) for x in (0, 1, None)); n = len(votes)
    verdict = "nobody answered" if not n else "no difference seen" if same * 2 >= n else f"the {'first' if a > b else 'second'} one, {max(a, b)} of {n}" if a != b else "no difference seen"
    return dict(readers=n, for_a=a, for_b=b, same=same, verdict=verdict)


def only_pace(batch, film, old, new):
    """Whether nothing but how long something lasts was changed from the one version to the other (switch "pace"): a silent beat's length, or a line said in fewer words."""
    rows = (film.get("tried") or [])[old.get("tried", 0):new.get("tried", 0)]
    return bool(batch.build.get("pace") and rows) and old.get("looks", 0) == new.get("looks", 0) and all(x.get("pace") or x.get("sits_in") == "length" for x in rows)


def older(batch, film, old, new, a, b):
    """Whether the version before goes out: more readers liked it better, or, when only the pace was changed, as many did, or nobody saw a difference and somebody found the new one too fast. A new one that lasts longer is not kept back by a split vote.
    The owner: slightly slower is better than slightly too fast. That nobody sees a difference is no vote for the slow one: these readers see still pictures and cannot feel pace, viewers of the whole film did."""
    import batch_cause as W  # here, because it imports what imports this
    fast = lambda v: any(W.FAST.search(W.said(x)) for x in v["found"])
    return a > b or a == b and only_pace(batch, film, old, new) and old.get("long", 0) >= new.get("long", 0) and (a > 0 or fast(new) and not fast(old))
