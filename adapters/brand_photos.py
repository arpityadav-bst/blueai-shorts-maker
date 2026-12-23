"""Save a brand's own pictures, found while researching it, so a film may show the real place or thing.

  python -B -X utf8 adapters/brand_photos.py RUN "URL::what the picture shows" ["URL::what it shows" ...]
  python -B -X utf8 adapters/brand_photos.py RUN --page PAGE "URL::what it shows" ...     for pictures the brand's own page shows from a picture host

Give the picture's own address (the image file, not the page) and one plain sentence of what is in it, written after you looked at it.
Up to eight pictures a brand are plenty: the places and things a story can turn on.

The owner's standing rule: what is found during the research for a brand may be used for that brand's own videos, and the answerer clears it,
nobody is asked. So this saves each picture into runs/RUN/assets/, and writes it into brief.json under "assets" as checked, allowed and cleared
by the answerer, with the address it came from. Only the brand's own pictures are taken: from the brand's own site (the product's page named in
the order, or else the site most of the brief's facts were read from), or, with --page, a picture that a page of that site itself shows from a
picture host. Never a creator's, a news site's or another brand's.
A picture is only ever a thing inside the drawn world (a frame, a phone, a postcard, a window), never a card and never the ending.
"""
import json, re, sys, urllib.request
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
import core

KINDS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
LARGEST = 8 * 1024 * 1024


def own(host, sites):
    """True for the brand's own site and its own sub-sites (www, cdn, images), and for nothing else: sunny.example takes cdn.sunny.example, never evil-sunny.example."""
    host = (host or "").lower().rstrip(".")
    return any(host == site or host.endswith("." + site) for site in sites)


def allowed(folder, brief):
    """The brand's own site: the product's page named in the order, or else the site most of the brief's facts were read from. A news page cited for one fact is not it."""
    strip = lambda link: re.sub(r"^www\.", "", (urlsplit(str(link)).hostname or "").lower())
    order = folder / "order.json"
    mine = strip(core.read(order).get("product_source", "")) if order.is_file() else ""
    if "." not in mine:
        read = [strip(f.get("source", "")) for f in brief.get("facts", {}).values()]
        read = [h for h in read if "." in h]
        mine = max(set(read), key=read.count) if read else ""
    return {mine} if "." in mine else set()


def main(args):
    page = args[args.index("--page") + 1] if "--page" in args and args.index("--page") + 1 < len(args) else ""
    args = [a for a in args if a not in ("--page", page)]
    if len(args) < 2 or any("::" not in a for a in args[1:]) or len(args) > 9:
        print(__doc__)
        return 2
    folder = ROOT / "runs" / core.identifier(args[0])
    path = folder / "brief.json"
    if not path.is_file():
        print(json.dumps(dict(status="HOLD", reason="Write the brief first: the pictures come from the pages its facts were read from")))
        return 1
    brief, sites = core.read(path), None
    sites = allowed(folder, brief)
    assets, saved, refused, shown = dict(brief.get("assets") or {}), {}, {}, ""
    if page:  # the brand's own page: what it shows may come from a picture host
        try:
            if urlsplit(page).scheme != "https" or not own(urlsplit(page).hostname, sites):
                raise ValueError("--page must be a page of the brand's own site (" + ", ".join(sorted(sites)) + ")")
            with urllib.request.urlopen(urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as answer:
                shown = answer.read(4 * 1024 * 1024).decode("utf-8", "replace")
        except Exception as why:
            print(json.dumps(dict(status="HOLD", reason=f"The page could not be read: {str(why)[:200]}"), ensure_ascii=False))
            return 1
    (folder / "assets").mkdir(exist_ok=True)
    for row in args[1:]:
        link, shows = (x.strip() for x in row.split("::", 1))
        try:
            on_page = bool(shown) and (link in shown or link.split("?")[0] in shown or urlsplit(link).path in shown and len(urlsplit(link).path) > 12)
            if urlsplit(link).scheme != "https" or not (own(urlsplit(link).hostname, sites) or on_page):
                raise ValueError("not from a page this brief rests on (" + ", ".join(sorted(sites)) + "): only the brand's own pictures are taken")
            if len(shows.split()) < 3:
                raise ValueError("say in a sentence what the picture shows, after looking at it")
            ask = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(ask, timeout=60) as answer:
                came = urlsplit(answer.geturl()) if hasattr(answer, "geturl") else urlsplit(link)
                if came.scheme != "https" or not (own(came.hostname, sites) or on_page and came.hostname == urlsplit(link).hostname):
                    raise ValueError("the address leads on to another site (" + str(came.hostname) + "): not taken")
                kind = (answer.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                data = answer.read(LARGEST + 1)
            if kind not in KINDS or len(data) > LARGEST:
                raise ValueError(f"not a picture this takes ({kind or 'unknown kind'}, {len(data) // 1024} KB). JPG, PNG or WEBP up to 8 MB")
            key = re.sub(r"[^a-z0-9]+", "-", Path(urlsplit(link).path).stem.lower()).strip("-")[:36] or "picture"
            while key in assets and assets[key].get("source") != link or any(k != key and Path(str(v.get("file", ""))).stem == key for k, v in assets.items()):
                key += "-2"
            target = folder / "assets" / (key + KINDS[kind])
            target.write_bytes(data)
            assets[key] = dict(type="photo", file=f"assets/{target.name}", sha256=core.file_id(target), shows=shows, source=link, platforms=["youtube", "instagram", "tiktok"],
                               verified=True, permitted=True, cleared=True, checked_on=date.today().isoformat(), expires=None,
                               cleared_by="the answerer: found on the brand's own pages during the research for this brand, the owner's standing rule")
            saved[key] = target.name
        except Exception as why:
            refused[link] = str(why)[:200]
    if saved:
        brief["assets"] = assets
        core.write_json(path, brief, replace=True)
    print(json.dumps(dict(status="SAVED" if saved else "HOLD", saved=saved, refused=refused,
                          next="The batch may now show these inside a film's world. Say in the report which pictures were taken and from where"), ensure_ascii=False, indent=1))
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
