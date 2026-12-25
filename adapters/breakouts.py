"""What is breaking out right now, whatever the subject and whatever the look: YouTube Shorts of the last month from small channels, with the
videos of the same kind that went nowhere beside them. Reads public pages only, downloads no video.

  python -B -X utf8 adapters/breakouts.py RUN "search" "search" ... [--week]

Give eight to twelve searches from different worlds (a choice, a fight, an animal, a puzzle, an unfair game, a ghost, a trick, a couple), none about
the brand. Looks are allowed here ("ai anime fight"). Writes runs/RUN/breakouts.json and prints it: "hits" sorted by views for each follower, with what
people comment, "not_read" for those whose page did not answer (open these by hand), and for every search how many of its videos stayed under 1,000 views. A search with one hit and thirty flops is no way of telling, it is luck.
Instagram is read by hand in the browser pane (references/scouting.md, Breakouts): there the number of shares can be seen, and shares for each like is
the number that counts most."""
import json, subprocess, sys, urllib.parse
from itertools import zip_longest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True; sys.path.insert(0, str(ROOT / "scripts"))
import paths  # finds a program that was installed a moment ago
MONTH, WEEK = "EgQIBBgB", "EgQIAxgB"  # YouTube's own filters: Shorts of this month, of this week
HIT, FLOP, DETAILS = 100_000, 1_000, 40


def ask(args, seconds):
    try:
        return subprocess.run(["yt-dlp", "--no-warnings", "--skip-download", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds).stdout
    except subprocess.TimeoutExpired:
        return ""


def search(words, span):
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(words) + "&sp=" + span
    rows = []
    for line in ask([url, "--flat-playlist", "--playlist-end", "30", "--print", "%(.{id,title,channel,view_count,duration})j"], 50).splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("id") and row.get("view_count") is not None and (row.get("duration") or 0) <= 180:
            rows.append(dict(row, search=words))
    return rows


def details(row):
    page = f"https://www.youtube.com/watch?v={row['id']}"
    count = ask([page, "--print", "%(comment_count)s"], 40).strip()  # asked by itself: once comments are read along, yt-dlp reports only how many it read (every film said 15)
    out = ask([page, "--write-comments", "--extractor-args", "youtube:max_comments=15,15,0,0;comment_sort=top",
               "--print", "%(.{view_count,like_count,comment_count,channel_follower_count,upload_date,comments})j"], 60)
    if not out.strip():  # comments switched off, or too slow with them: the numbers alone are still worth having
        out = ask([page, "--print", "%(.{view_count,like_count,channel_follower_count,upload_date})j"], 40)
    try:
        d = json.loads(out.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return dict(row, read=False)
    d["comment_count"] = int(count) if count.isdigit() else None  # not known is not nought
    views, size = d.get("view_count") or row["view_count"], d.get("channel_follower_count")  # a channel may hide it: not known is not nought
    return dict(url="https://www.youtube.com/shorts/" + row["id"], title=row["title"], channel=row["channel"], search=row["search"], seconds=row["duration"], views=views, followers=size if size else "not readable", likes=d.get("like_count"),
                comments=d.get("comment_count"), posted=d.get("upload_date"), views_a_follower=round(views / max(size, 100), 1) if size else None, comments_a_thousand_views=None if d["comment_count"] is None else round(d["comment_count"] * 1000 / max(views, 1), 2),
                people_say=[str(c.get("text", "")).replace("\n", " ")[:140] for c in (d.get("comments") or [])[:12]], read=True)


def main(args):
    span = WEEK if "--week" in args else MONTH
    names = [a for a in args if not a.startswith("--")]
    if len(names) < 2:
        print(__doc__); return 2
    folder = ROOT / "runs" / names[0]
    if not folder.is_dir():
        print(json.dumps(dict(status="HOLD", reason=f"runs/{names[0]} does not exist: place the order first"))); return 1
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(lambda q: search(q, span), names[1:]))
        hot, best = [sorted((r for r in rows if r["view_count"] >= HIT), key=lambda r: -r["view_count"]) for rows in found], {}
        for turn in zip_longest(*hot):  # the first of every search, then the second of every search: the biggest channels of one search never push out a small creator of another
            best.update({r["id"]: r for r in turn if r and r["id"] not in best})
        looked = list(pool.map(details, list(best.values())[:DETAILS]))
    hits = [h for h in looked if h.get("read")]
    unread = [dict(url="https://www.youtube.com/shorts/" + h["id"], title=h["title"], views=h["view_count"], search=h["search"]) for h in [*(h for h in looked if not h.get("read")), *list(best.values())[DETAILS:]]]  # a hit is never dropped without a word
    hits.sort(key=lambda h: -(h["views_a_follower"] or 0))  # whose size nobody can read stands last, not first
    doc = dict(span="week" if span == WEEK else "month", hits=hits, **({"not_read": unread} if unread else {}), different_over_100k=len(best), searches=[dict(search=q, seen=len(rows), over_100k=sum(r["view_count"] >= HIT for r in rows), under_1000=sum(r["view_count"] < FLOP for r in rows)) for q, rows in zip(names[1:], found)])
    (folder / "breakouts.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(status="READ" if hits else "NOTHING", **doc, next="Watch the two or three best kinds in full (adapters/watch.py), then write them into fresh.json: coverage.breakout and formats with area breakout"), ensure_ascii=False, indent=1))
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
