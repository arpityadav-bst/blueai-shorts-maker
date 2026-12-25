"""What a search must be honest about: which hunt gave nothing and why, which numbers nobody could read, which format rests on one clip, which one rides on a date.
Marks and nudges for whoever ranks the formats. Nothing here refuses a style, a word or a kind of brand, and only a hunt without a word about its result is sent back.

Scouts begun before HONEST_SINCE stay as they are: what `scout.collect` returns is sealed by a hash, so nothing new may enter theirs."""
from datetime import date, datetime

HONEST_SINCE = datetime.fromisoformat("2026-12-25T18:00:00+05:30")
NUMBERS = ("likes", "shares", "comments", "followers")
UNREAD = "not readable"
number = lambda x: type(x) in (int, float) and x >= 0


def begun(run):
    """Whether this scout was begun after the marks existed."""
    try: return datetime.fromisoformat(str(run.req.get("research_started"))) >= HONEST_SINCE
    except (AttributeError, TypeError, ValueError): return False  # a saved format is read with no run behind it


# ---- 1: every hunt hands something on, or says why not
def silent(coverage, formats):
    """The hunts that were searched, gave no format, and do not say why."""
    given = {f["area"] for f in formats.values()}
    return [a for a, row in coverage.items() if isinstance(row, dict) and row.get("status") == "observed" and a not in given and not str(row.get("none_because") or "").strip()]


def handed_on(coverage, formats, platform, check):
    bad = silent(coverage, formats)
    check(not bad, f"{platform}: these hunts were searched and no format comes from them: {', '.join(bad)}. Take a format from each, or write in its coverage row \"none_because\": in one line what was found there and why none of it is a format for this brand")


def without_new(coverage):
    """For a scout begun before: a field that did not exist then never changes its seal."""
    if not isinstance(coverage, dict): return coverage
    return {a: {k: v for k, v in row.items() if k not in ("none_because", "misses_by_kind")} if isinstance(row, dict) else row for a, row in coverage.items()}


# ---- 2: numbers as numbers
def numbers(row, check, where):
    """Likes, shares, comments and followers as they stand on the page: a number, or "not readable". What is not given is left out."""
    out = {}
    for k in NUMBERS:
        if k in row and row[k] is not None:
            check(number(row[k]) or row[k] == UNREAD, f'{where}: "{k}" is a number, or "{UNREAD}" when the page does not show it'); out[k] = row[k]
    return out


def odds(e):
    """Shares for each like, likes for each follower: how far something went for its size. Only where both were read."""
    share = {}
    if number(e.get("shares")) and number(e.get("likes")) and e["likes"]: share["shares_for_each_like"] = round(e["shares"] / e["likes"], 3)
    if number(e.get("likes")) and number(e.get("followers")) and e["followers"]: share["likes_for_each_follower"] = round(e["likes"] / e["followers"], 2)
    return share


def unread(e):
    return [k for k in NUMBERS if not number(e.get(k))]


# ---- 3 and 5: one clip, and a date
def clips_watched(examples, watched, ident):
    """How many of a format's clips were really watched, and by how many makers they were made."""
    seen = [e for e in examples if watched(ident(e["url"]))]
    maker = lambda e: " ".join(str(e.get("creator") or "").lower().split())
    return len(seen), len({e["url"] if maker(e) in ("", "unknown", "not noted", "not recorded", "not readable") else maker(e) for e in seen})  # two makers nobody wrote down are not one maker


def thin(examples):
    """One clip only: fewer than two watched clips from two makers."""
    from links import video
    from scout import complete, watched
    clips, makers = clips_watched(examples, lambda i: complete(watched(i)), lambda u: video(u)[1])
    return clips < 2 or makers < 2


def ride(row, seen=None):
    """What a format lives from: said in the recommendation, or on the shelf card it came from."""
    return next((r["rides_on"] for r in (row, seen or {}) if isinstance(r.get("rides_on"), dict)), None)


def until(found):
    try: return date.fromisoformat(str((found or {}).get("until")))
    except ValueError: return None


def passed(row, seen=None, today=None):
    """The date a format rides on, once it lies behind us."""
    found = ride(row, seen); day = until(found)
    return found if day and day < (today or datetime.now().astimezone().date()) else None


def marks(examples, row, seen=None):
    """What stands beside a format on the trial's card and in the advice."""
    out = {}
    if examples and thin(examples): out["one_clip_only"] = "it rests on fewer than two watched clips from two makers"
    found = ride(row, seen)
    if found: out["rides_on"] = f"{found.get('what')}, until {found.get('until')}" + (". That date has passed" if passed(row, seen) else "" if until(found) else ". That date cannot be read: write it as 2026-12-26")
    return out


def nothing_to_drop(results, wanted):
    """The platforms on which no more formats are recommended than the plan uses."""
    few = [f"{p}: {n} recommended, {wanted[p]} wanted" for p, srcs in results.items() if 0 < (n := sum(len(r) for s, r in srcs.items() if s != "reference")) <= wanted.get(p, 0)]
    return f"The trial has nothing to drop ({'; '.join(few)}): every format goes in, also the weakest. Recommend one or two more from the hunts that gave none, when there is something good in them" if few else ""


def notes(run, raw, results):
    """What `recommend` tells the session about the ranked formats, in plain lines."""
    out = []
    for platform, sources in results.items():
        for source, rows in sources.items():
            view = raw[platform][source]
            if source in ("campaign", "reference"): continue
            for n, r in enumerate(rows):
                seen = view["formats"][r["format"]]; found = marks(seen["examples"], r["recommendation"], seen); name = seen.get("name") or r["format"]
                if "one_clip_only" in found: out.append(f"{platform}, {name}: one clip only, {found['one_clip_only']}." + (" It is ranked first: look for a second clip of the same shape, by somebody else, and watch it before you rank it first." if n == 0 else ""))
                if "rides_on" in found: out.append(f"{platform}, {name}: rides on {found['rides_on']}" + (", so it is named last." if passed(r["recommendation"], seen) else "."))
                gone = [f"{e.get('creator')} ({', '.join(unread(e))})" for e in seen["examples"] if unread(e)]
                if gone: out.append(f"{platform}, {name}: not read: {'; '.join(gone)}." + (" Nobody may call it a small account." if any("followers" in unread(e) for e in seen["examples"]) else ""))
            hits = ((view.get("coverage") or {}).get("breakout") or {}).get("seen") if isinstance(view.get("coverage"), dict) else None
            blind = sum(1 for x in hits or [] if isinstance(x, dict) and not number(x.get("followers")))
            if blind: out.append(f"{platform}: {blind} of {len(hits)} breakout finds have no follower count. They may be hits of large accounts: only the others count as small ones breaking out.")
    return out
