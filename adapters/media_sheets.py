"""Pictures and notes for the readers who judge a cut. Makes no judgment.

  python -B -X utf8 adapters/media_sheets.py RUN SLOT rough|final

rough: the sampled frames with the app's buttons shaded, the timed story with its facts, and what is heard when.
final: clip-N.jpg (two frames a second, the second on each) and words.md for the blind viewer, neutral names, nothing else.
       buttons-N.jpg, sound.md and story.md are for the marketing reader only."""
import json, math, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "scripts"))
import core, production, studio
from ledger import workspace
from policy import describe


def grid(frames, out, name, cols=5, rows=2, blocked=(), width=330):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(26)
    for page in range(math.ceil(len(frames) / (cols * rows))):
        part = frames[page * cols * rows:(page + 1) * cols * rows]
        height = round(width * 16 / 9)
        sheet = Image.new("RGB", (cols * width, height * math.ceil(len(part) / cols)), "#222")
        for i, (label, path) in enumerate(part):
            image = Image.open(path).convert("RGB").resize((width, height)); draw = ImageDraw.Draw(image, "RGBA")
            for l, t, r, b in blocked: draw.rectangle([l * width, t * height, r * width, b * height], fill=(200, 0, 0, 70))
            draw.rectangle([0, height - 34, 12 + 15 * len(label), height], fill=(0, 0, 0, 220)); draw.text((6, height - 32), label, fill="white", font=font)
            sheet.paste(image, ((i % cols) * width, (i // cols) * height))
        sheet.save(out / f"{name}-{page + 1}.jpg", quality=86)


def loudness(wav):
    import numpy as np
    with wave.open(str(wav)) as w: rate, data = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
    if len(data) == 0: return "silent"
    step = rate // 2
    return " ".join(f"{i / 2:.1f}s:{20 * math.log10(max(1e-5, float((data[i * step:(i + 1) * step] ** 2).mean() ** .5))):.0f}" for i in range(math.ceil(len(data) / step)))


def story(run, slot, plan):
    lines = ["# The timed story", ""]
    for b in plan["beats"]: lines.append(f"{b['start_s']} to {b['end_s']} s: {b['story']} On screen: {b['caption'] or 'nothing'}. Said: {b.get('spoken') or 'nothing'}.")
    refs = sorted({k for b in plan["beats"] for k in b["facts"]})
    return "\n".join(lines + ["", "# What is true about the product", ""] + [describe(run.b["facts"][k]) for k in refs]) + "\n"


def narrator(folder, plan):
    """You cannot hear it, so here is what two speech-to-text models heard in the finished voice."""
    if not any(b.get("spoken") for b in plan["beats"]): return ""
    voice = core.read(folder / "voice.json")
    return (f"\n# The voice, heard by two speech-to-text models\n\nScript words found: {voice['words_heard']:.0%}. Judge pronunciation from this: a word both heard wrong is a hold.\n\n"
            f"Script: {' '.join(x[2] for x in voice['lines'])}\n\n" + "\n\n".join(f"Model {i} heard: {x}" for i, x in enumerate(voice["heard"], 1)) + "\n")


def make(name, slot, kind):
    run = core.Run(name, snapshot=True); workspace(run); folder = run.folder(slot); out = folder / ".sheets" / kind
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    plan = core.read(folder / "plan.json"); blocked = production.ui_profile(run, run.slots[slot]["platform"])["blocked"]
    info, payload = production.package(run, slot); cues = payload[2]
    heard = "\n".join(f"{c[1]:.2f} s: {c[0]}" for c in cues["cues"])
    if kind == "rough":
        sample = core.read(folder / "sample.json"); stills = Path(sample["stills"])
        grid([(f"f{n} {n / 30:.1f}s", stills / f"f{n:04d}.jpg") for n in sample["samples"]], out, "frames", 6, 2, blocked, 300)
        (out / "sound.md").write_text(f"# Planned sounds, soft music under them: {cues.get('bed')}\n\n{heard}\n\n# Measured loudness, dB per half second\n\n{loudness(sample['audio'])}\n{narrator(folder, plan)}", encoding="utf-8")
        (out / "story.md").write_text(story(run, slot, plan), encoding="utf-8")
        return dict(sheets=len(list(out.glob("*.jpg"))), kind=kind)
    video = folder / "video.mp4"; temp = Path(tempfile.mkdtemp(prefix="sheets-"))
    try:
        with studio.heavy(f"blueai-shorts/{name}/sheets, frames"):
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "fps=2:round=down:start_time=0,scale=540:-1", str(temp / "%03d.jpg")], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "24000", str(temp / "a.wav")], check=True)
        frames = [(f"{i / 2:.1f}s", p) for i, p in enumerate(sorted(temp.glob("*.jpg")))]
        grid(frames, out, "clip", 5, 2); grid(frames[::4], out, "buttons", 5, 2, blocked)
        said = [f"{b['start_s']} to {b['end_s']} s, {how}: {b[key].strip()}" for b in plan["beats"] for key, how in (("spoken", "heard"), ("caption", "on screen")) if b.get(key)]
        (out / "words.md").write_text("Words in this clip, in order. " + ("" if any(b.get("spoken") for b in plan["beats"]) else "Nobody speaks. There are small sound effects and soft music.") + "\n\n" + "\n".join(said) + "\n", encoding="utf-8")
        (out / "sound.md").write_text(f"# Sounds\n\n{heard}\n\n# Measured loudness of the film, dB per half second\n\n{loudness(temp / 'a.wav')}\n{narrator(folder, plan)}", encoding="utf-8")
        (out / "story.md").write_text(story(run, slot, plan) + f"\n# Posting text\n\nTitle: {plan['title']}\nDescription: {plan['description'] or 'none'}\n", encoding="utf-8")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return dict(sheets=len(list(out.glob("*.jpg"))), kind=kind)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[3] not in ("rough", "final"): sys.exit(__doc__)
    try: print(json.dumps(make(*sys.argv[1:])))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error: sys.exit(f"HOLD {type(error).__name__} {error}")
