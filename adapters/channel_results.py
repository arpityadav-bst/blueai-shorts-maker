"""Read how a public YouTube channel's Shorts did, so nobody has to prepare a file.

  python -B -X utf8 adapters/channel_results.py CHANNEL_LINK [--videos 40]

Prints each Short with its age, views, length and how many times the channel's normal result it got. Public pages only, no login.
Instagram does not show this without a login: there the user pastes titles and views, or gives any file.
"""
import argparse, json, statistics, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from links import channel

SETTLED = 3  # days until a Short's first views have come in
ENOUGH = 8   # settled Shorts below this prove nothing


def ask(what, *more):
    return subprocess.run(["yt-dlp", "-q", "--no-warnings", "--ignore-errors", "--encoding", "utf-8", *more, what], capture_output=True, text=True, encoding="utf-8", timeout=90).stdout


def one(ident):
    link = "https://www.youtube.com/watch?v=" + ident
    found = ask(link, "--skip-download", "--print", "%(upload_date)s\t%(view_count)s\t%(duration)s\t%(title)s").strip().split("\t", 3)
    if len(found) != 4 or not all(x.replace(".", "", 1).isdigit() for x in found[:3]):
        return None
    return dict(title=found[3], link=link, days=(date.today() - datetime.strptime(found[0], "%Y%m%d").date()).days, views=int(found[1]), seconds=round(float(found[2])))


def results(rows):
    ready = [r for r in rows if r["days"] >= SETTLED]
    normal = statistics.median(r["views"] for r in ready) if ready else 0
    for r in ready:
        r["times_normal"] = round(r["views"] / normal, 1) if normal else None
    return dict(read=date.today().isoformat(), settled=len(ready), too_new=len(rows) - len(ready), normal_views=normal,
                videos=sorted(ready, key=lambda r: -r["views"]),
                **({} if len(ready) >= ENOUGH else {"warning": f"Only {len(ready)} settled Shorts. Too few to say what works, tell the user"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("link"); parser.add_argument("--videos", type=int, default=40)
    a = parser.parse_args()
    try:
        home = channel(a.link)
        idents = ask(home + "/shorts", "--flat-playlist", "-I", f"1:{a.videos}", "--print", "id").split()
        if not idents:
            sys.exit(f"No public Shorts found at {home}. Check the link with the user, or ask for a pasted list of titles and views")
        with ThreadPoolExecutor(8) as pool:
            rows = [r for r in pool.map(one, idents) if r]
        print(json.dumps(dict(channel=home, unreadable=len(idents) - len(rows), **results(rows)), ensure_ascii=False, indent=1))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"HOLD {type(error).__name__} {error}")
