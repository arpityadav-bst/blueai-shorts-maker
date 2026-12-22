"""One blind look at draft stills before the counted rough review. It decides nothing, it returns a fix list.

  python -B -X utf8 adapters/draft_check.py RUN SLOT --stills folder [--model opus]

Use it after draft_stills.py with 25 to 35 frames that show every contact (hand on object, tool on target, thing landing).
Fix the MUST rows, draw again, look yourself, then take the counted sample. One look costs about 0.3 dollars, a held round costs a repair."""
import argparse, json, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "adapters"))
import claude_reviews as reader
from PIL import Image, ImageDraw

ASK = """Files in this folder, read them all: %s.
These are draft frames of a short vertical video at 30 fps, in order, with the frame number on each. They are samples: other frames exist between them. The script:
%s

Check the staging as a strict animation supervisor. For every beat: is each action in the script really visible, with its cause and its result? Do hands touch what they hold, do feet stand on the ground, does anything pass through, float, vanish or change without a visible reason, is anything important covered or cut off, is each character the same in every shot?
Call a thing missing only if the frames before and after cannot both be true. List only real faults, worst first, each with frame numbers and the smallest fix. Mark each MUST or MINOR. No praise."""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("slot"); p.add_argument("--stills", type=Path, required=True); p.add_argument("--model", default="opus")
    a = p.parse_args()
    shots = sorted(a.stills.glob("f[0-9]*.jpg"))
    if not 1 <= len(shots) <= 48: sys.exit(f"Need 1 to 48 stills of one film, found {len(shots)}")
    beats = json.loads((HOME / "runs" / a.run / a.slot / "plan.json").read_text(encoding="utf-8"))["beats"]
    folder, names = Path(tempfile.mkdtemp(prefix="draft-")), []
    try:
        for i in range(0, len(shots), 12):
            part = shots[i:i + 12]; sheet = Image.new("RGB", (432 * 6, 768 * ((len(part) + 5) // 6)))
            for j, shot in enumerate(part):
                n = int(shot.stem[1:]); picture = Image.open(shot).convert("RGB").resize((432, 768))
                ImageDraw.Draw(picture).text((8, 738), f"frame {n}  {n / 30:.2f}s", fill="black", font_size=22)
                sheet.paste(picture, ((j % 6) * 432, (j // 6) * 768))
            names.append(f"sheet{i // 12}.jpg"); sheet.save(folder / names[-1], quality=88)
        got = reader.ask(folder, a.model, ASK % (", ".join(names), json.dumps(beats, ensure_ascii=False)), look=True)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print(got["result"]); print(json.dumps(dict(stills=len(shots), cost_usd=round(got.get("total_cost_usd", 0), 3))))


if __name__ == "__main__": main()
