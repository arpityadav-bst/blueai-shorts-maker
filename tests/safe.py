"""The net under every test, also under those that never load support.py. On 27 Dec 2026 a stand-in returned Path("."), a clean up took that folder away, and it was the skill."""
import atexit, os, shutil, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # started without -B, Python itself would write into the skill
SKILL = Path(__file__).resolve().parents[1]
TEMP = Path(tempfile.gettempdir()).resolve()
ROOM = Path(tempfile.mkdtemp(prefix="bench-")); atexit.register(shutil.rmtree, ROOM, True)  # what a stand-in returns for a folder nobody looks into. Never Path(".")


def builds():
    """The renderer may lie elsewhere (settings.json)."""
    return Path(getattr(sys.modules.get("paths"), "RENDERER", SKILL / "renderer")).resolve() / "v3-local"


def kept_safe(event, args):
    """No test ever takes away a folder that is not its own, whatever a stand-in returned: only temporary folders and builds, and never one that holds the skill or the folder the tests run in."""
    if event != "shutil.rmtree": return
    spot, here = Path(args[0]).resolve(), Path.cwd().resolve()
    if any(spot == x or spot in x.parents for x in (SKILL, here, TEMP)) or not (builds() in spot.parents or TEMP in spot.parents and SKILL not in spot.parents):
        raise AssertionError(f"A test would have removed {spot}")


def nothing_written(event, args):
    """No test ever writes, makes, moves or removes anything inside the skill itself (its renderer's builds apart): what it makes belongs into its own temporary folder.
    On 27 Dec 2026 a test left a line in the real notes of a brand, because one module still looked at the real home."""
    if event == "open":
        path, mode, flags = args
        if not (any(c in mode for c in "wax+") if isinstance(mode, str) else isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)): return
        paths = [path]
    elif event in ("os.mkdir", "os.remove", "os.rmdir", "os.truncate"): paths = args[:1]
    elif event in ("os.rename", "os.link", "os.symlink"): paths = args[:2]
    else: return
    for path in paths:
        if not isinstance(path, (str, os.PathLike)): continue
        spot = Path(os.path.abspath(path))
        if (spot == SKILL or SKILL in spot.parents) and builds() not in spot.parents: raise AssertionError(f"A test would have changed the skill itself: {event} {spot}")


sys.addaudithook(kept_safe); sys.addaudithook(nothing_written)
