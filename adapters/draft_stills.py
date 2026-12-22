"""Rough stills of a template or a slot's own scene while it is being built. Never a film, never evidence for the rough review.

  python -B -X utf8 adapters/draft_stills.py RUN SLOT --template NAME --config config.json --frames 5,40,90 --out folder [--sheet 4]

Needs the run's local media permission. Uses this computer's render lock."""
import argparse, json, shutil, sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "scripts"))
import core, production, studio


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("slot"); p.add_argument("--template", required=True); p.add_argument("--config", type=Path, required=True)
    p.add_argument("--frames", required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--sheet", type=int, default=0); p.add_argument("--scale", default="0.35")
    a = p.parse_args()
    run = core.Run(a.run, snapshot=True)
    core.check(run.allow_media, "This run has no local media permission")
    files, _, templates = production.catalog(run.b["brand"])
    path, spec = templates[a.template]
    config = {**core.read(path / "defaults.json"), **core.read(a.config)}
    src = (path / "scene.tsx").read_text(encoding="utf-8").replace("__CONFIG__", json.dumps(config, ensure_ascii=False)) + f"\nexport default {spec['symbol']}\n"
    build = "draft-" + core.digest([a.run, a.slot, src])[:20]
    voice = run.folder(a.slot) / "voice.wav"
    info = dict(build=build, frames=spec["frames"], id=a.slot)
    a.out.mkdir(parents=True, exist_ok=True)
    for old in [*a.out.glob("f[0-9]*.jpg"), a.out / "sheet.jpg"]: old.unlink(missing_ok=True)  # never mix two films in one folder
    with studio.heavy(f"blueai-shorts/{a.run}/draft, stills"):
        folder, tsc = studio.stage(NS(brief=run.brief), a.slot, info, (files, src, core.read(path / "cues.json"), {}, voice if voice.is_file() else None))
        said = folder / "src/voice.json"  # before the voice exists the scene is drawn without its words
        if not said.is_file(): said.write_text('{"caps": []}', encoding="utf-8")
        try:
            check = studio.subprocess.run(["node", str(tsc), "--noEmit", "--jsx", "react-jsx", "--skipLibCheck", "--esModuleInterop", "--resolveJsonModule", "--module", "esnext",
                                           "--moduleResolution", "bundler", "--target", "es2022", "src/index.tsx"], cwd=folder, capture_output=True, text=True)
            if check.returncode: sys.exit(check.stdout[:3000])
            studio.call(folder, "node", "stills.mjs", a.slot, a.frames, "out/draft", a.scale)
            shots = sorted((folder / "out/draft").glob("*.jpg"))
            for s in shots: shutil.copy(s, a.out / s.name)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    if a.sheet:
        from PIL import Image
        pics = [Image.open(a.out / s.name) for s in shots]; w, h = pics[0].size
        sheet = Image.new("RGB", (w * a.sheet, h * -(-len(pics) // a.sheet)))
        for i, im in enumerate(pics): sheet.paste(im, ((i % a.sheet) * w, (i // a.sheet) * h))
        sheet.save(a.out / "sheet.jpg", quality=88)
    print(json.dumps(dict(stills=len(shots), out=str(a.out))))


if __name__ == "__main__":
    main()
