"""Finished sound for one video: optional voice, music, and effects. Real recordings (sounds.zip beside this file, all public domain) played by this code: the user
heard three soundtracks on one film and chose real sounds with real instruments playing our own tune.

  python sound.py <name> <seconds> [cues.json]     writes out/<name>.wav, the file make.sh wants

Voice: out/<name>_vo.wav is used when it exists (voice.py makes it); without one it is a silent-story video, carried by the effects.
cues.json: {"bed": "warm" | "tense" | "war" | "night" | "none", or [["war", 0], ["none", 14], ["warm", 18]] to change it at a second, "cues": [["pop", 1.2], ["whoosh", 3.0, 0.6], ["thud", 4.1]]}     effect, second, loudness 0 to 1
Effects: pop whoosh thud ding boing tick squeak chop knock chirp drum fire wind ice heart snap glass cloth (fire, wind and ice last about two seconds). A starting point: a story that needs its own sound (a machine, an animal) gets it written here, in EFFECTS.
A phone plays nothing below about 200 Hz, so every low hit here carries a knock, a slap or a crack on top."""
import functools, json, os, subprocess, sys, wave, zipfile
import numpy as np
SR = 48000
PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds.zip")
rng = np.random.default_rng(7)


@functools.lru_cache(None)
def rec(name):
    """One recording, its loudest point 1."""
    with zipfile.ZipFile(PACK) as z:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], input=z.read(name + ".ogg"), capture_output=True, check=True).stdout
    a = np.frombuffer(raw, "<f4").astype(float); a = a / np.abs(a).max(); a.setflags(write=False); return a


def speed(a, r):  # faster is higher and shorter
    return np.interp(np.arange(0, len(a) - 1, r), np.arange(len(a)), a)


def mix(*parts):
    """Sounds laid over each other: (sound, loudness, second it starts)."""
    parts = [(a, g, int(at * SR)) for a, g, at in parts]; out = np.zeros(max(p + len(a) for a, _, p in parts))
    for a, g, p in parts:
        out[p:p + len(a)] += a * g
    return out


def piece(name, secs, loud, at=None):
    """A stretch of a place's own sound (fire, wind, crickets), looped with soft joins when it is longer than the recording, soft at both ends."""
    a, n = rec(name), int(secs * SR); a = a / np.sqrt((a ** 2).mean()) * .1; fade = SR // 2
    out, p, start = np.zeros(n + len(a)), 0, int(rng.uniform(0, .5) * len(a)) if at is None else int(at * SR)
    while p < n:
        part = a[start:].copy(); start = 0
        if p:
            part[:fade] *= np.linspace(0, 1, fade)
        part[-fade:] *= np.linspace(1, 0, fade); out[p:p + len(part)] += part; p += len(part) - fade
    out, k = np.clip(out[:n], -.6, .6) * loud, min(SR // 4, n // 3)
    if k:
        out[:k] *= np.linspace(0, 1, k); out[-k:] *= np.linspace(1, 0, k)
    return out


def pop(): return rec("pop") * .8
def boing(): return rec("boing") * .8
def squeak(): return speed(rec("squeak"), 1.9)[:SR // 3] * .5
def whoosh(): return speed(rec("whoosh"), 1.5) * .9
def thud(): return mix((rec("thump"), .8, 0), (rec("knock"), .45, 0))
def ding(): return speed(rec("harp"), 2)[:int(1.6 * SR)] * .8
def tick(): return rec("switch") * .7
def chop(): return mix((rec("knock"), .8, 0), (rec("twig")[:SR // 5], .5, 0))
def knock(): return rec("knock") * .9
def chirp(): return piece("crickets", .9, 2.5)
def drum(): return mix((rec("drum-big"), .9, 0), (rec("knock"), .5, 0), (rec("darbuka-high"), .4, 0))
def heart(): b = mix((rec("bassdrum")[:SR // 2], 1, 0), (speed(rec("thump"), .8), .5, 0), (rec("knock"), .8, 0)); return mix((b, 1, 0), (b, .7, .26))
def wind(): return piece("wind-winter", 2.4, 2.6)
def fire(): return piece("campfire", 2.6, 2.4)
def ice(): return mix(*[(speed(rec("glass-1" if i % 2 else "glass-2"), rng.uniform(.55, 1.1)), rng.uniform(.15, .4), at) for i, at in enumerate(np.sort(rng.uniform(0, 1.2, 13)))])
def snap(): return mix((rec("wood-break"), .9, 0), (rec("twig")[:SR // 5], .6, 0))
def glass(): return rec("glass-1") * .8
def cloth(): return rec("cloth") * .7


EFFECTS = dict(pop=pop, whoosh=whoosh, thud=thud, ding=ding, boing=boing, tick=tick, squeak=squeak, chop=chop, knock=knock, chirp=chirp, drum=drum, fire=fire, wind=wind, ice=ice, heart=heart, snap=snap, glass=glass, cloth=cloth)

# The same four notes are a dark tune on drums and cello in a war and a bright one on a harp afterwards. A film gets one of these by its name, so a set does not hum one tune.
TUNES = [((0, 3, 7, 5), (0, 4, 7, 5)), ((0, 5, 3, 7), (0, 5, 4, 7)), ((0, -2, 3, 5), (0, -3, 5, 7)), ((0, 7, 5, 3), (0, 7, 5, 4))]
HOME_NOTES = (0, 7, 12, 16)


def note(name, half, secs, base=7):
    a = speed(rec(name), 2 ** ((half - base) / 12))[:int(secs * SR)].copy(); k = min(2000, len(a)); a[-k:] *= np.linspace(1, 0, k); return a


def settled(kind, vo):
    """The music never stops or changes under a word: a change that falls into speech waits until the voice has finished that line (four seconds at most)."""
    if isinstance(kind, str) or not np.any(vo):
        return kind
    step = SR // 20; talks = [bool(np.abs(vo[i:i + step]).max() > .01) for i in range(0, len(vo) - step, step)]
    out = []
    for k, at in kind:
        i = first = int(float(at) * 20)
        while 0 < i < len(talks) and i - first < 80 and any(talks[max(0, i - 3):i + 1]):
            i += 1
        out.append([k, i / 20 if i != first else float(at)])
    return [r for n, r in enumerate(out) if n + 1 == len(out) or out[n + 1][1] > r[1]]


def bed(kind, secs, tune=0, home=True):
    """The music: a harp, a pulsing cello, drums and cello for a war, or a list of [kind, second] that changes with the story. It always comes home at the end: here, or
    (home=False) in what is joined on after the last picture: then it runs on and steps back under it."""
    out = np.zeros(int(secs * SR) + SR * 6)
    parts = [[kind, 0.0]] if isinstance(kind, str) else [[k, float(at)] for k, at in kind]
    close = max(0, secs - 1.6) if home else secs  # the last picture is held: there the music comes home on one full chord and rings out, it is never cut off
    for n, (name, at) in enumerate(parts):
        end = min(close, parts[n + 1][1]) if n + 1 < len(parts) else close
        if end > at:
            part = dict(war=war, night=night, warm=harp, tense=tense, none=air)[name](end - at, tune); p = int(at * SR); out[p:p + len(part)] += part[:len(out) - p]
    if not home:
        k = min(SR, len(out)); at = max(0, int(secs * SR) - k); out[at:at + k] *= np.linspace(1, .3, k)
    elif parts[-1][0] not in ("none", "night"):
        for i, half in enumerate(HOME_NOTES if parts[-1][0] != "tense" else (0, 7, 12, 15)):
            a, p = note("harp", half, 4) * .7, int((close + i * .09) * SR); out[p:p + len(a)] += a[:len(out) - p]
    return out


def air(secs, tune=0):
    """The air of a quiet place, for the breath before or after something big. Nothing to listen to, but never nothing: total silence sounds like a broken phone."""
    return piece("wind-howl", secs, .35, 0)


def night(secs, tune=0):
    """A quiet garden after dark: crickets and soft air."""
    return piece("crickets", secs, .7, 0) + air(secs)


def harp(secs, tune=0):
    out, step, notes = np.zeros(int(secs * SR) + 5 * SR), .62, TUNES[tune % len(TUNES)][1]
    for i in range(int(secs / step)):
        half = notes[i // 4 % 4] + (0, 7, 12, 7)[i % 4]; a, p = note("harp", half, 4) * (.65 if i % 4 == 0 else .45), int(i * step * SR); out[p:p + len(a)] += a
    return out


def tense(secs, tune=0):
    """One low string that keeps pulsing, with a far drum."""
    out, step, notes = np.zeros(int(secs * SR) + 3 * SR), .42, TUNES[tune % len(TUNES)][0]
    for i in range(int(secs / step)):
        a, p = note("cello", notes[i // 8 % 4], .5) * (.6 if i % 4 == 0 else .35), int(i * step * SR); out[p:p + len(a)] += a
        if i % 8 == 0:
            d = mix((rec("framedrum"), .6, 0), (rec("darbuka-high"), .2, 0)); out[p:p + len(d)] += d[:len(out) - p]
    return out


def war(secs, tune=0):
    """Drums and a driving cello, 116 beats a minute, growing all the way: the everyday quarrel told as an epic. It stops where the next part begins."""
    out, step, notes = np.zeros(int(secs * SR) + 3 * SR), 60 / 116 / 2, TUNES[tune % len(TUNES)][0]; count = max(1, int(secs / step))
    for i in range(count):
        grow, p, k = .5 + .5 * i / count, int(i * step * SR), i % 8
        hits = [(note("cello", notes[i // 4 % 4] + (12 if i % 4 == 2 else 0), .5), .5 if i % 4 == 0 else .34, 0)]
        if k in (0, 3, 6): hits += [(rec("bassdrum")[:SR], .55, 0), (rec("framedrum")[:SR], .5, 0), (rec("darbuka-low"), .4, 0), (rec("darbuka-high"), .35, 0)]
        if k in (2, 4, 5, 7): hits.append((rec("darbuka-high"), .75 if k == 4 else .45, 0))
        if i > count * .6 and i % 2: hits.append((speed(rec("darbuka-high"), 1.15), .35, step / 2))
        a = mix(*hits) * grow; out[p:p + len(a)] += a[:len(out) - p]
    cut = int(secs * SR); out[cut:] = 0; out[max(0, cut - SR // 25):cut] *= np.linspace(1, 0, min(cut, SR // 25))
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    name, secs = sys.argv[1], float(sys.argv[2]); n = int(secs * SR)
    cues = json.load(open(sys.argv[3], encoding="utf8")) if len(sys.argv) > 3 else {}
    fx, vo = np.zeros(n), np.zeros(n)
    for c in cues.get("cues", []):
        e, p = EFFECTS[c[0]]() * (c[2] if len(c) > 2 else .7), int(c[1] * SR)
        if p < n:
            fx[p:p + len(e)] += e[:n - p]
    src = f"out/{name}_vo.wav"
    if os.path.exists(src):
        w = wave.open(src); a = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768; vo[:len(a)] = a[:n]
    music = bed(settled(cues.get("bed", "warm"), vo), secs, sum(map(ord, name)), not cues.get("lands"))[:n]
    nwin=SR//5
    def smooth(x):
        a=np.cumsum(np.pad(x.astype(float),(nwin//2+1,nwin//2-1)))
        return (a[nwin:]-a[:-nwin])/nwin
    loud = smooth(np.abs(vo)) > .02
    music *= 1 - .6 * smooth(loud)      # music steps back while someone speaks
    if vo.any(): music *= .22; fx *= .5  # a film nobody speaks in lives from its music and its sounds: they stay in front
    out = vo + music + fx; out[-SR // 5:] *= np.linspace(1, 0, SR // 5); out *= .89 / max(np.abs(out).max(), 1e-6)
    with wave.open(f"out/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    print(f"out/{name}.wav {secs} s, voice {'yes' if vo.any() else 'no'}, {len(cues.get('cues', []))} effects")


if __name__ == "__main__":
    main()
