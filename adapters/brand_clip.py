"""Cut one short real clip of the brand, so a film may land on the real place or thing after its last drawn picture.

  python -B -X utf8 adapters/brand_clip.py RUN "LINK or FILE" --from 21.9 --seconds 3.6 --name real-1 --shows "what is in it" [--may "the owner's own words"]

A link is fetched with yt-dlp first (a reel, a video page). Look at the clip before you cut it: only the place or the thing itself, no stranger's face that can
be recognised, nobody who looks under 18, no words or logos of somebody else laid over it, at least 720 pixels wide. What fits: for a place the place itself, for a
thing you hold the real thing in use, in a hand, for an app or a site a clean recording of its real screen (no person's data, no store badge, no web address), for
a service its real result. With --look one blind viewer checks the cut at once and a clip that may hurt the brand is not written into the brief. Take three to four seconds where the clip allows it: it is played at its own speed, and a shorter cut ends on its last picture, held. Only the brand's own clips are taken: from its website, or from an account named in brief.json as "own_accounts" (["yourbrand"]: write one
there only after its page showed that it is the brand's own). One that another person posted needs --may: the words with which the owner of this brand's videos allowed it
(their standing notes for the brand, state/brand-notes/, may already hold them). It goes into brief.json as an asset of type "clip"; the script then chooses
by itself whether the story lands on it.
"""
import argparse, json, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "adapters")]
import core
import brand_photos

LONG = 3.6  # what a landing fills: three seconds and the time it takes to fade over. A shorter cut ends on its last picture, held


def posted_by(link, accounts):
    """True when the page of the clip names one of the brand's own accounts as the one who posted it. On YouTube the shown name can be anybody's, so only the handle counts."""
    plain = lambda x: re.sub(r"[^a-z0-9]+", "", str(x).lower().rstrip("/").rsplit("/", 1)[-1])
    names = {plain(x) for x in accounts} - {""}
    if not names:
        return False
    got = subprocess.run(["yt-dlp", "-q", "--no-warnings", "--skip-download", "--print", "%(uploader_id)s\n%(uploader_url)s\n%(channel_id)s" + ("\n%(channel)s" if "instagram." in link else ""), link], capture_output=True, text=True, encoding="utf-8")
    return bool(names & {plain(x) for x in (got.stdout or "").splitlines()})


def who(link):
    """The account that posted the clip, as its page names it. Empty for a plain file on a site."""
    got = subprocess.run(["yt-dlp", "-q", "--no-warnings", "--skip-download", "--print", "%(uploader_id,channel,uploader|)s", link], capture_output=True, text=True, encoding="utf-8")
    return (got.stdout or "").strip()[:100]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("clip"); p.add_argument("--from", dest="start", type=float, required=True); p.add_argument("--seconds", type=float, required=True)
    p.add_argument("--name", required=True); p.add_argument("--shows", required=True); p.add_argument("--may", default=""); p.add_argument("--look", action="store_true")
    a = p.parse_args(argv); folder = ROOT / "runs" / core.identifier(a.run); path = folder / "brief.json"
    core.check(path.is_file(), "Write the brief first")
    core.check(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", a.name), "--name: small letters, digits and hyphens")
    core.check(len(a.shows.split()) > 3, "--shows: say in a sentence what the clip shows, after looking at it")
    core.check(.8 <= a.seconds <= 4 and a.start >= 0, "--seconds is 0.8 to 4")
    brief = core.read(path); link = re.match(r"https://", a.clip); from urllib.parse import urlsplit
    core.check(a.may.strip() or link and (brand_photos.own(urlsplit(a.clip).hostname, brand_photos.allowed(folder, brief)) or posted_by(a.clip, brief.get("own_accounts") or [])),
               "Not from the brand's own site or account: name the account in brief.json as own_accounts when its page shows it is the brand's, or --may needs the words with which the owner allowed it (look in the brand's standing notes first)")
    (folder / "assets").mkdir(exist_ok=True); target = folder / "assets" / (a.name + ".mp4"); cut = folder / "assets" / (a.name + ".new.mp4")  # beside the one of that name, until it passed
    posted = who(a.clip) if link else ""
    with tempfile.TemporaryDirectory() as temp:
        source = Path(a.clip)
        if link:
            got = subprocess.run(["yt-dlp", "-q", "-f", "bv*[height<=1920]/b", "-o", temp + "/clip.%(ext)s", a.clip], capture_output=True, text=True, encoding="utf-8")
            files = list(Path(temp).glob("clip.*")); core.check(got.returncode == 0 and files, "The clip could not be fetched: " + got.stderr[-200:]); source = files[0]
        core.check(source.is_file(), "No such file: " + a.clip)
        wide = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(source)], capture_output=True, text=True).stdout.strip().split(",")
        core.check(min(int(wide[0]), int(wide[1])) >= 720, f"Only {wide[0]} by {wide[1]} pixels: it would look blurred next to the film")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a.start), "-t", str(a.seconds), "-i", str(source), "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", str(cut)], check=True)
        sys.path.insert(0, str(ROOT / "scripts")); import endcard
        at, long = endcard.shot(cut)  # a stretch of a reel often holds a picture or two of the shot before or after it
        if long:
            core.check(long >= .6, f"This stretch holds more than one shot and the longest is only {long:.1f} seconds. Take a stretch that lies inside one shot")
            one = cut.with_name("one-" + cut.name)
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(at), "-t", str(long), "-i", str(cut), "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", str(one)], check=True)
            one.replace(cut); a.seconds = long
    poster = posted if link else ""
    if a.look:
        import batch_landing as L, claude_reviews as R
        try: why = L.refused(L.look({a.name: cut}, brief["brand"], str(brief.get("product_kind") or ""), lambda room, prompt: R.parse(R.ask(str(room), "sonnet", prompt, look=True)["result"]))[a.name])
        except Exception: cut.unlink(missing_ok=True); raise
        if why: cut.unlink(); core.check(False, f"This cut is not used: a blind viewer saw {why}. Take another second or another clip")
    cut.replace(target)
    brief.setdefault("assets", {})[a.name] = dict(type="clip", file="assets/" + target.name, sha256=core.file_id(target), shows=a.shows, source=a.clip, owner=poster or ("the brand's own site or account" if not a.may.strip() else "not known, see cleared_by"), seconds=3, speed=1, platforms=["youtube", "instagram", "tiktok"],
                                                  verified=True, permitted=True, cleared=True, checked_on=date.today().isoformat(), expires=None, cleared_by=a.may.strip() or "the answerer: found on the brand's own site, for this brand's own video. Nobody was asked")
    core.write_json(path, brief, replace=True)
    print(json.dumps(dict(status="SAVED", name=a.name, next="Scripts may now land on it. Say in the report which clip was taken and from where"), ensure_ascii=False)); return 0


if __name__ == "__main__":
    try: sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error: sys.exit(f"HOLD {error}")
