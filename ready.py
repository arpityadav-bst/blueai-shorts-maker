"""First-use inventory. Read local files only, without a run, reservation or provider."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent


class Preview:
    req = {"platforms": ["youtube", "instagram"]}


def inventory(production=False, codex=False):
    gaps = []
    result = {"missing": gaps, "dispatch": False, "reviewer": "fresh isolated session in the active host",
              "reviewer_verified": False, "production_checked": production}
    if codex:
        result["reviewer"] = "Codex CLI, only with permission for this run"
        if not shutil.which("codex"):
            gaps.append("Codex CLI for the requested review option")
    gaps.extend(f"{tool}, needed to watch reference videos ({how})" for tool, how in
                (("ffmpeg", "ffmpeg.org"), ("yt-dlp", "pip install -U yt-dlp"), ("claude", "Claude Code")) if not shutil.which(tool))
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import paths
        if not (paths.BI / "scripts/brand.py").is_file():
            gaps.append(f"The brand-integration skill at {paths.BI}. Clone github.com/arpityadav-bst/brand-integration there "
                        "or set brand_integration in settings.json")
            return result
        import core
        core.brand.source_id()
        if not hasattr(core.brand, "CAUSE"):
            gaps.append(f"A newer brand-integration skill than the one at {paths.BI}")
        if production:
            import studio
            if paths.HEAVY_LOCK and not paths.HEAVY_LOCK.is_file():
                gaps.append("heavy_lock tool named in settings.json")
            gaps.extend(studio.missing_inputs(Preview()))
            for path in ("src/core.tsx", "src/index.tsx", "src/text.tsx", "public/baloo-latin-800.woff2",
                         "render.mjs", "stills.mjs", "sound.py", "sounds.zip"):
                if not (core.KIT / "studio-kit" / path).is_file():
                    gaps.append("studio-kit/" + path)
            for package in ("react", "react-dom", "@react-three/fiber", "@remotion/three"):
                if not (studio.RUNTIME / "node_modules" / package / "package.json").is_file():
                    gaps.append(package)
            if not (studio.RUNTIME / "node_modules").is_dir():
                gaps.append("Renderer not set up. See renderer/README.md")
            for module, name in (("numpy", "numpy"), ("PIL", "pillow"), ("faster_whisper", "faster-whisper")):
                if importlib.util.find_spec(module) is None:
                    gaps.append(f"{name}: python -m pip install {name}")
            if importlib.util.find_spec("faster_whisper") is not None:
                from faster_whisper.utils import download_model
                for model, why in (("small.en", "checks that an English voice says its script"), ("small", "hears a clip that has no captions when it is watched")):
                    try:
                        download_model(model, local_files_only=True)
                    except Exception:
                        gaps.append(f'The speech model "{model}" ({why}): with the user\'s yes, python -c "from faster_whisper import WhisperModel; WhisperModel(\'{model}\', device=\'cpu\', compute_type=\'int8\')"')
            if not all((paths.VOICE_MODELS / name).is_file() for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin")):
                gaps.append(f"The free narrator voice in {paths.VOICE_MODELS}. See renderer/README.md")
            if subprocess.run([str(paths.VOICE_PYTHON), "-c", "import kokoro_onnx"], capture_output=True).returncode:
                gaps.append("kokoro-onnx: python -m pip install kokoro-onnx")
            if sys.platform != "win32":
                gaps.append("This preview's local renderer is configured for Windows")
    except (ImportError, OSError, ValueError, KeyError, TypeError) as error:
        gaps.append(str(error))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--production", action="store_true", help="Also inspect the local Shorts and Reels renderer")
    parser.add_argument("--codex", action="store_true", help="Check for the optional Codex CLI without starting it")
    args = parser.parse_args()
    info = inventory(args.production, args.codex)
    print(json.dumps(info))
    sys.exit(int(bool(info["missing"])))
