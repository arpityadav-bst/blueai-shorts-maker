"""Where the pieces outside this folder live. settings.json is optional, local and never committed."""
import json
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
KEYS = ("brand_integration", "renderer", "heavy_lock", "voice_python", "voice_models", "fal_env", "registry")


def load(path):
    """Relative paths start at this skill's folder. An unknown or empty entry is an error, never a silent default."""
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) - set(KEYS):
        raise ValueError("settings.json takes only " + ", ".join(KEYS))
    for key, value in data.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"settings.json needs a path for {key}. Remove the line to use the default")
    return {key: (path.parent / value).resolve() for key, value in data.items()}


_set = load(HOME / "settings.json")
BI = _set.get("brand_integration", HOME.parent / "brand-integration")
RENDERER = _set.get("renderer", HOME / "renderer")
HEAVY_LOCK = _set.get("heavy_lock")
VOICE_PYTHON = _set.get("voice_python", Path(sys.executable))
VOICE_MODELS = _set.get("voice_models", RENDERER / "voice")
REGISTRY = _set.get("registry")       # the team's shared list of videos (JSON lines), read so no idea repeats one
FAL_ENV = _set.get("fal_env")         # the file that holds FAL_KEY, for a bought voice and sample pictures
