"""Finished sound for one video: optional voice, a soft bed, and small effects, all made here (no downloads, no rights to check).

  python sound.py <name> <seconds> [cues.json]     writes out/<name>.wav, the file make.sh wants

Voice: out/<name>_vo.wav is used when it exists (voice.py makes it); without one it is a silent-story video, carried by the effects.
cues.json: {"bed": "warm" | "tense" | "none", "cues": [["pop", 1.2], ["whoosh", 3.0, 0.6], ["thud", 4.1]]}     effect, second, loudness 0 to 1
Effects: pop whoosh thud ding boing tick squeak chop knock chirp. A starting point: a story that needs its own sound (a machine, an animal) gets it written here, in EFFECTS."""
import json, os, sys, wave
import numpy as np
SR = 48000
rng = np.random.default_rng(7)
T = lambda s: np.arange(int(s * SR)) / SR
tone = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR)            # f: pitch over time


def noise(s, smooth):
    x = rng.standard_normal(int(s * SR) + smooth)
    return np.convolve(x, np.ones(smooth) / smooth, "valid")[:int(s * SR)] * smooth ** .5


def pop(): t = T(.12); return tone(380 + 900 * np.exp(-t * 40)) * np.exp(-t * 32)
def whoosh(): t = T(.45); return noise(.45, 24) * np.sin(np.pi * t / .45) ** 2 * .5
def thud(): t = T(.35); return tone(55 + 90 * np.exp(-t * 25)) * np.exp(-t * 12)
def ding(): t = T(1.1); return (tone(0 * t + 1320) + .5 * tone(0 * t + 2640)) * np.exp(-t * 5) * .5
def boing(): t = T(.5); return tone(190 + 70 * np.sin(t * 60) * np.exp(-t * 6)) * np.exp(-t * 6)
def tick(): t = T(.03); return noise(.03, 3) * np.exp(-t * 150) * .5
def chop(): t = T(.09); return (noise(.09, 6) * .7 + tone(210 + 260 * np.exp(-t * 60))) * np.exp(-t * 45)
def knock(): t = T(.1); return tone(330 + 160 * np.exp(-t * 70)) * np.exp(-t * 42)
def chirp(): t = T(.42); return tone(0 * t + 4300) * (np.sin(2 * np.pi * 26 * t) > 0) * np.exp(-((t - .2) / .16) ** 4) * .22
def squeak(): t = T(.18); return tone(900 + 700 * np.sin(np.pi * t / .18)) * np.sin(np.pi * t / .18) * .5


EFFECTS = dict(pop=pop, whoosh=whoosh, thud=thud, ding=ding, boing=boing, tick=tick, squeak=squeak, chop=chop, knock=knock, chirp=chirp)


def bed(kind, secs):
    """quiet plucked chords, one every half second"""
    out = np.zeros(int(secs * SR) + SR * 2)
    if kind == "none":
        return out
    chords = dict(warm=[(262, 330, 392), (220, 262, 330), (175, 220, 262), (196, 247, 294)], tense=[(147, 175, 220), (139, 165, 208)] * 2)[kind]
    t = T(.9)
    for i in range(int(secs * 2)):
        f = chords[i // 8 % 4][i % 3]; p = i * SR // 2
        out[p:p + len(t)] += (tone(0 * t + f) + .3 * tone(0 * t + 2 * f)) * np.exp(-t * 6) * np.minimum(t * 200, 1)
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    name, secs = sys.argv[1], float(sys.argv[2]); n = int(secs * SR)
    cues = json.load(open(sys.argv[3], encoding="utf8")) if len(sys.argv) > 3 else {}
    music, fx, vo = bed(cues.get("bed", "warm"), secs)[:n] * .1, np.zeros(n), np.zeros(n)
    for c in cues.get("cues", []):
        e, p = EFFECTS[c[0]]() * (c[2] if len(c) > 2 else .7), int(c[1] * SR)
        if p < n:
            fx[p:p + len(e)] += e[:n - p]
    src = f"out/{name}_vo.wav"
    if os.path.exists(src):
        w = wave.open(src); a = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768; vo[:len(a)] = a[:n]
        nwin=SR//5
        def smooth(x):
            a=np.cumsum(np.pad(x.astype(float),(nwin//2+1,nwin//2-1)))
            return (a[nwin:]-a[:-nwin])/nwin
        loud = smooth(np.abs(vo)) > .02
        music *= 1 - .6 * smooth(loud)      # music steps back while someone speaks
        fx *= .5
    mix = vo + music + fx; mix[-SR // 5:] *= np.linspace(1, 0, SR // 5); mix *= .89 / max(np.abs(mix).max(), 1e-6)
    with wave.open(f"out/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
    print(f"out/{name}.wav {secs} s, voice {'yes' if vo.any() else 'no'}, {len(cues.get('cues', []))} effects")


if __name__ == "__main__":
    main()
