"""Every version of a film that somebody watched is kept whole: not only its video, also its beats, its voice and what it was drawn from. So an older version
that goes out in the end is what the next change starts from, and any version can be drawn again.
They lie in runs/RUN/batch/SLOT/tN/versions/N/, and N is the N of video-N.mp4: it counts on, over a change and over a second look at a finished film."""
import json, re, shutil
from pathlib import Path

import core

VOICE = ("voice.wav", "voice.json")
DESK = ("shots.json", "play.json", "cues.json", "scene.tsx", "stage.tsx", "frames.json", "script.json", "voice.json")
TELLING = ("beats", "title", "name_on", "lands_on", "lands_why", "retell", "facts", "idea", "speed", "told_at", "own_waits", "way", "first", "landed", "dress")


def _copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(src.read_bytes())


def number(video):
    """The N of video-N.mp4, or nothing."""
    found = re.fullmatch(r"video-(\d+)\.mp4", Path(str(video)).name)
    return int(found[1]) if found else None


def used(att, film):
    """Every number this film's folder and record hold already, also those of videos that a change moved into before-N."""
    names = [v.get("video", "") for k in ("seen_before", "seen") for v in film.get(k) or []] + [p.name for p in [*att.glob("video-*.mp4"), *att.glob("before-*/video-*.mp4")]]
    return sorted({n for n in map(number, names) if n is not None} | {int(p.name) for p in att.glob("versions/*") if p.name.isdigit()})


def following(att, film):
    """The number of the next version. Nothing is ever drawn over."""
    return (used(att, film) or [-1])[-1] + 1


def files(att, desk, way):
    rows = [(att / x, x) for x in VOICE] + [(desk / x, "desk/" + x) for x in DESK]
    if way == "clips" and desk.is_dir():  # bought pictures and clips are drawn over by the next mending under the same names
        rows += [(p, "desk/" + p.name) for p in sorted(desk.iterdir()) if p.is_file() and (p.name.startswith("p-") or p.name == "things.jpg")]
    return rows


def keep(att, film, n, **more):
    """What version n was made from. version.json comes last: it says that the version is whole."""
    home = att / "versions" / str(n); core.clear(home)
    for path, name in files(att, att / "desk", film.get("way")):
        if path.is_file():
            _copy(path, home / name)
    home.mkdir(parents=True, exist_ok=True)
    (home / "version.json").write_text(json.dumps(dict({k: film.get(k) for k in TELLING}, video=f"video-{n}.mp4", **more), ensure_ascii=False, indent=1), encoding="utf-8")
    return home


def whole(att, n):
    """The folder and the record of version n. Nothing for a version from before versions were kept."""
    home = att / "versions" / str(n)
    try:
        return home, json.loads((home / "version.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None


def restore(att, film, video):
    """Beats, voice and desk become those of this version, because it is the film that goes out. True when anything was different."""
    n = number(video); home, had = whole(att, n) if n is not None else (None, None)
    if not home:
        return False
    desk, changed = att / "desk", False
    for path, name in files(att, desk, film.get("way")):
        old = home / name
        if old.is_file():
            if not path.is_file() or path.read_bytes() != old.read_bytes():
                _copy(old, path); changed = True
        elif path.is_file() and path.parent == desk:  # a file a later version added
            path.unlink(); changed = True
    for k in ("beats", "landed", "name_on", *(("lands_on",) if film.get("tried") else ())):
        if had.get(k) is not None and film.get(k) != had[k]:
            film[k] = had[k]; changed = True
    if "own_waits" in had and not had["own_waits"]: film.pop("own_waits", None)  # a version from before the wish
    if changed and film.get("way") != "clips":  # whoever drew it remembers a later film: the next note goes to somebody who is given this one. (Bought clips need their session, without it they would be bought again)
        film["session"] = None
    return changed
