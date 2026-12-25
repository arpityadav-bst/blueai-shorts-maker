"""The same few lines in several voices, so the user picks the narrator by ear, once per brand.

  python -B -X utf8 adapters/voice_sample.py RUN           says what it would make and what that costs. Makes nothing.
  python -B -X utf8 adapters/voice_sample.py RUN --make    makes them. Only after the user said yes to the cost.

You write runs/RUN/voices.json first:

  {"lines": ["four to six lines a story for this brand could have, as the narrator would read them (no script is needed yet)",
             "for Hindi or Hinglish: in Devanagari, English words too"],
   "language": "hi",
   "voices": ["fal:eleven-v3:NAME", "fal:eleven-v3:ANOTHER", "fal:multilingual-v2:NAME"],
   "speed": 1.1,
   "cost_yes": "the user's own words agreeing to the cost (needed for --make)"}

A voice is "fal:MODEL:NAME". eleven-v3 obeys feeling marks such as [surprised] and a "…" for a breath, and is played faster by "speed".
multilingual-v2 reads flat but smoothly and has its own speed (up to 1.2). NAME is one of ElevenLabs' named voices or a voice id.
Writes runs/RUN/voices/N-MODEL-NAME.mp3 and index.json. The free voice needs no sample from here: it costs nothing to try in a batch.
It needs a fal.ai key (FAL_KEY in the environment, or "fal_env" in settings.json). The user's pick goes into the brand's standing notes
and into runs/RUN/batch.json as "voice", with their words as "voice_yes" (SKILL.md, step 2c).
"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import core
MOST = 1.0  # US dollars for one set of samples
USD_PER_1000 = .1  # fal.ai's price for both ElevenLabs models, read on 23 Dec 2026


def plan(folder):
    card = folder / "voices.json"
    if not card.is_file():
        raise ValueError("Write runs/RUN/voices.json first: lines, voices (see the top of adapters/voice_sample.py)")
    doc = json.loads(card.read_text(encoding="utf-8-sig"))
    lines = [str(x).strip() for x in doc.get("lines") or [] if str(x).strip()]
    voices = doc.get("voices") or []
    if not 2 <= len(lines) <= 8:
        raise ValueError("voices.json: lines holds two to eight lines of a real script")
    if not voices or any(not isinstance(v, str) or not v.startswith("fal:") or len(v.split(":")) != 3 for v in voices) or len(voices) > 6:
        raise ValueError('voices.json: voices is a list of one to six names like "fal:eleven-v3:Chris"')
    return doc, lines, voices


def main(args):
    names = [a for a in args if not a.startswith("--")]
    if len(names) != 1:
        print(__doc__)
        return 2
    folder = ROOT / "runs" / names[0]
    try:
        doc, lines, voices = plan(folder)
    except ValueError as why:
        print(json.dumps(dict(status="HOLD", reason=str(why)), ensure_ascii=False))
        return 1
    letters = sum(map(len, lines)) + len(lines)
    cost = round(letters * len(voices) / 1000 * USD_PER_1000, 3)
    if cost > MOST:
        print(json.dumps(dict(status="HOLD", reason=f"These samples would cost {cost:.2f} US dollars. A sample is a few short lines: keep them under {MOST:.0f} dollar in all. Nothing was made"), ensure_ascii=False))
        return 1
    said = dict(voices=voices, characters_each=letters, cost_usd=cost, cost_words=f"{len(voices)} voice sample{'s' if len(voices) != 1 else ''} of {letters} characters, about {cost * 100:.0f} US cents in all on fal.ai")
    if "--make" not in args:
        print(json.dumps(dict(status="PRICE", **said, next="Tell the user this cost. On their yes put their words in voices.json as cost_yes and run it again with --make"), ensure_ascii=False, indent=1))
        return 0
    if not core.agrees(doc.get("cost_yes") or ""):
        print(json.dumps(dict(status="HOLD", reason='voices.json needs "cost_yes": the user\'s own words agreeing to the cost. Nothing was made and nothing was spent', **said), ensure_ascii=False))
        return 1
    import voice as V
    out = folder / "voices"
    out.mkdir(exist_ok=True)
    made, failed, speed = {}, {}, float(doc.get("speed") or 1.1)
    before = json.loads((out / "index.json").read_text(encoding="utf-8")) if (out / "index.json").is_file() else {}
    same = before.get("lines") == lines and before.get("speed") == speed and before.get("language") == doc.get("language"); bought = 0
    for n, spec in enumerate(voices, 1):
        target = out / f"{n}-{spec.split(':', 1)[1].replace(':', '-')}.mp3"
        if same and spec in before.get("made", {}) and target.is_file():  # these very lines in this voice are there already: not bought twice
            made[spec] = str(target); continue
        bought += 1
        try:
            with tempfile.TemporaryDirectory() as temp:
                raw = Path(temp) / "raw.mp3"
                V.fal_voice(" ".join(lines), spec, str(doc.get("language") or ""), raw, speed=speed)
                tempo = [] if "multilingual-v2" in spec or abs(speed - 1) < .005 else ["-filter:a", f"atempo={speed:.3f}"]
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), *tempo, "-b:a", "128k", str(target)], check=True)
            made[spec] = str(target)
        except (Exception, SystemExit) as why:  # one voice that fails does not stop the others
            failed[spec] = str(why)[:200]
    spent = round(letters * bought / 1000 * USD_PER_1000, 3)
    (out / "index.json").write_text(json.dumps(dict(lines=lines, speed=speed, language=doc.get("language"), cost_yes=doc["cost_yes"], made=made, failed=failed, spent_usd=spent), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(status="MADE" if made else "HOLD", made=made, failed=failed, spent_usd=spent,
                          next="Send the user the files to hear. Their pick goes into the brand's standing notes and into batch.json as voice, with their words as voice_yes"), ensure_ascii=False, indent=1))
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
