"""What code can see in a drawn film before anybody looks, and whether a remark that was made is really gone. Three switches, each off for every run that does not say so.

Why (27 Dec 2026, counted on 13 stored films, build/speed-work/plan-review-4.md): films were rendered and watched with a camera inside a roof, with nobody in a
picture that was about somebody, and with the words lying across a face; and more than half of the serious remarks that still stood after a first mending
had been made before it. Two strangers who see the stills had even named some of them, and the film went out all the same.

  "view_gate"    before a render, three things only: one surface fills the picture, nobody who should be there can be seen, spoken words lie across a face. They
                 go to the shot writer in one repair turn with what the safe-area check measured. "Meant" is an answer. No camera is moved by code.
  "cure_check"   after a mending, whoever marks what the two strangers saw in the stills is given the remarks it was made for and says for each: cured, still
                 there, or not in these stills. What is still there stands first in the writer's check, which exists. No job is added.
  "named_beats"  the one look sends the beats that a remark names and the three shots its writer makes better, not the whole film again. It looks at all of it.

It says what is broken in a picture, never how a story is told. Nothing here knows any brand, format or film."""
import json, re, shutil
from pathlib import Path

import batch_film as F, batch_jobs as J, batch_ledger as L, batch_remarks as M, studio

HERE = Path(__file__).resolve().parent / "view"
STEP = 12  # a map of every twelfth frame, and of the start of every shot
FILLED, MOST, GONE, HALF, SMALL, FACE = .8, .6, .08, .45, .01, .3  # one surface is this much of the picture; or this much, while less than HALF of somebody behind it is seen; less than this of somebody is seen; who is smaller than this in the picture is not asked about; this much of a face under the words
TOP, LINE, SIDE, LETTER = 235 / 1920, 98 / 1920, 165 / 1080, 50 / 1080  # where the kit writes the spoken words (studio-kit/src/text.tsx, Caps): top, height of a line, margin, width of a letter


def on(batch, name):
    return bool((getattr(batch, "build", None) or {}).get(name))


# ---- "view_gate"
def lay(src):
    """The probe is laid into a build of its own. A kit that reads otherwise than expected is no film's fault: then nothing is measured."""
    shutil.copyfile(HERE / "probe.ts", src / "probe.ts")
    for name, pairs in {"core.tsx": [("else draw(s, frame); }", "else draw(s, frame); probe(s, frame); }"), ("export const Rig:", 'import { probe } from "./probe";\nexport const Rig:')],
                        "player.tsx": [("userData={{ alive: !!kind.poses, ", "userData={{ alive: !!kind.poses, sight: id, "),
                                       ("return <group userData={{ held }} position={o.p} rotation={[o.r[0], o.ry + o.r[1], o.r[2]]} scale={o.s}>", "return <group userData={{ held, sight: id }} position={o.p} rotation={[o.r[0], o.ry + o.r[1], o.r[2]]} scale={o.s}>"),
                                       ("const Scene: React.FC = () => { const f = useCurrentFrame();", "const Scene: React.FC = () => { const f = useCurrentFrame(); { const sh = shotAt(f), asked = data.cams[sh].see.map((x: any) => x.id); (globalThis as any).__SIGHT = { f, shot: sh, ids, "
                                        "things: ids.map((id) => ({ id, alive: !!K(id)?.poses || asked.includes(id), face: K(id)?.poses && K(id)?.face ? boxAt({ id, part: \"face\" }, f) : null })) }; }")]}.items():
        text = (src / name).read_text(encoding="utf-8")
        for a, b in pairs:
            if text.count(a) != 1: raise ValueError(f"{name} of the kit has changed: the map of who is seen cannot be laid in")
            text = text.replace(a, b)
        (src / name).write_text(text, encoding="utf-8")


def mapped(way, frames=None):
    """Who is seen in the drawn frames, one row a frame, from the real geometry. Drawn in a build of its own, which is taken away again."""
    import batch_play as P
    film, play, total = way.film, way.got["play"], way.script["frames"]; cams = play["cams"]; frames = frames or sorted({*range(0, total, STEP), *(c["a"] + 1 for c in cams), *(max(c["a"], c["b"] - 2) for c in cams)} & set(range(total)))
    folder = F.stage(way.B.root / "brief.json", way.key, f"sight-{way.B.root.name}-{film['slot']}-t{film['tries']}", total, P.SCENE, dict(cues=[]), None, {"stage.tsx": way.home / "stage.tsx", "board.tsx": way.home / "board.tsx", "play.json": way.desk / "play.json"}, {k: p["row"] for k, p in way.photos.items()})
    try:
        lay(folder / "src"); shutil.copyfile(HERE / "frames.mjs", folder / "sight.mjs")
        with F.step("who is seen", way.key, F.GL):
            code, text = F.run(folder, "node", "sight.mjs", way.key, ",".join(map(str, frames)), "sight.json", studio.browser_path(studio.RUNTIME / "node_modules"), timeout=90)
        if code: raise ValueError(text[-300:])
        return json.loads((folder / "sight.json").read_text(encoding="utf-8"))
    finally:
        F.studio.drop(folder)  # only a build folder: on 27 Dec 2026 this line was handed "." by a stand-in and emptied the skill


def under(words, face):
    """How much of a face lies under the spoken words, 0 to 1. words: the text on the screen. face: [left, right, top, bottom] of the picture."""
    room = 1 - 2 * SIDE; long = len(words) * LETTER; lines = max(1, min(3, -(-long // room))); wide = min(room, long); x0, x1, y0, y1 = (.5 - wide / 2, .5 + wide / 2, TOP, TOP + lines * LINE); a, b, c, d = face
    return max(0, min(x1, b) - max(x0, a)) * max(0, min(y1, d) - max(y0, c)) / max(1e-6, (b - a) * (d - c))


def found(rows, caps=(), fps=None):
    """[(kind, first second, last second, words for the writer)]. Something counts when two pictures in a row show it."""
    fps, out, shots = fps or F.FPS, [], {}
    for r in rows: shots.setdefault(r["shot"], []).append(r)
    said = lambda f: next((" ".join(str(w[0]) for w in c["w"]) for c in caps if c["a"] <= f < c["b"]), "")
    def filled(r):
        if r["flat"] >= FILLED and not any(x["alive"] and x["vis"] >= SMALL for x in r["seen"]): return "one plain surface fills the picture" + (f' ({r["of"]})' if r["of"] else ", a part of the place itself: the camera stands in it or right against it")
        behind = [x["id"] for x in r["seen"] if x["alive"] and x["full"] >= 2 * SMALL and x["vis"] < HALF * x["full"]]
        if r["flat"] >= MOST and not r["of"] and behind: return f"a part of the place stands right before the camera, fills most of the picture and hides most of {', '.join(behind[:4])}"
    def nobody(r):
        who = [x for x in r["seen"] if x["alive"] and x["full"] >= SMALL]
        if who and all(x["vis"] < GONE * x["full"] for x in who): return ", ".join(x["id"] for x in who[:4]) + (" is" if len(who) == 1 else " are") + " in front of the camera, and something hides all of it"
    def bare(r):
        if r["theirs"] < .003: return "nobody and nothing of your list is in the picture, only the place"
    def words(r):
        text = said(r["f"])
        for x in r["seen"] if text else []:
            q = x.get("face")
            if q and q["full"] >= .003 and q["vis"] >= .5 * q["full"] and under(text, q["at"]) >= FACE: return f"the spoken words lie across the face of {x['id']}"
    for rs in shots.values():
        for kind, test, least in (("filled", filled, 2), ("nobody", nobody, 2), ("bare", bare, 3), ("words", words, 2)):
            run = []
            for r in [*rs, None]:
                got = test(r) if r else None
                if got: run.append((r["f"], got)); continue
                if len(run) >= least: out.append((kind, round(run[0][0] / fps, 1), round(run[-1][0] / fps, 1), run[0][1]))
                run = []
    took = []
    for row in sorted(out, key=lambda x: (x[1], ("filled", "nobody", "bare", "words").index(x[0]))):  # one moment is said once, by its plainest name
        if row[0] == "words" or not any(a <= row[2] and row[1] <= z for k, a, z, _ in took if k != "words"): took.append(row)
    return took


ASK = """The film was drawn as a map of who can be seen, with the place and everything in it. In these moments a viewer cannot see what the picture is about:

{rows}

For each: when it is a slip, mend it in the shot list (another side, height or distance of the camera, somebody or something moved, for words across a face the head lower in the picture or the camera a little higher). When you meant it (somebody hides, the dark is the joke, the thing in front is the point), leave it and say so: that is a full answer, and nobody asks again.

Send only what changes, as {{"things": {{...}}, "beats": [...], "meant": [the numbers you leave as they are]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""


def beat_at(way, second):
    return next((b["n"] for b in way.script["beats"] if b["first_frame"] <= second * F.FPS <= b["last_frame"]), None)


def key(way, caps):
    """What a map was made of: the list, the words on the screen and when each beat begins. A line said anew over the same list is another picture."""
    return L.mark([way.shots, [[c["a"], c["b"]] + [w[0] for w in c["w"]] for c in caps], [b["first_frame"] for b in way.script["beats"]]])


def moment(way, kind, beat, said):
    """The name of what a writer says it meant: this fault in this beat as it is staged now. A beat that is staged otherwise, or that carries another number after one was taken out, is another matter."""
    return f"{kind}|{L.mark([{k: v for k, v in b.items() if k != 'n'} for b in way.shots.get('beats') or [] if b.get('n') == beat])}|{said}"


def gate(way):
    """What code sees in the list as it stands, for its writer: [(words, name)]. Empty without the switch, for a list that was looked at already, and when nothing could be measured. `name` keeps what a writer said it meant."""
    batch, film = way.B, way.film
    if not on(batch, "view_gate") or film.get("review") or (film.get("was") or {}).get("review") or film.get("changed") or getattr(batch, "blind", 0) > 1: return []  # a film a person looks at anew, or asked to change, is touched only where they said. After two maps that failed no more are tried
    try:
        caps = spoken_words(way); now = key(way, caps)
        if film.get("mapped") == now: return []
        film["mapped"] = now; rows = found(mapped(way), caps)
    except (J.Limit, J.Stop):
        raise
    except Exception as error:  # a map is never worth a film
        batch.blind = getattr(batch, "blind", 0) + 1; batch.note("faults.jsonl", film=way.key, fault=f"Nobody could map who is seen, so the film goes on without it: {type(error).__name__} {str(error)[-300:]}", trace=""); return []
    out = []
    for kind, a, z, said in rows:
        beat = beat_at(way, (a + z) / 2); name = moment(way, kind, beat, said)
        if name not in (film.get("meant") or []): out.append((f"at {a:g} to {z:g} s" + (f", beat {beat}" if beat else "") + f": {said}", name))
    if out: batch.note("decisions.jsonl", film=way.key, title=film.get("title"), about="who can be seen", found=[x for x, _ in out], decision="told to whoever draws it", reason="Measured on the drawn scene before anything was rendered")
    return out


def asked(rows):
    return ASK.format(rows="\n".join(f"{i}. {x}" for i, (x, _) in enumerate(rows, 1)))


def meant(way, rows, data):
    """What the writer says it meant is not asked again for that beat."""
    got = data.pop("meant", None) if isinstance(data, dict) else None
    if not rows: return
    got = re.split(r"\s*,\s*", got) if isinstance(got, str) and re.fullmatch(r"[\d\s,]+", got) else got
    keep = {int(m[0]) for v in (got if isinstance(got, list) else [got]) if (m := re.search(r"\d+", str(v)))} if got is not None else set()  # the first number of each entry: "1: he hides for 2 seconds" is about 1
    way.film["meant"] = sorted({*(way.film.get("meant") or []), *(name for i, (_, name) in enumerate(rows, 1) if i in keep)})


def also(way, data):
    """What a repair before the check changed was asked for: without this the check after a mending tells the writer to put it back."""
    film = way.film
    if on(way.B, "view_gate") and film.get("redone_for") and isinstance(data, dict): film["redone"] = sorted({*(film.get("redone") or []), *(b.get("n") for b in data.get("beats") or [] if isinstance(b, dict) and isinstance(b.get("n"), int))})


def known(way):
    """The list that leaves the build is the one that is known, also the last correction and a list that was put back: a build of the same list later (the one look begins with one) never asks again,
    or its writer would look at another film than the viewers saw."""
    if on(way.B, "view_gate"):
        try: way.film["mapped"] = key(way, spoken_words(way))
        except Exception: pass


def spoken_words(way):
    spoken = way.desk.parent / "voice.json"; return json.loads(spoken.read_text(encoding="utf-8")).get("caps") or [] if spoken.is_file() else []


def back(way, safe):
    """The list as it played before this check asked for anything: a correction that breaks the player never costs the film."""
    way.shots = None; way.take(safe); way.B.note("faults.jsonl", film=way.key, fault="What was mended for who can be seen could not be played, so the list before it goes on", trace="")


# ---- what a mending lost (for every film, no switch)
LOST = """
LOST ON THE WAY. A beat you send replaces the old one in full, and these steps of the version the viewers saw are missing from yours, so the thing is no longer where it was:
{rows}
Put back what is still needed. What you dropped on purpose stays out.
"""
STAGES = ("at", "go", "ride", "release", "hide", "poof", "size")


def stands(play, name, frame):
    """Where a thing is in a played list at a frame, as (what it stands on or at, its size). None when it is not there."""
    t = (play.get("tracks") or {}).get(name) or {}; last = lambda rows: next((r for r in reversed(rows or []) if r["a"] <= frame), None); at, size = last(t.get("pos")), last(t.get("size"))
    return (at["to"], size["v"]) if at and size and size["v"] else None


def moved(a, b):
    if a is None or b is None: return (a is None) != (b is None)
    (p, s), (q, z) = a, b
    if "p" in p and "p" in q: return max(abs(x - y) for x, y in zip(p["p"], q["p"])) > .08 or not .8 < s / z < 1.25
    return p != q or not .8 < s / z < 1.25


def placed(x):
    if x is None: return "not in the picture"
    to = x[0]; return "at " + json.dumps([round(v, 2) for v in to["p"]]) if "p" in to else f'on {to["on"]}' if to.get("on") else f'beside {to["by"]}' if to.get("by") else "where it was let go"


def dropped(old, new, had, now):
    """What a mended beat no longer says about a thing, and where the thing therefore stands otherwise at the end of that beat, though it came into the beat as before. old, new: (shot list, play.json). had, now: {beat: its last frame}.
    27 Dec 2026: a first mending put a lamp aside, the second sent the beat anew without that step, and the lamp stood before somebody in the film that went out."""
    out, beats = [], lambda d: {b.get("n"): b.get("do") or [] for b in d.get("beats") or [] if isinstance(b, dict)}; a, b = beats(old[0]), beats(new[0])
    for n in sorted(set(a) & set(b) & set(had) & set(now)):
        if a[n] == b[n]: continue
        said = {m.get("who") for m in b[n] if any(k in m for k in STAGES)} | {m.get("who") for m in b.get(n + 1) or [] if any(k in m for k in STAGES) and isinstance(m.get("t"), (int, float)) and m["t"] <= .5}  # a step that only moved over the edge into the next beat is not lost
        for name in dict.fromkeys(m.get("who") for m in a[n] if any(k in m for k in STAGES)):
            if name in said or name not in (new[0].get("things") or {}): continue
            was, is_ = stands(old[1], name, had[n]), stands(new[1], name, now[n])
            before = lambda play, ends: stands(play, name, ends[n - 1]) if n - 1 in ends else None
            if moved(before(old[1], had), before(new[1], now)): continue  # the beats before it tell it otherwise too: that is another staging, nothing was lost
            if moved(was, is_): out.append(f'- beat {n}: "{name}" was {placed(was)}; your beat says nothing of it, so now it is {placed(is_)}')
    return out


def lost(way, spans):
    """For the writer's check after a mending, against the version the viewers saw. Nothing when that cannot be read: a hint is never worth a film."""
    import batch_versions as VS
    try:
        seen = way.film.get("seen") or []; home, had = VS.whole(way.desk.parent, VS.number(seen[-1]["video"])) if seen else (None, None)
        if not had: return ""
        read = lambda name: json.loads((home / "desk" / name).read_text(encoding="utf-8")); rows = dropped((read("shots.json"), read("play.json")), (way.shots, way.got["play"]), {b["n"]: round(b["end_s"] * F.FPS) - 1 for b in had["beats"]}, {n: z for n, (_, z) in spans.items()})
    except Exception as error:
        way.B.note("faults.jsonl", film=way.key, fault=f"What the mending lost could not be read: {type(error).__name__} {str(error)[-300:]}", trace=""); return ""
    if rows: way.B.note("decisions.jsonl", film=way.key, title=way.film.get("title"), about="lost in a mending", found=rows[:12], decision="told to whoever draws it", reason="Its beat was sent anew without the step that had put it there")
    return LOST.format(rows="\n".join(rows[:12])) if rows else ""


# ---- what is never allowed is really gone (for every film, no switch)
PROMISE, NAME = "Never allowed, a promise", "Never allowed, the brand name"  # a promise may stand in the words alone. That a name cannot be read is disproved by one viewer who read it, so it is not held


def asked_again(*a, **how):
    import batch_ask
    return batch_ask.still(*a, **how)


def unasked(film, found):
    """For the save of a new viewing: what is still open from the versions before, as if it were there. A stop, or a fault that ends this film's work, between the viewing and the reader never leaves a
    version behind that looks sound (V.best, batch_ask.carried and the rescue go by what a version is found to hold)."""
    import batch_judge as V
    return [] if M.has(found, V.UNSEEN) else [x for x in (film.get("forbidden") or {}).get("rows") or [] if not M.has(found, x)]


def gone(batch, film, way, found, beats, att):
    """What the newest version is found to hold, with everything never allowed that an earlier viewing had seen and that is not surely gone.
    27 Dec 2026: viewers saw something never allowed, the mending left it, new viewers did not mention it, and the film went out without a word. In six stored cases the writer had always changed something,
    so holding on to an unchanged list was not enough. Now: a list and words that were not changed hold it still; for any other version one blind reader is asked about that very thing. Only a plain no
    clears it, as for an earlier drawing (batch_ask.still). Whoever is unsure leaves it standing, and then the film is mended or replaced within its usual number of rounds, never held for ever. When nobody can look at all, the batch pauses, twice at most until somebody has looked again: then it counts as still there. It never pauses when the newest viewers named something never allowed themselves: the film is mended in any case, and the old thing goes on its list.
    Called after the viewing was saved: a stop or a limit in here asks again at the next start, and never loses what the viewers said."""
    import batch_judge as V
    seen = film.get("seen") or []; one = seen[-1] if seen else None
    if not one or one.get("sure") or M.has(found, V.UNSEEN): return found
    found = [x for x in found if M.text(x) not in (one.get("open") or [])]
    had = film.get("forbidden") or {}; now = L.mark(way.shots) if getattr(way, "shots", None) is not None else None; words = L.mark([[b.get("say"), b.get("written")] for b in beats])
    old = [x for x in had.get("rows") or [] if not M.has(found, x)]; same = [x for x in old if now and had.get("list") == now and (had.get("words") == words or not x.startswith(PROMISE))]; ask = [x for x in old if x not in same]; there, unread = [], had.get("unread", 0)
    forced = any(M.starts(x, ("Never allowed",)) and not M.starts(x, (NAME,)) for x in found)
    if ask:
        for _ in range(2):
            there, looked = asked_again(batch.jobs, film, att / one["video"], beats, ask, one.get("long") if film.get("landed") else None)
            if looked: unread = 0; break
        else:
            unread += not forced; had["unread"] = unread; batch.save()  # the third sitting in which nobody can look takes it as still there: the film is mended or replaced, and never stands in the way of the others for ever
            if unread < 3 and not forced: raise J.Limit(f"{film.get('slot')} was mended ({'; '.join(ask)[:160]}) and nobody could look whether that is gone, asked twice ({film.get('not_looked') or 'no reason was given'}). Start the same command again, it is looked at then", "unread")
        batch.note("decisions.jsonl", film=film.get("slot"), title=film.get("title"), about="something never allowed", found=ask, decision=f"{one['video']}: {len(ask) - len(there)} of {len(ask)} gone",
                   reason="It was seen in the version before, and the viewers of this one did not mention it: one reader was asked about that alone" if looked else f"Nobody could look, so it counts as still there: {film.get('not_looked') or 'no reason was given'}")
    found = [*found, *(M.record(x, beats) for x in [*same, *there])]; rows = [M.text(x) for x in found if M.starts(x, ("Never allowed",)) and not M.starts(x, (NAME,))]
    if rows: film["forbidden"] = dict(list=now, words=words, rows=rows, **(dict(unread=unread) if unread else {}))
    else: film.pop("forbidden", None)
    if rows or had: one["found"] = found; one["sure"] = True; one.pop("open", None); batch.save()
    return found


# ---- "cure_check"
CURED = """

THE PICTURES WERE MENDED BEFORE THIS, because viewers of the whole film had said these things. The strangers were told none of it:
{rows}
For each of them, only by what the strangers saw in the pictures of that moment (what you say here does not stand in "faults" a second time): "cured" (they saw what it should be), "still there" (they stumbled over the same thing, or took it for the same wrong thing), or "not in these stills" (a matter of sound, pace, length or feeling, a moment none of these pictures shows, or you cannot tell). Add to your answer "remarks": {{"1":{{"now":"cured, still there or not in these stills","saw":"what they saw that shows it, in a few words"}}}}, with every number in it."""
STILL = "STILL THERE after your mending, a remark you were given: "


def answers(batch, film, answer):
    """What the writer said to each remark, by its number: a remark it left for a reason is not told to it as if it had forgotten it."""
    if on(batch, "cure_check"): film["own"] = {str(int(m[0])): " ".join(str(a.get("answer")).split())[:200].rstrip(".") + "." for a in (answer if isinstance(answer, list) else []) if isinstance(a, dict) and a.get("answer") and (m := re.search(r"\d+", str(a.get("n") or "")))}


def remarks(batch, film, only):
    """The remarks the last mending was made for, as its writer was shown them. Only at the check after a mending."""
    return L.remarks(film.get("redone_for")) if on(batch, "cure_check") and only is not None and film.get("redone_for") else []


def before_it(batch, film):
    """The beats of the version the remarks were said of: their seconds are that film's seconds."""
    import batch_versions as VS
    seen = film.get("seen") or []; return (VS.whole(batch.folder(film), VS.number(seen[-1]["video"]))[1] or {}).get("beats") if seen else None


def now_at(second, old, new):
    """The same moment in the film as it is now, when beats got another length. Nothing when its beat is gone."""
    if not old: return second
    b = next((b for b in old if b["start_s"] <= second < b["end_s"]), old[-1]); n = next((x for x in new if x.get("n") == b.get("n")), None)
    return None if n is None else n["start_s"] + (second - b["start_s"]) * (n["end_s"] - n["start_s"]) / max(.01, b["end_s"] - b["start_s"])


def shown(rows, beats, frames, have, most=8, old=None):
    """Frames at the seconds the remarks name, so that the stills show those moments and not only the middle and the end of a beat."""
    out = []
    for _, words in rows:
        one = M.record(words, beats)
        if one["from_s"] is None: continue
        a, z = one["from_s"], one["to_s"] if one["to_s"] is not None else one["from_s"]; at = now_at((a + z) / 2, old, beats)
        if at is None: continue
        f = round(at * F.FPS)
        if 0 <= f < frames and all(abs(f - x) > 8 for x in [*have, *out]): out.append(f)
    return sorted({*have, *out[:most]})


def cures(rows):
    return CURED.format(rows="\n".join(f"{n}. {x[:420]}" for n, x in rows)) if rows else ""


def still(batch, film, rows, got):
    """The lines for the writer about what is still there, first in its check. The record keeps the count for the report."""
    if not rows: return []
    said = got.get("remarks") if isinstance(got, dict) else None; said = said if isinstance(said, dict) else {}; lines, count = [], {"cured": 0, "still there": 0, "not in these stills": 0, "no answer": 0}; own = film.get("own") or {}
    for n, words in rows:
        row = said.get(str(n)); row = row if isinstance(row, dict) else dict(now=row or ""); now = str(row.get("now") or "").strip().lower()
        now = "no answer" if not now else "not in these stills" if "not in" in now else "cured" if now.startswith("cured") else "still there" if "still" in now or "not cured" in now else "cured" if "cured" in now else "not in these stills"; count[now] += 1
        if now == "still there": lines.append(STILL + words.split(". Do: ")[0][:500] + (f". They saw: {str(row.get('saw')).strip()[:200]}" if str(row.get("saw") or "").strip() else "") + (f". You had answered: {own[str(n)]} If that is why you left it, and it still holds, leave it" if own.get(str(n)) else ""))
    film["cures"] = [*(film.get("cures") or []), dict(count, after=len(film.get("seen") or []))]
    return lines


# ---- "named_beats"
def beats_of(words, beats):
    """Every beat a remark is about: those it names, else the one its second lies in."""
    where = words.partition(". Where: ")[2].split(". Do: ")[0]; named = set(); where = re.sub(r"\d+(?:\.\d+)?(?:\s*(?:to|and|-|\u2013)\s*\d+(?:\.\d+)?)?\s*s(?:ec\w*)?\b", "", where or words.split(". Do: ")[0])  # seconds are no beats: "beats 2 and 3, 5 to 12 s"
    for run in re.findall(r"\bbeats?\s+((?:\d{1,2}(?:\s*(?:,|and|to|-|\u2013)\s*)*)+)", where, re.I):
        for a, z in re.findall(r"(\d{1,2})(?:\s*(?:to|-|\u2013)\s*(\d{1,2}))?", run): named |= set(range(int(a), int(z or a) + 1))
    have = {b.get("n", i) for i, b in enumerate(beats, 1)}
    return named & have if named else {x for x in [M.record(words, beats)["beat"]] if x}


def reasons(batch, film, fix):
    """For the one look: which beats somebody said something about."""
    if not on(batch, "named_beats"): return ""
    named, open_ = set(), []
    for n, words in L.remarks(fix):
        got = beats_of(words, film["beats"]); named |= got
        if not got: open_.append(n)
    for line in film.get("stills") or []: named |= beats_of(line, film["beats"])
    return ("\nSEND ONLY WHAT HAS A REASON. Look at the whole film, every beat of it. " + (f"What was said above is about beat {', '.join(map(str, sorted(named)))}. " if named else "Nobody named a beat. ")
            + (f"Remark {', '.join(map(str, open_))} name{'s' if len(open_) == 1 else ''} no beat and may be about the whole story: send every beat that needs to change for {'it' if len(open_) == 1 else 'them'}. " if open_ else "")
            + "Send of those the ones you change, the shots you make better as their director (three at most), and a beat that must follow because the one before it now ends otherwise. Every other beat stays word for word as it was watched: sending it again costs minutes and can break what worked.\n")
