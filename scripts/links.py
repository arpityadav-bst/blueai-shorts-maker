"""Any normal video link, one way of reading it. No network."""
import re
from urllib.parse import parse_qs, urlsplit

HOSTS = {"youtube": ("youtube.com", "youtu.be", "youtube-nocookie.com"), "instagram": ("instagram.com",), "tiktok": ("tiktok.com",)}
PATHS = {"youtube": r"/(?:shorts|embed|live|v)/([\w-]+)/?$", "instagram": r"/(?:[\w.]+/)?(?:reels?|p|tv)/([\w-]+)/?$",
         "tiktok": r"/@[\w.-]+/video/(\w+)/?$"}
CLEAN = {"youtube": "https://www.youtube.com/watch?v=", "instagram": "https://www.instagram.com/reel/"}


def video(link):
    """Where the video lives, its ID and one clean link. A search, channel or shortened link is explained, never guessed."""
    link = link.strip() if isinstance(link, str) else ""
    u = urlsplit(link if "://" in link else "https://" + link)
    host = (u.hostname or "").lower()
    home = next((p for p, names in HOSTS.items() if any(host == n or host.endswith("." + n) for n in names)), None)
    if not home or u.scheme not in ("https", "http"):
        raise ValueError(f"Not a YouTube, Instagram or TikTok video link: {link or 'empty'}")
    found = re.search(PATHS[home], u.path)
    ident = found and found[1]
    if home == "youtube" and not ident:
        ident = u.path.strip("/") if host.endswith("youtu.be") else (parse_qs(u.query).get("v") or [""])[0] if u.path.rstrip("/") == "/watch" else ""
    if not ident or not re.fullmatch(r"[\w-]+", ident):
        raise ValueError(f"This link does not open one video: {link}. A search, channel or shortened link is only a lead. Open the video and copy its own link")
    return home, ident, CLEAN[home] + ident if home in CLEAN else f"https://www.tiktok.com{u.path.rstrip('/')}"


def channel(link):
    """A YouTube channel's own page, from any link to it or its @name."""
    link = link.strip() if isinstance(link, str) else ""
    u = urlsplit("https://www.youtube.com/" + link if link.startswith("@") else link if "://" in link else "https://" + link)
    found = re.match(r"/(@[\w.-]+|(?:channel|c|user)/[\w.-]+)(?:/|$)", u.path)
    host = (u.hostname or "").lower()
    if not found or u.scheme not in ("https", "http") or not (host == "youtube.com" or host.endswith(".youtube.com")):
        raise ValueError(f"Not a YouTube channel link: {link or 'empty'}. It looks like https://www.youtube.com/@name")
    return "https://www.youtube.com/" + found[1]
