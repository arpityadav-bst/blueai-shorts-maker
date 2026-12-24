"""Where the pieces outside this folder live. settings.json is optional, local and never committed."""
import json
import os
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


def fresh_path():
    """A program installed a moment ago is not on this window's PATH yet: Windows keeps the new one in the registry, and Python's own tools (yt-dlp) lie beside Python."""
    if sys.platform != "win32":
        return
    import winreg, sysconfig
    tools = sysconfig.get_path("scripts")
    if tools and tools.lower() not in os.environ["PATH"].lower().split(";"):
        os.environ["PATH"] += ";" + tools
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"), (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, key) as k:
                new = os.path.expandvars(winreg.QueryValueEx(k, "Path")[0])
        except OSError:
            continue
        have = os.environ["PATH"].lower().split(";")
        os.environ["PATH"] += "".join(";" + p for p in new.split(";") if p and p.lower() not in have)


fresh_path()
_set = load(HOME / "settings.json")
BI = _set.get("brand_integration", HOME.parent / "brand-integration")
RENDERER = _set.get("renderer", HOME / "renderer")
HEAVY_LOCK = _set.get("heavy_lock")
VOICE_PYTHON = _set.get("voice_python", Path(sys.executable))
VOICE_MODELS = _set.get("voice_models", RENDERER / "voice")
REGISTRY = _set.get("registry")       # the team's shared list of videos (JSON lines), read so no idea repeats one
FAL_ENV = _set.get("fal_env")         # the file that holds FAL_KEY, for a bought voice and sample pictures
