"""Put a watched format on the shelf that ships with this skill, so a colleague starts with it.

  python -B -X utf8 adapters/share_format.py "How a X becomes a Y" LINK LINK [more] [--learned "what makes it work, in a line"] [--rides-on "Christmas" --until 2026-12-26]

Every clip must be watched first (adapters/watch.py). Writes formats/NAME.json: links, public counts and what the reader saw,
in the reader's own words. The clips' spoken words and on-screen text belong to their makers and are left out. Sharing it is a git push, the user's call.
"""
import json, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
from links import video
from scout import STUDY, complete, watched


def facts(link):
    found = subprocess.run(["yt-dlp", "-q", "--no-warnings", "--encoding", "utf-8", "--skip-download", "--print", "%(uploader_id,uploader)s|%(upload_date)s|%(view_count)s", link],
                           capture_output=True, text=True, encoding="utf-8", timeout=90).stdout.strip().split("|")
    maker, posted, views = found if len(found) == 3 else ("", "", "")
    return dict(creator=maker or "not recorded", posted=posted if posted.isdigit() else None, views=int(views) if views.isdigit() else None)


def card(name, links):
    clips, seen, homes = [], {}, set()
    for link in links:
        home, ident, clean = video(link)
        doc = watched(ident)
        if not complete(doc):
            raise SystemExit(f"Not watched yet: python -B -X utf8 adapters/watch.py {clean}")
        homes.add(home)
        clips.append(dict(url=clean, **facts(clean), seconds=doc["seconds"]))
        seen[ident] = dict({k: doc[k] for k in STUDY.split()}, seconds=doc["seconds"], rounds=doc["rounds"], speech=doc["speech"], watched=doc["watched"],
                           scenes=[{k: s[k] for k in ("start", "end", "picture")} for s in doc["scenes"]])
    if len(homes) != 1:
        raise SystemExit("One card holds clips of one platform")
    return dict(name=name, platform=homes.pop(), seen=time.strftime("%Y-%m-%d"), clips=clips, watched=seen)


if __name__ == "__main__":
    said, words = {}, sys.argv[1:]
    for flag in ("--learned", "--rides-on", "--until"):
        if flag in words:
            i = words.index(flag); said[flag] = words[i + 1]; del words[i:i + 2]
    if len(words) < 3 or ("--rides-on" in said) != ("--until" in said):
        raise SystemExit(__doc__)
    extra = {**({"learned": said["--learned"]} if "--learned" in said else {}), **({"rides_on": dict(what=said["--rides-on"], until=time.strftime("%Y-%m-%d", time.strptime(said["--until"], "%Y-%m-%d")))} if "--until" in said else {})}
    out = ROOT / "formats" / (re.sub("[^a-z0-9]+", "-", words[0].lower()).strip("-") + ".json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(card(words[0], words[1:]), **extra), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(out)
