"""What the person asked for: what this computer has for it, the questions worth asking, the plan in plain words. Local files only."""
import os, re
from datetime import datetime
from urllib.parse import urlsplit
import core, first_set
from core import *
from links import channel, video
from scout import complete, watched, RECENT, day

FIELDS = ("brand", "said", "videos", "product", "product_source", "market", "look", "formats_from", "formats", "stop",
          "references", "split", "same_story", "results", "scripts", "decide", "campaign", "agreed", "scout_from", "end_card", "decide_covers", "shape", "first_set")
COVERS = ("formats", "voice", "look", "all")  # what "you decide" can hand over
HANDED = dict(formats=("formats_from", "references"), look=("look",), voice=())  # the questions each one answers
NAMES = {"youtube": "YouTube Shorts", "instagram": "Instagram Reels", "tiktok": "TikTok"}
FROM = {"fresh": ["fresh"], "known": ["saved"], "known+fresh": ["saved", "fresh"], "campaign": ["campaign"],
        "fresh+campaign": ["fresh", "campaign"], "known+campaign": ["saved", "campaign"], "reference": ["reference"],
        "reference+fresh": ["reference", "fresh"]}
WHERE = {"fresh": "a fresh scout", "saved": "formats already watched", "campaign": "your own past results", "reference": "the reference you gave"}
STOPS = {"scout": "scout", "ideas": "ideas", "films": "production"}
ONE_RUN = 10  # more films than this become one small run per format
RETIRE = 2 * RECENT  # days after which a format nobody saw working again is no longer offered: a fresh scout brings it back if it still works
PART = 20  # the most films in one of those
VAGUE = re.compile(r"\b(latest|newest|new|recent|current|upcoming|best|top)\b", re.I)


def slug(name):
    return re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")


def shelf(brand_name):
    path = core.HOME / "state/formats" / (digest(norm(brand_name))[:16] + ".json")
    return read(path)["formats"] if path.is_file() else {}


def known(brand_name):
    """Every format somebody remembered: shipped cards, then this brand's own. The newer entry wins."""
    found = {}
    for path in sorted((core.HOME / "formats").glob("*.json")):
        card = read(path)
        found[card["platform"], norm(card["name"])] = dict(name=card["name"], platform=card["platform"], seen=card["seen"], clips=card["clips"], **{k: card[k] for k in ("rides_on",) if card.get(k)})
    for platform, rows in shelf(brand_name).items():
        for key, v in rows.items():
            old = found.get((platform, key))
            if not old or day(v["seen"]) > day(old["seen"]):
                times = v.get("seconds") or []
                clips = [dict(url=u, seconds=times[i] if i < len(times) else None) for i, u in enumerate(v["links"])]
                found[platform, key] = dict(name=v["name"], platform=platform, seen=v["seen"], clips=clips, own=True)
    today = datetime.now().date()
    for v in found.values():
        v["watched"] = [c for c in v["clips"] if complete(watched(video(c["url"])[1]))]
        v["days"] = (today - day(v["seen"])).days
        v["retired"] = v["days"] > RETIRE  # the owner's rule: a format that stopped working is taken out, a scout that sees it again brings it back with new clips
        v["ready"] = len(v["watched"]) >= min(2, len(v["clips"])) and not v["retired"]
    return list(found.values())


def earlier(brand_name, name):
    """Runs of this brand on this computer, newest first."""
    rows = []
    for path in (core.HOME / "runs").glob("*/brief.json"):
        try:
            b = read(path)
            if path.parent.name != name and norm(b["brand"]) == norm(brand_name):
                rows.append((path.stat().st_mtime, path.parent, b))
        except (ValueError, KeyError, AttributeError):
            continue
    return [(folder, b) for _, folder, b in sorted(rows, key=lambda r: r[0], reverse=True)]


def is_part(folder):
    path = folder / "request.json"
    return path.is_file() and bool(read(path).get("order", {}).get("part"))


def have(o, name):
    before = earlier(o["brand"], name)
    formats = known(o["brand"])
    own = [core.HOME / "runs" / name] + [f for f, _ in before]
    return dict(cfg=read(own[0] / "batch.json") if (own[0] / "batch.json").is_file() else {}, before=before, results=next((f / "campaign.json" for f in own if (f / "campaign.json").is_file()), None), others=[f for f, _ in before if not is_part(f)], formats=formats, ready=[f for f in formats if f["ready"]],
                scenes=(core.HOME / "brands" / slug(o["brand"])).is_dir(),
                new=not before and not (core.HOME / "brands" / slug(o["brand"])).is_dir())


def told(h, o):
    """What the skill has, in plain words, before any question."""
    out = [f"{o['brand']} is new here: no earlier films, facts or characters. It starts from public facts and its own simple shapes." if h["new"]
           else f"{o['brand']}: " + ", ".join(x for x in ("ready characters and scenes" if h["scenes"] else "",
                f"{len(h['others'])} earlier job{'s' * (len(h['others']) > 1)} on this computer" if h["others"] else "no earlier runs on this computer") if x) + "."]
    for f in h["ready"]:
        out.append(f"Watched format, {NAMES[f['platform']]}: {f['name']} ({len(f['watched'])} clips watched, checked {when(f['days'])}"
                   + (", may be tired by now)" if f["days"] > RECENT else ")"))
    if not h["ready"]:
        out.append("No format has been watched on this computer yet. A format is a way of telling a short video that people already watch a lot.")
    gone = [f for f in h["formats"] if f["retired"]]
    if gone:
        out.append("Taken out, nobody saw them working for over " + str(RETIRE) + " days: " + ", ".join(f"{f['name']} ({NAMES[f['platform']]}, {f['days']} days)" for f in gone) + ". A fresh scout brings one back if it still works.")
    lead = [f["name"] for f in h["formats"] if not f["ready"] and not f["retired"]]
    if lead:
        out.append("Noticed earlier but never watched, so not usable yet: " + ", ".join(lead) + ".")
    return out


def when(days):
    return "today" if days < 1 else "yesterday" if days == 1 else f"{days} days ago"


def many(n, platform):
    return f"{n} " + (NAMES[platform][:-1] if n == 1 and NAMES[platform].endswith("s") else NAMES[platform])


def option(value, label, means):
    return dict(value=value, label=label, means=means)


def question(field, text_, options, recommended=None):
    options.sort(key=lambda x: x["value"] != recommended)
    if recommended is not None:
        options[0]["label"] += " (Recommended)"
    return dict(field=field, question=text_, options=options)


def split(total, weights):
    """Whole numbers that add up, at least one each."""
    out = {k: 1 for k in weights}
    for _ in range(total - len(out)):
        out[max(out, key=lambda k: weights[k] / out[k])] += 1
    return out


def bounds(o, h, slots, big):
    """The fewest and the most formats this plan can really hold."""
    low, high, refs = 0, 0, 0
    for p, rows in slots.items():
        for src in dict.fromkeys(x.replace("campaign+", "") for x in rows):
            n = o["videos"][p] if big else sum(x.endswith(src) for x in rows)
            if src == "reference":
                refs, low, high = refs + n, low + big, high + big * min(n, len(o["references"]))
                continue
            low += 1
            high += min(n, sum(f["platform"] == p for f in h["ready"])) if src == "saved" else n
    if refs and not big:
        low, high = low + 1, high + min(refs, sum(bool(r.get("link")) for r in o["references"]))
    return (len(slots) if big else low), min(high, sum(o["videos"].values()))


def suggested(o, h):
    total = sum(o["videos"].values())
    # a few films are a test, so each tries another way of telling; from 10 on the owner's rule: a format carries about ten films. 10 films: 3 formats for variety, 50: 5, 100: 10, never more than 10 however many films
    best = 1 if o.get("shape") in first_set.ONE_FORMAT else total if total <= 3 else 3 if total <= 6 else 3 if total < 30 else 4 if total < 50 else 5 if total < 60 else min(10, total // 10)
    if not o.get("formats_from"):
        return max(len(o["videos"]), best)
    low, high = bounds(o, h, *shape(o, h))
    return max(low, min(best, high))


def questions(o, h):
    """Only what the person left open and only what is theirs to say, all of it in one go: how many and where, which product, country and language,
    where the formats come from, an end card or none. How many formats is not asked: the owner's rule sets it and the plan shows it."""
    out, v = [], o["videos"]
    if not v or "any" in v:
        n = v.get("any")
        if not n:
            out.append(question("videos", "How many videos, and where?", [option({"youtube": 2}, "2 YouTube Shorts", "A small first set"),
                option({"instagram": 2}, "2 Instagram Reels", "Reels only, a small first set"), option({"youtube": 1, "instagram": 1}, "1 Short and 1 Reel", "One of each"), option({"youtube": 5}, "5 YouTube Shorts", "Enough to compare")]))
        else:
            half = {"youtube": n - n // 2, "instagram": n // 2}
            out.append(question("videos", f"Where should the {n} videos go?", [option({"youtube": n}, "YouTube Shorts", f"All {n}"),
                option({"instagram": n}, "Instagram Reels", f"All {n}")] + ([option(half, "Both", many(n - n // 2, "youtube") + " and " + many(n // 2, "instagram"))] if n > 1 else [])))
    if h["new"] and not o.get("product"):
        out.append(question("product", f"Which {o['brand']} product exactly?", [
            option("the newest one", "Find the newest one", "I look on the brand's own site and tell you its name before anything else"),
            option("the brand itself", "The brand, no single product", "Works for a feeling, weaker for a story")], "the newest one"))
    if not o.get("market") and not h["before"]:
        out.append(question("market", "Which country and language is it for?", [option("Worldwide, English", "Worldwide, English", "No local prices or offers"),
            option("India, English", "India, English", "What is sold and true in India"), option("India, Hinglish", "India, Hinglish", "Hindi the way people speak it, in Roman letters on screen"), option("United States, English", "United States, English", "What is sold and true in the US")], "Worldwide, English"))
    for r in o["references"]:
        if not r.get("link") and not r.get("means"):
            out.append(question("references", f"I have no watched example of the style '{r['style']}'. How do I get it right?", [
                option("find", "Find three examples", "I show three real videos, you say which one you mean"),
                option("link", "I will paste a link", "The safest way"), option("describe", "You decide what it means", "I describe it in one line in the plan")], "find"))
    if not o.get("formats_from"):  # asked with the rest, also while the platform is still open
        named = [p for p in v if p != "any"]
        ready = [f for f in h["ready"] if not named or f["platform"] in named]
        young = [f for f in ready if f["days"] <= RECENT]
        rows = [option("fresh", "Fresh scout", "I search what works right now, watch it and show you the best formats")]
        if ready:
            rows.append(option("known", "Formats already watched", "Fastest. " + ", ".join(f"{f['name']} for {NAMES[f['platform']]}" for f in ready)
                + "".join(f". {NAMES[p]} has none, so it still gets a scout" for p in named if p not in [f["platform"] for f in ready])))
            if named and min(v.values()) > 1 or v.get("any", 0) >= 4:  # each platform needs a film for each of the two sources
                rows.append(option("known+fresh", "Watched formats and a fresh scout", "Some films use a format above, the others use new ones I find"))
        rows.append(option("fresh+campaign", "Fresh scout and past results", ("I already have your results from the job " + h["results"].parent.name if h["results"] else "Your own posted videos: paste a YouTube channel link, or a list of titles and views")
            + ". They show what your audience liked, the scout brings what is new"))
        enough = bool(v) and len(young) >= suggested(o, h)
        out.append(question("formats_from", "Where should the formats come from?", rows, "known" if enough and not h["new"] else "known+fresh" if any(f.get("own") for f in young) and any(r["value"] == "known+fresh" for r in rows) else "fresh"))
    if o.get("stop", "films") == "films" and not o.get("end_card") and o.get("scripts") != "wait":  # the step by step way has no card
        out.append(question("end_card", "Should the films end on a card with the brand's name?", [
            option("yes", "Yes, a postcard of the real product or place", "Two seconds after the story: a real photo with the brand's name and what it is. The viewer sees that it exists. No web address, no sales line"),
            option("no", "No end card", "Each film ends on its story. Feels least like an ad, but fewer people remember the name")], "no"))
    return out


def tidy(o, h):
    """Check the file, read every link once, resolve a style we already know."""
    extra = set(o) - set(FIELDS)
    check(not extra, f"order.json does not know: {', '.join(sorted(extra))}. It takes " + ", ".join(FIELDS))
    require(o, "brand said", "order.json")
    v = o.setdefault("videos", {})
    check(isinstance(v, dict) and set(v) <= {*PLATFORMS, "any"} and ("any" not in v or len(v) == 1) and all(type(n) is int and 0 < n <= 500 for n in v.values()),
          'videos is a count per platform, such as {"youtube": 2, "instagram": 1}, or {"any": 100} when no platform was named')
    check("tiktok" not in v, "This skill makes YouTube Shorts and Instagram Reels. The same upright Reel file can be posted on TikTok by hand: offer that, and order it as Instagram")
    check(o.get("stop", "films") in STOPS, "stop is scout, ideas or films")
    check(o.get("formats_from") in (None, "", *FROM), "formats_from is one of " + ", ".join(FROM))
    check(o.get("formats") is None or type(o["formats"]) is int and o["formats"] > 0, "formats is a whole number")
    check(o.get("end_card") in (None, "", "no", "yes"), "end_card is yes or no")
    check(o.get("shape") in (None, "", *first_set.SHAPES), "shape is one of " + ", ".join(first_set.SHAPES)); check(o.get("first_set") in (None, "", "no", "yes"), "first_set is yes or no")
    tongue = str(o.get("market") or "").partition(",")[2].strip()
    check(not tongue or re.match(r"\W*(english|hindi|hinglish|no words)\b", tongue, re.I), f'The narrator speaks English, Hindi and Hinglish only, not {tongue}. Ask the user now: films in English, or films in which nobody speaks (market "{str(o.get("market")).partition(",")[0]}, no words")')
    refs = o.setdefault("references", [])
    check(isinstance(refs, list) and all(isinstance(r, dict) and set(r) <= {"link", "style", "means"} and (text(r.get("link")) or text(r.get("style"))) for r in refs),
          'references is a list of {"link": "..."} or {"style": "..."}')
    for r in refs:
        if not r.get("link"):
            words = set(norm(re.sub(r"[^\w\s]", " ", r["style"])).split()) - {"a", "an", "the", "style", "format", "video", "videos", "like"}
            hit = [f for f in h["ready"] if len(words) > 1 and words <= set(norm(f["name"]).split())]
            if hit and not r.get("means"):
                r["link"] = hit[0]["watched"][0]["url"]
        if r.get("link"):
            r["link"] = video(r["link"])[2]
    mine = o.get("results")
    if mine is not None:
        check(isinstance(mine, dict) and mine and set(mine) <= set(PLATFORMS) and all(map(text, mine.values())),
              'results says where the numbers of each platform come from, such as {"youtube": "https://www.youtube.com/@name", "instagram": "the pasted titles and views"}')
        if (mine.get("youtube") or "").strip().startswith(("http", "www.", "youtube.com", "@")) and len(mine["youtube"].split()) == 1:
            mine["youtube"] = channel(mine["youtube"])
        o["formats_from"] = o.get("formats_from") or "fresh+campaign"
        check("campaign" in o["formats_from"], "results are given, but formats_from leaves past results out")
    check(o.get("scripts") in (None, "show", "wait"), "scripts is show (the user sees each one) or wait (each one needs their yes)")
    if any(r.get("link") for r in refs) and not o.get("formats_from"):
        o["formats_from"] = "reference"
    if "reference" in (o.get("formats_from") or ""):
        check(any(r.get("link") for r in refs), "formats_from says reference, but references holds no link")
    return o


def covers(o, what):
    """Whether the person left this to the skill. An order agreed before "decide_covers" existed handed over everything."""
    if not text(o.get("decide")):
        return False
    rows = o.get("decide_covers")
    return rows is None or "all" in rows or what in rows


def settle(o, h):
    """The person said to decide: take every recommendation for what they left to us, one after another so each rests on the answers before it, and still show the plan."""
    mine = {f for k, rows in HANDED.items() if covers(o, k) for f in rows}
    for _ in range(12):
        open_ = [q for q in questions(o, h) if covers(o, "all") or q["field"] in mine]
        if not open_:
            break
        q = open_[0]
        if q["field"] == "references":
            for r in o["references"]:
                if not r.get("link") and not r.get("means"):
                    r["means"] = "as I understand it: " + r["style"]
        else:
            o[q["field"]] = q["options"][0]["value"]
    return o


def sources(o, h, platform):
    """Where this platform's formats come from. Watched formats of one platform say nothing about another."""
    rows = FROM[o["formats_from"]]
    if "saved" in rows and not any(f["platform"] == platform for f in h["ready"]):
        rows = ["fresh"] + [x for x in rows if x not in ("saved", "fresh")]
    proven = proof(o, h)
    if "campaign" in rows and proven and platform not in proven:
        rows = [x for x in rows if x != "campaign"] or ["fresh"]
    return rows


def proof(o, h):
    """The platforms the person has results for. Results of one platform say nothing about another."""
    return set(o.get("results") or (read(h["results"])["platforms"] if h["results"] else ()))


def spread(o, h):
    """One source per film. A single film may still lean on past results for the same scouted format."""
    out, wish = {}, o.get("split") or {}
    if wish and not any(isinstance(x, dict) for x in wish.values()):
        check(len(o["videos"]) == 1, 'With two platforms split names each one, such as {"youtube": {"reference": 1, "fresh": 1}, "instagram": {"fresh": 2}}')
        wish = {next(iter(o["videos"])): wish}
    check(set(wish) <= set(o["videos"]), "split names a platform that has no films")
    for p, n in o["videos"].items():
        rows = sources(o, h, p)
        if p in wish:
            part = {"saved" if k == "known" else k: v for k, v in wish[p].items()}
            check(set(part) <= set(rows) and all(type(v) is int and v >= 0 for v in part.values()) and sum(part.values()) == n,
                  f"split must share out the {n} films for {NAMES[p]} between " + " and ".join("known" if x == "saved" else x for x in rows))
            out[p] = [x for x in rows for _ in range(part.get(x, 0))]
            continue
        if n < len(rows):
            check("campaign" in rows and len(rows) == 2 and rows[0] != "reference", f"{many(n, p)} cannot follow {len(rows)} sources. "
                  "Choose fresh for a new scout, or known, which uses a watched format where there is one and scouts for the other platform")
            out[p] = ["campaign+" + rows[0]] * n
        else:
            out[p] = [rows[i % len(rows)] for i in range(n)]
    return out


def shape(o, h):
    """Which source each film follows. A large order only knows it per platform until the formats are picked."""
    big = sum(o["videos"].values()) > ONE_RUN
    return ({p: sources(o, h, p) for p in o["videos"]} if big else spread(o, h)), big


def site(link):
    return re.sub(r"^www\.", "", urlsplit(link).hostname or link)


def lines(o, h, slots):
    total, count = sum(o["videos"].values()), o["formats"]
    big, free, picks, plural = total > ONE_RUN, covers(o, "all"), covers(o, "formats"), "s" * (total > 1)
    out = [f"{total} film{plural} for {o['brand']}: " + " and ".join(many(n, p) for p, n in o["videos"].items()) + "."]
    last = h["before"][0][1] if h["before"] else {}
    found = f" (name found on {site(o['product_source'])})" if text(o.get("product_source")) and o["product_source"] != "user" else ""
    place = str(o.get("market") or last.get("market") or "")
    tongue = place.split(",", 1)[1].strip() if "," in place else ""
    out.append(f"About: {o.get('product') or last.get('product_kind') or o['brand'] + ' itself'}{found}. For: {place}. Language of the narrator: {tongue or 'English, because none was named. Say so if it should be another'}."
               + (" Taken from your last job, say so if it changed." if last and not (o.get("product") and o.get("market")) else ""))
    used = {s for rows in slots.values() for x in rows for s in x.split("+")}
    for p, rows in slots.items():
        if o["formats_from"].startswith("known") and "saved" not in "+".join(rows):
            out.append(f"{NAMES[p]} has no watched format yet, so it gets a fresh scout.")
        if "campaign" in o["formats_from"] and "campaign" not in "+".join(rows):
            out.append(f"{NAMES[p]} has no past results, so nothing there is based on them.")
    out.append("Formats come from " + " and ".join(WHERE[s] for s in ("reference", "saved", "fresh", "campaign") if s in used) + ".")
    kept = [f["name"] for f in h["ready"] if f.get("own") and f["platform"] in o["videos"] and f["days"] <= RECENT]
    if kept and "saved" not in used and "reference" not in used:  # the brand's own strong formats are never left lying in silence
        out.append(f"Already watched and strong for {o['brand']}: {', '.join(kept)}. Say so if some films should use them too.")
    if not big:
        for p, rows in slots.items():
            if len(set(rows)) > 1:
                out.append(f"{NAMES[p]}: " + " and ".join(f"{rows.count(s)} from {WHERE[s]}" for s in dict.fromkeys(rows)) + ".")
    for r in o["references"]:
        out.append(f"Your reference: {r['link']}. I watch it fully and rebuild how it works and how it feels, never its characters, words or pictures." if r.get("link")
                   else f"The style '{r['style']}': {r['means']}. It sets the look, the formats still come from the line above.")
    if o["references"]:
        out.append("It is drawn in 3D code, unless you choose a bought look when I ask about the art style after the search.")
    if "fresh" in used:
        out.append("The scout opens public pages in a browser." + ("" if free else " Saying yes to this plan allows it."))
    if "campaign" in used:
        mine = o.get("results") or {}
        out.append("Past results: " + (" and ".join(f"the public view counts of {v}" if v.startswith("https://www.youtube.com/") else f"the {NAMES[p]} numbers you gave" for p, v in mine.items() if p in slots)
                   if mine else f"what the job {h['results'].parent.name} already holds, tell me if there is something newer") + ".")
    if used != {"reference"}:
        ready, start = already(o, h, slots, big), f"{count} format{'s' * (count > 1)} for {total} film{plural}."
        left, both = count - len(ready), " and ".join(filter(None, ready))
        what = "them" if not ready else "the other one" if left == 1 else f"the other {left}"
        if ready:
            start += f" {both[0].upper() + both[1:]} {'is' if len(ready) == 1 else 'are'} already set."
        out.append(start + ("" if o["stop"] == "scout" or left < 1 else f" I pick {what} and tell you why." if picks else f" I pick {what} from what was found and tell you why. Say so now if you want to pick yourself."))
    else:
        out.append(f"{'The film follows' if total == 1 else 'Both films follow' if total == 2 else f'All {total} films follow'} your reference{'s' * (count > 1)}, nothing else is searched.")
    if o["stop"] != "scout" and (total > 1 or o.get("shape")):
        out.append(first_set.SHAPES[first_set.shape(o, o.get("results") or h["results"])] + ". Say so if you want another kind of set.")
    if first_set.line(o, h.get("cfg")):
        out.append(first_set.line(o, h.get("cfg")))
    if o.get("same_story"):
        out.append("One story for both platforms, told in a format that works on each.")
    if o.get("look"):
        out.append("The product on screen: " + ("simple 3D shapes with the name on it, not an exact copy of the real one" if o["look"] == "simple shapes" else
                   "its own pictures, which I look up on its own site" if o["look"] == "own files" else o["look"]) + ".")
    if big and o["stop"] != "scout":
        out.append("That is too many for one go, so each format becomes its own job. The jobs run side by side as far as this computer allows, without asking you. "
                   "One stuck film never stops another, and you can stop after any format.")
    out.append(dict(scout="Stops after the scout.", ideas="Stops at the ideas.",
        films="Goes up to finished films on this computer, all in one go and without stopping to ask. A film that fails its checks is fixed or replaced, so you get the number you asked for. Nothing is uploaded.")[o["stop"]])
    if o["stop"] == "films":
        out.append("You asked to approve every script: I wait for your yes on each one before I build it. That is the slow way, the films are then made one at a time and not in one go." if o.get("scripts") == "wait" else
                   "A 12 year old test reader and a fact checker read every script, not you, and what they find is decided the way you would. The voice is the free one. "
                   + ("Each film ends with a two second card: the brand's name and what it is." if o.get("end_card") == "yes" else "No end card: each film ends on its story, or melts into about three seconds of the real thing (a place, a product in use, an app on its screen) with the name small below it, where that fits."))
        if "instagram" in o["videos"] and "fresh" in o["formats_from"]:
            out.append("To see what works on Instagram I read it in the built-in browser: if it asks for a sign-in, that is yours to do once. Without it I look at Shorts instead and say so.")
        if re.search(r"(?<!no )(?<!not )\b(hindi|hinglish)\b", str(o.get("market") or ""), re.I) and not hears_hindi():
            out.append("Checking a Hindi voice needs one more free download, about 1.5 GB. Saying yes to this plan covers it.")
    if o["stop"] == "films" and os.name != "nt":
        out.append("Film making is set up for Windows only. On this computer I can go as far as the scout and the ideas: say so and I stop there, or run the same order on a Windows computer.")
    elif o["stop"] == "films" and lacking():
        size = ", free, up to 3 GB" if any("Renderer not set up" in x for x in lacking()) else ", small and free"
        out.append(f"Making films here needs a one-time setup{size}. Saying yes to this plan lets me do it for you. If another folder on this computer already has it, "
                   "tell me which and I use that instead. Scouting and ideas work without it.")
    return out


def already(o, h, slots, big):
    """Formats nobody has to pick any more: the person's links, and the only watched format of a platform."""
    if big:
        return []
    links = min(sum(bool(r.get("link")) for r in o["references"]), sum(x == "reference" for rows in slots.values() for x in rows))
    named = [next(iter(one)) for p, rows in slots.items() if any(x.endswith("saved") for x in rows)
             for one in [{f["name"] for f in h["ready"] if f["platform"] == p}] if len(one) == 1]
    return ([] if not links else ["your reference"] if links == 1 else [f"your {links} references"] + [""] * (links - 1)) + named


@lru_cache(maxsize=1)
def hears_hindi():
    """True when the model that checks a Hindi voice is on this computer."""
    try:
        from faster_whisper.utils import download_model
        download_model("medium", local_files_only=True); return True
    except Exception:
        return False


def lacking():
    """What this computer still needs before it can make a film."""
    sys.path.insert(0, str(KIT))
    from ready import inventory
    return inventory(True)["missing"]


def changes(o):
    rows = ["How many films, and for which platform", "What kind of set: a test, variations of one film, a series, or stock", "The product or the country", "Where to stop: after the scout, at the ideas, or at finished films",
            "Where formats come from: a fresh scout, formats already watched, your own past results, or a mix" + (". A scout can be added to your reference" if o["references"] else ""),
            "How many different formats"]
    if "+" in o["formats_from"] and sum(o["videos"].values()) <= ONE_RUN:
        rows.append("How many films come from each of those")
    if o.get("look"):
        rows.append("How the product looks on screen")
    if len(o["videos"]) == 2 and len(set(o["videos"].values())) == 1 and sum(o["videos"].values()) <= ONE_RUN:
        rows.append("Two different stories instead of one" if o.get("same_story") else "One story made for both platforms")
    return rows
