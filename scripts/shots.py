"""A shot list becomes a film the player can draw. No AI and no judgment: every name is checked, every time becomes a frame.

The writer's shot list (references/shots.md) uses names and seconds inside a beat. `build` turns it into play.json for
studio-kit/src/player.tsx (frames, tracks per thing, camera shots), the sound cues, and the frames worth looking at.
What is wrong comes back as plain sentences, all at once, in `Bad`."""
import math, re, sys

sys.dont_write_bytecode = True
FPS = 30
VIEWS = dict(front=[.1, .25, 1], left=[-.7, .3, 1], right=[.7, .3, 1], high=[0, .8, 1], low=[.35, .06, 1], side_left=[-1, .15, .25],
             side_right=[1, .15, .25], top=[0, 1, .3], behind=[.1, .3, -1])
SHAPES = dict(box=(.5, .5, .5), ball=(1, 1, 1), cyl=(1, .5, 1), cone=(1, .5, 1), cap=(.5, 1, .5))  # half the size of a shape at size 1
EFFECTS = "pop whoosh thud ding boing tick squeak chop knock chirp drum fire wind ice heart snap glass cloth".split()
STEP = set("t who at pop fall go len gait arc ease ride release face pose args mood turn size hide poof set fx sound loud amp".split())
NAME = r"[a-z][a-z0-9_]{0,23}"
WORDY = {"text", "lines", "word", "words"}  # a thing with one of these settings carries words: they must never be cut or lie under the captions
CAPTIONS = [0, 0, 1, .255]             # the band at the top where the spoken words are shown


class Bad(Exception):
    """The shot list cannot be played as written. `errors` says why, one plain sentence each."""
    def __init__(self, errors):
        self.errors = list(dict.fromkeys(errors))[:16]
        super().__init__("\n".join("- " + e for e in self.errors))


def amp(step):
    return min(.6, max(.05, float(step["amp"]))) if isinstance(step.get("amp"), (int, float)) and not isinstance(step.get("amp"), bool) else .25


def v3(value, scale=False):
    if scale and isinstance(value, (int, float)) and not isinstance(value, bool):
        value = [value] * 3
    ok = isinstance(value, list) and len(value) == 3 and all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and abs(n) <= 5000 for n in value)  # a stage may set its places far apart
    return [round(float(n), 4) for n in value] if ok else None


def window(platform):
    """The part of the picture that the app's buttons and the captions leave free, as left, top, right, bottom from 0 to 1."""
    import layouts
    x, y, r, b = layouts.published(platform, "organic")["text_safe"]
    return [round(x + .02, 4), round(max(y, .255) + .01, 4), round(r - .025, 4), round(b - .02, 4)]


def words(vocab, story=False, life=0):
    """What a board offers, as the page a writer reads. `story` is the short page for those who write ideas and scripts: what exists, not how it is moved."""
    size = lambda b: f"{b[0]:g} wide, {b[1]:g} tall"
    out = ["PLACES (x is right, y is up, z is towards the viewer, in metres, the ground is y 0)"]
    out += [f"- {n}{'' if story else ' ' + str(p['p'])}: {p['note']}" for n, p in vocab["places"].items()]
    out += ["", "KINDS OF THING"]
    first = {}  # a list that several kinds share is written out once
    for n, q in vocab["kinds"].items():
        out.append(f"- {n} ({'actor' if q['actor'] else 'prop'}, {size(q['box'])}{', carries the brand name' if q['brand'] else ''}): {q['note']}")
        for label, key in (("settings", "set"), ("poses and moves", "poses"), ("moods", "moods"), ("ways of walking", "gaits"), ("points on it", "points")):
            if not q.get(key):
                continue
            if story and key != "poses":
                continue
            same = first.setdefault((key, repr(sorted(q[key].items()))), n)
            if same != n:
                out.append(f"  {label}: the same as {same}")
            elif story:
                out.append("  can: " + ", ".join(q[key]))
            else:
                out.append(f"  {label}: " + "; ".join(f"{m} ({note})" if note else m for m, note in q[key].items()))
    if life and not story and any(q["actor"] for q in vocab["kinds"].values()):
        out += ["", "WHAT PEOPLE DO WITHOUT BEING TOLD: " + ("they shift their weight a little and their heads drift, each in their own time. So nobody stands like a statue, but it is no action: who feels something still needs a step"
                                                          if vocab.get("life") else "nothing beyond what a pose does by itself. Somebody who stands long needs a step: a turn, a look, a hand")]
    if not story:
        out += ["", "EFFECTS AT A POINT: " + ("; ".join(f"{n} ({note})" for n, note in vocab["fx"].items()) or "none") + "; shake (the camera shakes, amp 0.1 to 0.5)"]
    return "\n".join(out)


def surprised(beat):
    """The frame of the word a surprise beat waits for, or 0 when it is no such beat."""
    word = beat.get("voice_starts_frame")
    return word if str(beat.get("feel")) == "surprise" and word and word - beat["first_frame"] >= 4 else 0


def holds(beats):
    """The surprise beats as the player wants them: [first frame, the word, end]. Until the word nothing stirs."""
    return [[b["first_frame"], surprised(b), b["last_frame"] + 1] for b in beats if surprised(b)]


def photos_alive(tracks, things, kinds):
    """Things that are a photo or a frame by their name and carry people who live on in it, with those people."""
    out = {}
    for name, tr in tracks.items():
        for seg in tr["pos"] if kinds.get(things[name].get("kind"), {}).get("actor") else []:
            on = seg["to"].get("on") or seg["to"].get("by")
            if on and re.search("photo|picture|frame", on) and not any(r["v"] and r["a"] <= seg["a"] + 1 for r in tr.get("still", [])):
                out.setdefault(on, []).append(name)
    return {on: list(dict.fromkeys(names)) for on, names in out.items()}


def when(beat, t, err):
    """A time inside a beat, as a frame of the film."""
    first, end = beat["first_frame"], beat["last_frame"]
    if isinstance(t, (int, float)) and not isinstance(t, bool):
        f = first + round(t * FPS)
    else:
        m = re.fullmatch(r"\s*(word|end)\s*(?:([+-])\s*(\d+(?:\.\d+)?))?\s*", str(t))
        if not m or (m[1] == "word" and "voice_starts_frame" not in beat):
            err(f'beat {beat["n"]}: "t": {t!r} is not a time. Use seconds from the start of the beat, "end", "end-0.4"' + (', "word" or "word+0.3"' if "voice_starts_frame" in beat else " (this beat has no spoken line, so no \"word\")"))
            return first
        f = (beat["voice_starts_frame"] if m[1] == "word" else end) + (-1 if m[2] == "-" else 1) * round(float(m[3] or 0) * FPS)
    return min(max(f, first), end)  # a time past the end of its beat happens at the end: settled here, not sent back to the writer


def blocks_of(name, rows, err, photos=None):
    """A new thing made of a few shapes: checked, and measured for the camera. A block may be a real picture."""
    out, lo, hi, wide = [], 1e9, -1e9, 0
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24:
        err(f'thing "{name}": "blocks" is a list of 1 to 24 shapes. A new thing is simple: the fewest shapes that read as it'); return [], [1, 1, .5]
    for b in rows:
        at, turn = v3(b.get("at", [0, 0, 0])), v3(b.get("turn", [0, 0, 0]))
        color = b.get("color", "#FFFFFF")
        if not at or not turn or not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(color)):
            err(f'thing "{name}": every block needs "at": [x, y, z], and "color" as #RRGGBB'); continue
        if "photo" in b:
            p, size = (photos or {}).get(b["photo"]), b.get("size")
            if not p:
                err(f'thing "{name}": no real picture "{b["photo"]}". There are: {", ".join(photos or {}) or "none for this film"}'); continue
            if isinstance(size, (int, float)) and not isinstance(size, bool) and 0 < size <= 30:
                size = [float(size), round(size / p["ratio"], 3)]  # one number is its width, the picture keeps its shape
            if not (isinstance(size, list) and len(size) == 2 and all(isinstance(n, (int, float)) and 0 < n <= 30 for n in size)):
                err(f'thing "{name}": a real picture needs "size": its width, or [width, height]'); continue
            half = (size[0] / 2, size[1] / 2); out.append(dict(photo=p["file"], size=size, at=at, turn=turn))
        elif "text" in b:
            size = b.get("size")
            if not (isinstance(size, list) and len(size) == 2 and all(isinstance(n, (int, float)) and 0 < n <= 30 for n in size)) or not str(b["text"]).strip() or len(str(b["text"])) > 28:
                err(f'thing "{name}": words need "text" (28 letters at most) and "size": [width, height]'); continue
            if re.search(r"https?://|www\.|[\u2013\u2014]", str(b["text"])):
                err(f'thing "{name}": no web address and no dash in words on a thing'); continue
            half = (size[0] / 2, size[1] / 2); out.append(dict(text=str(b["text"]), size=size, at=at, turn=turn, color=color))
        else:
            size = v3(b.get("size", 1), scale=True)
            if b.get("shape") not in SHAPES or not size or min(size) <= 0:
                err(f'thing "{name}": a block needs "shape" ({", ".join(SHAPES)}) and "size" as one number or [x, y, z], all above 0'); continue
            h = SHAPES[b["shape"]]; half = (size[0] * h[0], size[1] * h[1]) if not any(turn) else (max(size[i] * h[i] for i in range(3)),) * 2
            out.append(dict(shape=b["shape"], size=size, at=at, turn=turn, color=color))
        lo, hi, wide = min(lo, at[1] - half[1]), max(hi, at[1] + half[1]), max(wide, abs(at[0]) + half[0])
    if not out:
        return [], [1, 1, .5]
    return out, [round(max(.2, wide * 2), 3), round(max(.2, hi - lo), 3), round((hi + lo) / 2, 3)]


def build(shots, script, vocab, platform, brand, checks=True, photos=None, life=0):
    """play.json, the cues and the frames to look at. Raises Bad with everything that is wrong, also for a list of the wrong shape. `photos`: the real pictures this film may show.
    `life`: the film is drawn with life, and its list may use the words of references/shots-life.md."""
    try:
        return compiled(shots, script, vocab, platform, brand, checks, photos or {}, life)
    except Bad:
        raise
    except (TypeError, KeyError, AttributeError, ValueError, IndexError) as error:
        raise Bad([f'The shot list has the wrong shape somewhere ({type(error).__name__}: {str(error)[:120]}). "things" is an object of objects, "beats" a list of objects, '
                   '"cam" and "do" are lists of objects, "see" is a list, "set" and "args" are objects, and "is", "who", "pose", "mood", "gait" are plain names'])


def compiled(shots, script, vocab, platform, brand, checks, photos, life=0):
    errors, tips = [], []; err, tip = errors.append, tips.append  # an error cannot be played or breaks the brand; a tip is advice for the director, who may leave it
    if not isinstance(shots, dict) or not isinstance(shots.get("things"), dict) or not isinstance(shots.get("beats"), list):
        raise Bad(['The shot list is one object with "things" (an object) and "beats" (a list)'])
    beats, frames, kinds = {b["n"]: b for b in script["beats"]}, script["frames"], vocab["kinds"]; known = STEP | ({"still"} if life else set())
    things, tracks, state = {}, {}, {}
    for name, t in shots["things"].items():
        if not re.fullmatch(NAME, str(name)) or name in vocab["places"] or not isinstance(t, dict):
            err(f'thing "{name}": a name is lower case letters, digits and _, and not the name of a place'); continue
        if "blocks" in t:
            rows, box = blocks_of(name, t["blocks"], err, photos)
            things[name] = dict(blocks=rows, box=box, **({"words": True} if any("text" in r or "photo" in r for r in rows) else {}), **({"photo": True} if any("photo" in r for r in rows) else {}))
        elif t.get("is") in kinds:
            extra = sorted(set(t.get("set") or {}) - set(kinds[t["is"]]["set"]))
            if extra:
                err(f'thing "{name}": {t["is"]} has no setting {", ".join(extra)}. It has: {", ".join(kinds[t["is"]]["set"]) or "none"}')
            things[name] = dict(kind=t["is"], set={k: v for k, v in (t.get("set") or {}).items() if k not in extra},
                                **({"words": True} if kinds[t["is"]]["brand"] or kinds[t["is"]].get("words") or WORDY & set(kinds[t["is"]]["set"]) else {}))
        else:
            err(f'thing "{name}": "is" must be one of {", ".join(kinds)}, or give "blocks" for a new simple thing'); continue
        tracks[name] = dict(pos=[], ry=[], pose=[], mood=[], rot=[], size=[], set=[])
        state[name] = dict(placed=None, shown=False, on=None, texts=[str(v) for k, v in (t.get("set") or {}).items() if k in WORDY])
    if sum("blocks" in t for t in things.values()) > 2 and checks:
        tip('More than two new things made of "blocks" in one film. Use the kinds the stage has for the rest')
    kind = lambda name: kinds.get(things[name].get("kind"), {})
    fx, cues, cams, did, look = [], [], [], {}, set()

    def carries(name, other):
        """True when `other` is `name` itself or rides on it, however far up."""
        seen = []
        while other in state and other not in seen:
            if other == name:
                return True
            seen.append(other); other = state[other]["on"]
        return False

    def point(value, where, me=None):
        """A place in the world as the player reads it: a fixed point, or a point beside a thing."""
        off = [0, 0, 0]
        if isinstance(value, dict) and "by" in value:
            off = v3(value.get("off", [0, 0, 0])); value = value["by"]
            if not off:
                err(f'{where}: "off" is [x, y, z]'); return None
        if isinstance(value, str):
            if value in vocab["places"]:
                return dict(p=[round(a + b, 4) for a, b in zip(vocab["places"][value]["p"], off)])
            if value in things:
                if state[value]["placed"] is None:
                    err(f'{where}: "{value}" is not placed yet at that time'); return None
                if me and carries(me, value):
                    err(f'{where}: "{me}" cannot be placed or turned by "{value}", which is itself or rides on it. Give a point [x, y, z]'); return None
                return dict(by=value, off=off)
            err(f'{where}: "{value}" is not a place or a thing. Places: {", ".join(vocab["places"])}'); return None
        p = v3(value)
        if not p:
            err(f'{where}: a point is [x, y, z], the name of a place, the name of a thing, or {{"by": name, "off": [x, y, z]}}')
        return dict(p=p) if p else None

    def lift(to, h):
        return dict(to, p=[to["p"][0], to["p"][1] + h, to["p"][2]]) if "p" in to else dict(to, off=[to["off"][0], to["off"][1] + h, to["off"][2]])

    def show(name, a, pop=False):
        if not state[name]["shown"]:
            size = next((r["v"] for r in reversed(tracks[name]["size"]) if r["v"] > .1), 1)  # what was hidden comes back as big as it was: at 1 a small spoon came back as a bar across the picture (27 Dec 2026). What had shrunk to nothing before does not come back as nothing
            tracks[name]["size"].append(dict(a=a, b=a + (7 if pop else 0), v=size, pop=bool(pop))); state[name]["shown"] = True
        if state[name]["placed"] is None:
            state[name]["placed"] = a

    def puff(a, name):
        if "puff" in vocab["fx"]:
            fx.append(dict(f=a, fx="puff", on=name))

    for row in sorted(shots["beats"], key=lambda r: r.get("n") if isinstance(r, dict) and isinstance(r.get("n"), int) else 10 ** 6):
        beat = beats.get(row.get("n")) if isinstance(row, dict) else None
        if not beat:
            err(f'"beats": every entry needs "n", one of {sorted(beats)}'); continue
        for c in row.get("cam") or []:
            cams.append((when(beat, c.get("t", 0), err), beat["n"], c))
        hold = surprised(beat)  # the surprise: the picture holds still until the word, so an earlier step happens on it
        todo = sorted(((max(when(beat, s.get("t", 0), err), hold), i, s) for i, s in enumerate(row.get("do") or []) if isinstance(s, dict)), key=lambda x: x[:2])
        did[beat["n"]] = did.get(beat["n"], []) + [a for a, _, _ in todo]
        for a, _, s in todo:
            where, name = f'beat {beat["n"]}, step at {s.get("t", 0)}', s.get("who")
            if set(s) - known:
                err(f'{where}: unknown {", ".join(sorted(set(s) - known))}. A step may hold: {", ".join(sorted(known))}'); continue
            n = round(float(s["len"]) * FPS) if isinstance(s.get("len"), (int, float)) and 0 <= s["len"] <= 20 else None
            look.update({a + 2, a + (n or 0)})
            if "sound" in s:
                if s["sound"] in EFFECTS:
                    cues.append([s["sound"], round(a / FPS, 3), min(1, max(.1, float(s.get("loud", .6)))) if isinstance(s.get("loud", .6), (int, float)) else .6])
                else:
                    err(f'{where}: no sound "{s["sound"]}". Sounds: {" ".join(EFFECTS)}')
            if name is None:
                if s.get("fx") == "shake":
                    fx.append(dict(f=a, fx="shake", amp=amp(s)))
                elif "fx" in s:
                    to = point(s.get("at"), where) if s["fx"] in vocab["fx"] else err(f'{where}: no effect "{s["fx"]}". Effects: {", ".join(vocab["fx"])}, shake')
                    if to:
                        fx.append(dict(f=a, fx=s["fx"], **({"p": to["p"]} if "p" in to else {"on": to["by"], "off": to["off"]})))
                elif "sound" not in s:
                    err(f'{where}: a step needs "who", or only a sound or an effect')
                continue
            if name not in things:
                err(f'{where}: "who": "{name}" is not in "things"'); continue
            st, tr, k = state[name], tracks[name], kind(name)
            cut = {"cut": True} if "at" in s else {}  # a thing that jumps to a new place is there at once, with its turn, pose and mood
            moved = [key for key in ("at", "go", "ride", "release") if key in s]
            if len(moved) > 1:
                err(f'{where}: one of at, go, ride, release in a step, not {" and ".join(moved)}'); continue
            if st["placed"] is None and not ({"at", "ride"} & set(s)):
                err(f'{where}: "{name}" is not in the picture yet. Its first step needs "at" (or "ride")'); continue
            if "at" in s:
                to = point(s["at"], where, name)
                if to:
                    fall = s.get("fall")
                    if isinstance(fall, (int, float)) and fall > 0:
                        tr["pos"] += [dict(a=a, b=a, to=lift(to, float(fall))), dict(a=a, b=a + 8, to=to, ease="in")]
                        fx.append(dict(f=a + 8, fx="shake", amp=.3)); puff(a + 8, name); cues.append(["thud", round((a + 8) / FPS, 3), .8]); look.add(a + 10)
                    else:
                        tr["pos"].append(dict(a=a, b=a, to=to))
                    show(name, a, s.get("pop")); st["on"] = None
            if "go" in s:
                to = point(s["go"], where, name)
                gait = s.get("gait")
                if gait is not None and gait not in k.get("gaits", {}):
                    err(f'{where}: "{name}" has no way of walking "{gait}". It has: {", ".join(k.get("gaits", {})) or "none"}'); gait = None
                if k.get("gaits") and gait is None and "arc" not in s:
                    tip(f'{where}: "{name}" slides. If it should walk, give "gait" ({", ".join(k["gaits"])}), or "arc" for a jump or a throw')
                if to:
                    b = a + max(2, n if n is not None else 21)
                    arc = float(s["arc"]) if isinstance(s.get("arc"), (int, float)) else 0
                    tr["pos"].append(dict(a=a, b=b, to=to, arc=arc, ease=s.get("ease") if s.get("ease") in ("io", "in", "out", "lin", "back") else ("lin" if gait else "io"), **({"gait": gait} if gait else {})))
                    if k.get("actor") and "face" not in s and gait:
                        tr["ry"].append(dict(a=a, heading=id(tr["pos"][-1])))
                    if any(other["a"] == a and other["to"].get("by") == name for other in tracks.get(to.get("by"), {}).get("pos", [])):
                        err(f'{where}: "{name}" and "{to["by"]}" go to each other at the same moment. Give one of them a point [x, y, z]')
                    st["on"] = None; look.add(b); show(name, a)
            if "ride" in s:
                r = s["ride"] if isinstance(s["ride"], dict) else dict(on=s["ride"])
                on, at = r.get("on"), r.get("at", [0, 0, 0])
                chain, up = [], on
                while up in state and up not in chain:
                    chain.append(up); up = state[up]["on"]
                if on not in things or on == name or name in chain:
                    err(f'{where}: "ride" needs "on": a thing that is not "{name}" itself and does not ride on it')
                elif state[on]["placed"] is None:
                    err(f'{where}: "{on}" is not in the picture yet, so nothing can ride on it')
                elif isinstance(at, str) and at not in kind(on).get("points", {}):
                    err(f'{where}: "{on}" has no point "{at}". It has: {", ".join(kind(on).get("points", {})) or "none, give [x, y, z] in its own units"}')
                elif not isinstance(at, str) and not v3(at):
                    err(f'{where}: "ride" "at" is a point name or [x, y, z] in the units of "{on}"')
                else:
                    tr["pos"].append(dict(a=a, b=a + (n or 0), to=dict(on=on, at=at if isinstance(at, str) else v3(at)), arc=float(s["arc"]) if isinstance(s.get("arc"), (int, float)) else 0))
                    show(name, a, s.get("pop")); st["on"] = on; look.add(a + (n or 0) + 1)
            if "release" in s:
                if s["release"] not in ("stay", "fall"):
                    err(f'{where}: "release" is "stay" or "fall"')
                tr["pos"].append(dict(a=a, b=a, to=dict(stay=True))); st["on"] = None
                if s["release"] == "fall":
                    box = k.get("box") or things[name].get("box") or [1, 1]
                    tr["pos"].append(dict(a=a, b=a + 7, to=dict(floor=round(box[1] / 2 - (box[2] if len(box) > 2 and box[2] is not None else box[1] / 2), 3)), ease="in")); look.add(a + 8)
            if "face" in s:
                if isinstance(s["face"], (int, float)) and not isinstance(s["face"], bool):
                    tr["ry"].append(dict(a=a, v=float(s["face"]), **cut))
                else:
                    to = point(s["face"], where, name)
                    if to:
                        tr["ry"].append(dict(a=a, toward=to, **cut))
            if "pose" in s:
                if s["pose"] in k.get("poses", {}):
                    tr["pose"].append(dict(a=a, name=s["pose"], args=s.get("args") if isinstance(s.get("args"), dict) else {}, **cut))
                else:
                    err(f'{where}: "{name}" has no pose "{s["pose"]}". It has: {", ".join(k.get("poses", {})) or "none, it is a prop"}')
            if "still" in s:
                if not k.get("actor"):
                    err(f'{where}: "still" is for somebody with a body. "{name}" is a prop, it stirs only when a step says so')
                elif bool(s["still"]) != bool(tr.get("still") and tr["still"][-1]["v"]):
                    tr.setdefault("still", []).append(dict(a=a, v=bool(s["still"])))
            if "mood" in s:
                if s["mood"] in k.get("moods", {}):
                    tr["mood"].append(dict(a=a, name=s["mood"], **cut))
                else:
                    err(f'{where}: "{name}" has no mood "{s["mood"]}". It has: {", ".join(k.get("moods", {})) or "none"}')
            if "turn" in s:
                turn = v3(s["turn"])
                tr["rot"].append(dict(a=a, b=a + (n if n is not None else 6), v=turn)) if turn else err(f'{where}: "turn" is [x, y, z] in radians')
            if s.get("hide") or s.get("poof"):
                tr["size"].append(dict(a=a, b=a + (3 if s.get("poof") else 0), v=0)); st["shown"] = False
                if s.get("poof"):
                    puff(a, name)
            elif "size" in s:
                if isinstance(s["size"], (int, float)) and 0 < s["size"] <= 40:
                    tr["size"].append(dict(a=a, b=a + (n if n is not None else 0 if cut else 6), v=float(s["size"]))); st["shown"] = True
                else:
                    err(f'{where}: "size" is a number above 0 (1 is its normal size). Use "hide": true to take it away')
            if "set" in s:
                extra = sorted(set(s["set"] if isinstance(s["set"], dict) else {"?": 0}) - set(k.get("set", {})))
                if extra:
                    err(f'{where}: "{name}" has no setting {", ".join(extra)}. It has: {", ".join(k.get("set", {})) or "none"}')
                else:
                    tr["set"].append(dict(a=a, b=a + (n or 0), v=s["set"])); st["texts"] += [str(v) for key, v in s["set"].items() if key in WORDY]
            if "fx" in s:
                if s["fx"] in vocab["fx"]:
                    fx.append(dict(f=a, fx=s["fx"], on=name))
                elif s["fx"] == "shake":
                    fx.append(dict(f=a, fx="shake", amp=amp(s)))
                else:
                    err(f'{where}: no effect "{s["fx"]}". Effects: {", ".join(vocab["fx"])}, shake')

    # ---- tracks in order of time, headings tied to their walk
    for name, tr in tracks.items():
        first, poses = state[name]["placed"], kind(name).get("poses")
        if poses and first is not None and not any(r["a"] <= first for r in tr["pose"]):  # an actor is never without a pose: its kind's first one
            tr["pose"].append(dict(a=first, name=next(iter(poses)), args={}, cut=True))
        for key in tr:
            tr[key].sort(key=lambda r: r["a"])
        index = {id(seg): i for i, seg in enumerate(tr["pos"])}
        for r in tr["ry"]:
            if "heading" in r:
                r["heading"] = index[r["heading"]]
        if state[name]["placed"] is None:
            err(f'thing "{name}" is never placed. Give it an "at" step, or take it out of "things"')

    # ---- camera
    shots_out, cams = [], sorted(cams, key=lambda c: c[0])
    for i, (a, n, c) in enumerate(cams):
        where = f"beat {n}, camera at {c.get('t', 0)}"
        b = cams[i + 1][0] if i + 1 < len(cams) else frames
        if b - a < 9:
            continue  # a shot under 0.3 s is a flash: it is left out, the shot before it runs on
        see = []
        for x in c.get("see") or []:
            base, _, part = x.partition(".") if isinstance(x, str) else ("", "", "")
            if base in things and part in ("", "face") and (not part or kind(base).get("face")):
                if state[base]["placed"] is None or state[base]["placed"] >= b:
                    err(f'{where}: the camera must see "{base}", which is not in the picture during this shot')
                see.append(dict(id=base, **({"part": part} if part else {})))
            elif isinstance(x, str) and x in vocab["places"]:
                p = vocab["places"][x]["p"]; see.append(dict(p=[p[0], p[1] + 1, p[2]], w=2.5, h=2))
            elif isinstance(x, dict) and v3(x.get("at")):
                see.append(dict(p=v3(x["at"]), w=float(x.get("w", 2)), h=float(x.get("h", 2))))
            else:
                err(f'{where}: "see" holds names of things ("bob"), faces ("bob.face", actors only), places, or {{"at": [x, y, z], "w": 2, "h": 2}}. Not {x!r}')
        if not see:
            err(f'{where}: "see" must name at least one thing the viewer has to see'); continue
        dir_ = VIEWS.get(c.get("from", "front")) if isinstance(c.get("from", "front"), str) else v3(c.get("from"))
        if not dir_ or abs(dir_[0]) + abs(dir_[2]) < .05 or dir_[1] < 0:
            err(f'{where}: "from" is one of {", ".join(VIEWS)}, or a direction [x, y, z] with y not below 0 and not straight down'); dir_ = VIEWS["front"]
        room = c.get("room", 1.15); move = c.get("move", "hold"); glide = c.get("glide", 0)
        if move not in ("hold", "follow", "push", *(["pull"] if life else [])):
            err(f'{where}: "move" is hold, follow{", push or pull" if life else " or push"}'); move = "hold"
        lens = c.get("lens")
        lens = min(65, max(18, lens)) if isinstance(lens, (int, float)) and not isinstance(lens, bool) else None  # an angle from 18 (long, for a face) to 65 (wide, close to something big)
        shots_out.append(dict(**({"lens": lens} if lens else {}), **({"still": True} if life and c.get("still") else {}), a=a, b=b, see=see, dir=dir_, room=min(4, max(1, float(room))) if isinstance(room, (int, float)) else 1.15, move=move,
                              glide=min(30, max(0, round(float(glide) * FPS))) if isinstance(glide, (int, float)) and i else 0))
        look.add(a + 1)
    if not shots_out or shots_out[0]["a"] != 0:
        err('The first beat needs a camera at "t": 0')

    # ---- the rules of a film
    if checks:
        for b in script["beats"]:
            mine = did.get(b["n"], [])
            if not mine and not any(c[1] == b["n"] for c in cams):
                tip(f'Nothing happens in beat {b["n"]}: no step and no new camera. Its picture is: {b["show"][:140]}')
            word = b.get("voice_starts_frame")
            if str(b.get("feel")) == "surprise" and word and word - b["first_frame"] >= 4:
                early = [a for a in mine if a < word]
                if early:
                    tip(f'Beat {b["n"]} is the surprise: it usually lands best when the picture holds still from the start of the beat until the word, {(word - b["first_frame"]) / FPS:.2f} s in, with its steps at "t": "word" or later')
                if not any(a >= word for a in mine):
                    tip(f'Beat {b["n"]} is the surprise: let something happen on the word. Give a step with "t": "word"')
                for name, tr in tracks.items():
                    live = [seg for seg in tr["pos"] if seg["a"] <= b["first_frame"] + 2][-1:]  # the move in force when the beat begins
                    if any(seg["a"] < b["first_frame"] and seg["b"] > b["first_frame"] + 2 for seg in live):
                        tip(f'"{name}" is still moving when the surprise beat {b["n"]} begins. Stillness there makes the surprise bigger')
        views = {(tuple(sorted((x.get("id", "place"), x.get("part", "")) for x in s["see"])), tuple(s["dir"])) for s in shots_out}
        if len(script["beats"]) >= 4 and len(views) < 3:
            tip(f'The camera shows the same things from the same side for almost the whole film ({len(views)} different shots). Give it at least 3: wide where a place is new, closer on the one who acts, a face ("name.face") for a reaction')
        for on, names in photos_alive(tracks, things, kinds).items() if life else ():
            tip(f'"{on}" is a photo by its name, and {" and ".join(names)} in it breathe and blink. If it is a photo, give them "still": true in the step that puts them there')
        real = [n for n, t in things.items() if t.get("photo")]
        actors = {n for n, t in things.items() if kinds.get(t.get("kind"), {}).get("actor")}
        for n in real:
            seen = sum(s["b"] - s["a"] for s in shots_out if any(x.get("id") == n for x in s["see"]))
            if not seen:
                err(f'The real picture on "{n}" is never looked at. Put "{n}" in the "see" of a shot, or take it out')
            elif seen < 20:
                tip(f'The real picture on "{n}" is seen for {seen / FPS:.1f} s only')
        named = [n for n, t in things.items() if kinds.get(t.get("kind"), {}).get("brand")]
        plain = lambda text: re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()
        if not named:
            err(f'The brand name is on nothing. Add one thing of a kind that carries it: {", ".join(n for n, q in kinds.items() if q["brand"]) or "(this stage has none)"}')
        elif len(named) > 1:
            tip(f'{len(named)} things carry the brand name: {", ".join(named)}. One, seen well, is stronger and feels less like an ad')
        read = max([sum(max(0, s["b"] - max(s["a"], state[n]["placed"] or 0)) for s in shots_out if any(x.get("id") == n and "part" not in x for x in s["see"])) for n in named] or [0])
        if named and not read:  # never seen breaks the brand; how long it is seen is the director's choice
            err(f'The brand name is never seen: put "{named[0]}" in the "see" of a camera')
        elif named and read < FPS:
            tip(f'The brand name is seen for {read / FPS:.1f} s in all. People usually need about a second to read it')
        if named and plain(brand) and any(state[n]["texts"] and plain(brand) not in plain(" ".join(state[n]["texts"])) for n in named):  # words left out: it shows its own, the brand name
            err(f'"{named[0]}" must show the brand name {brand} together with the word for what it is. Leave its words out, or write them so')
    for b in script["beats"]:
        look.update({b["first_frame"] + 3, (b["first_frame"] + b["last_frame"]) // 2, b["last_frame"] - 1})
    if errors:
        raise Bad(errors)
    look = sorted(f for f in look if 0 <= f < frames)
    if len(look) > 36:
        look = sorted({look[round(i * (len(look) - 1) / 35)] for i in range(36)})
    import batch_film
    bed = shots.get("bed", "warm"); bed = bed if batch_film.music(bed) else "warm"  # one kind, or a list that turns with the story
    return dict(play=dict(frames=frames, window=window(platform), things=things, tracks=tracks, cams=shots_out, fx=sorted(fx, key=lambda x: x["f"]), **({"holds": holds(script["beats"])} if life and holds(script["beats"]) else {})),
                cues=dict(bed=bed, cues=sorted(cues, key=lambda c: c[1])), look=look, tips=tips)


def merged(old, new):
    """A correction laid over the shot list it corrects: named things added, changed or (null) removed, and each beat that was sent replaces the beat of that number."""
    if not isinstance(old, dict) or not isinstance(new, dict):
        return new
    things = {k: v for k, v in {**(old.get("things") or {}), **(new.get("things") if isinstance(new.get("things"), dict) else {})}.items() if v is not None}
    sent = {b.get("n"): b for b in new.get("beats") or [] if isinstance(b, dict)}
    beats = [sent.pop(b.get("n"), b) for b in old.get("beats") or []] + list(sent.values())
    beats.sort(key=lambda b: b.get("n") if isinstance(b.get("n"), int) else 10 ** 6)
    return dict(bed=new.get("bed", old.get("bed", "warm")), things=things, beats=beats)


def measured(faults, script):
    """The safe-area check's findings, said so that the writer of a shot list can act on them."""
    out = []
    for name, a, b in re.findall(r"^(\S+) frames (\d+) to (\d+)", faults, re.M):
        a, b = int(a), int(b)
        beat = next((x for x in script["beats"] if x["first_frame"] <= a <= x["last_frame"]), script["beats"][-1])
        t = lambda f: round(max(0, f - beat["first_frame"]) / FPS, 1)
        out.append(f'"{name.split(".")[0]}" in beat {beat["n"]}, from {t(a)} s to {t(b)} s of the beat' + (" and on into the next" if b > beat["last_frame"] else ""))
    return "\n".join("- " + x for x in dict.fromkeys(out)) or faults[:800]


def parade(vocab):
    """A test film that shows every kind, pose, mood and way of walking of a board: the shot list, its timed beats, what each part should show, and the frames to look at."""
    vocab = dict(vocab, kinds={n: q for n, q in vocab["kinds"].items() if not q.get("room")})  # a switch of the room itself: there is nothing to see
    things, beats, script, legend, look, live = {n: {"is": n} for n in vocab["kinds"]}, [], [], [], [], set()
    things["dot"] = dict(blocks=[dict(shape="ball", color="#E5232E", size=.09, at=[0, 0, 0])])
    foot = lambda q: q["box"][1] / 2 - (q["box"][2] if len(q["box"]) > 2 and q["box"][2] is not None else q["box"][1] / 2)
    def beat(seconds, cast, cam, do, says, frames):
        n, first, count = len(beats) + 1, script[-1]["last_frame"] + 1 if script else 0, round(seconds * FPS)
        do = [dict(t=0, who=x, hide=True) for x in sorted(live - set(cast))] + do
        live.difference_update(live - set(cast)); live.update(cast)
        beats.append(dict(n=n, cam=cam, do=do)); script.append(dict(n=n, say="", show=says, feel="plain", first_frame=first, last_frame=first + count - 1))
        legend.append(f"Frames {first} to {first + count - 1}: {says}"); look.extend(first + f for f in frames)
    for name, q in vocab["kinds"].items():
        if not q["actor"]:
            continue
        poses, moods = list(q["poses"]), list(q["moods"])
        do = [dict(t=0, who=name, at=[0, 0, 0], face=.35)]
        do += [dict(t=round(i * .6, 2), who=name, pose=pose, **({"mood": moods[i % len(moods)]} if moods else {})) for i, pose in enumerate(poses)]
        beat(max(1.2, len(poses) * .6), [name], [dict(t=0, see=[name])], do,
             f"{name} takes these poses one after another, 0.6 s each, the frame shown is the end of each: {', '.join(poses) or 'none'}. Moods in the same order, starting over when they run out: {', '.join(moods) or 'none'}",
             [round(i * 18) + 15 for i in range(max(1, len(poses)))])
        for gait in q["gaits"]:
            beat(1.4, [name], [dict(t=0, see=[name], **{"from": "right"})], [dict(t=0, who=name, at=[-2.5, 0, 0], pose=poses[0]) if poses else dict(t=0, who=name, at=[-2.5, 0, 0]),
                 dict(t=.1, who=name, go=[2.5, 0, 0], gait=gait, len=1.2)], f"{name} goes from the left to the right with the gait {gait}, turned the way it goes", [20])
        if q["face"]:
            beat(.6, [name], [dict(t=0, see=[name + ".face"])], [dict(t=0, who=name, at=[0, 0, 0], face=0)], f"the face of {name} alone, close, whole and in the middle", [9])
        if q["points"]:
            do = [dict(t=0, who=name, at=[0, 0, 0], face=.35)] + [dict(t=round(i * .6, 2), who="dot", ride=dict(on=name, at=point)) for i, point in enumerate(q["points"])]
            beat(max(1.2, len(q["points"]) * .6), [name, "dot"], [dict(t=0, see=[name])], do, f"a red ball sits on these points of {name}, one after another, 0.6 s each: {', '.join(q['points'])}", [round(i * 18) + 15 for i in range(len(q["points"]))])
    props = [n for n, q in vocab["kinds"].items() if not q["actor"]]
    for i in range(0, len(props), 3):
        row, x, do = props[i:i + 3], 0, []
        for name in row:
            w = vocab["kinds"][name]["box"][0]
            do.append(dict(t=0, who=name, at=[round(x + w / 2, 2), round(foot(vocab["kinds"][name]), 3), 0])); x += w + 1
        beat(1, row, [dict(t=0, see=row)], do, f"from left to right, each whole and on the ground: {', '.join(row)}", [15])
    if vocab["fx"]:
        do = [dict(t=round(i * .5, 2), fx=name, at=[0, .5, 0]) for i, name in enumerate(vocab["fx"])]
        beat(max(1, len(do) * .5), [], [dict(t=0, see=[dict(at=[0, 1, 0], w=3, h=3)])], do, f"these effects, one after another at the same spot, 0.5 s each: {', '.join(vocab['fx'])}", [round(i * 15) + 5 for i in range(len(do))])
    return dict(things=things, beats=beats, bed="none"), dict(frames=script[-1]["last_frame"] + 1 if script else 1, beats=script), legend, look
