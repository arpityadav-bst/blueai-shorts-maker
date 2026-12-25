"""What became of films that were posted: read back, laid against the account's usual, shown. It informs. It never picks a format, never leaves one out, never posts, and writes nowhere but in state/results/.

state/results/<brand>.jsonl, private, one JSON row a line:
  {"kind":"account","platform":"instagram","account":"NAME","read_on":"2026-12-28","followers":4100,"usual_reach":900,"posts_a_week":5}      usual_reach: the middle reach of its last 20 posts, read before our first film
  {"kind":"reading","film":"RUN/SLOT/N","posted_id":"","platform":"instagram","account":"NAME","went_out":"2026-12-29T18:00","others_that_day":2,"at":"72h","read_on":"2027-01-01",
   "reach":2100,"average_watch_s":null,"sends":40,"saves":null,"comments":12,"follows":null,"top_comments":["..."],"questions":["Where is this?"]}
Every number may be empty: empty is "nobody read it", never nought. <brand>-map.json holds films that went out before films had ids: {"their id in the list": {"film","run","slot","title","format","platform"}}.
"The account's usual" is always the last usual_reach read for that account. adapters/results.py writes the rows."""
import json, re, statistics
import batch_past, core

AT = {"1h": 1, "24h": 24, "72h": 72, "7d": 168}
SETTLED = ("7d", "72h")            # earlier readings only show that a film started
NUMBERS = ("reach", "average_watch_s", "sends", "saves", "comments", "follows")
WINNER, CHANCE, TIRED, LATE = 2, 2, 5, 10    # twice the usual; a gap under about double is chance; five posted films in a row under the usual


def slug(brand):
    return batch_past.mark(str(brand))


def place(brand, home=None):
    return (home or core.HOME) / "state/results" / (slug(brand) + ".jsonl")


def lines(path):
    out = []
    for x in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []:
        try: row = json.loads(x)
        except ValueError: continue
        if isinstance(row, dict): out.append(row)
    return out


def rows(brand, home=None):
    return lines(place(brand, home))


def number_of(film):
    """The story a slot holds now, as the last part of a film's id. After a swap it is another one."""
    return str(film.get("idea_no", film.get("tries", 1)))


def went_as(root, r):
    """Under which title and which ids a film of ours may stand in the world: the title written for posting, the user's own words for it, the id of its row in the team's list."""
    base = root / "runs" / str(r.get("run")); slot = str(r.get("slot")); state, words = base / "batch/state.json", base / "films/deliver-words.json"
    try:
        f = core.read(state)["films"].get(slot) or {} if state.is_file() else {}; own = core.read(words).get(slot) or {} if words.is_file() else {}
    except (OSError, ValueError, KeyError, AttributeError): return {}
    if not f or number_of(f) != str(r["id"]).rsplit("/", 1)[-1]: return {}
    return dict(titles=[t for t in ((f.get("post") or {}).get("title"), own.get("title")) if t], names=[f"{x}-{r['run']}-{slot}" for x in starts(r.get("brand"))])


def starts(brand):
    """What the ids of a brand's rows may begin with, the longest first: the whole name, or its first word as older rows had it."""
    first = re.sub(r"[^a-z0-9]+", "", (str(brand).lower().split() or [""])[0]); return sorted({x for x in (slug(brand), first) if x}, key=lambda x: (-len(x), x))


def sent(up, brand, home=None):
    """Written the moment films went up: which story it was, under which title and id. Later the slot may hold another story. It never stops a delivery."""
    try:
        root, new = home or core.HOME, []; have = lines(place(brand, home))
        for r in up:
            f = core.read(root / "runs" / r["run"] / "batch/state.json")["films"][r["slot"]]
            row = dict(kind="sent", film=f"{r['run']}/{r['slot']}/{number_of(f)}", listed_as=r["key"], title=r["title"])
            if row not in have: new.append(row)
        path = place(brand, home); path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="") as out: out.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in new)
        return len(new)
    except Exception: return 0  # the film is out: nothing here may turn that into an error


def films(brand, home=None):
    """Every film of the brand that this computer made for real, by its id: made.jsonl and the map of older uploads."""
    root = home or core.HOME; out = {}
    for r in lines(root / "state/made.jsonl"):
        if r.get("id") and r.get("platform") and r.get("format") and slug(r.get("brand")) == slug(brand) and not r.get("test"): out[r["id"]] = dict(r, **went_as(root, r))
    path = place(brand, home).with_name(slug(brand) + "-map.json")
    for ident, r in (core.read(path) if path.is_file() else {}).items():
        if isinstance(r, dict) and r.get("film") and r.get("platform") and r.get("format"): out[r["film"]] = dict(r, **out.get(r["film"], {}), id=r["film"], listed_as=ident, listed_title=r.get("listed_title"))
    for r in rows(brand, home):
        if r.get("kind") == "sent" and r.get("film") in out:
            film = out[r["film"]]; film["titles"], film["names"] = [*film.get("titles", []), r.get("title")], [*film.get("names", []), r.get("listed_as")]
    for r in out.values(): r["title"] = r.get("title") or r.get("listed_title") or r["id"]
    return out


def usual(have, platform, account):
    got = [r for r in have if r.get("kind") == "account" and r.get("platform") == platform and (not account or r.get("account") == account) and number(r.get("usual_reach"))]
    if not account and len({r.get("account") for r in got}) > 1: return None  # nobody said which of them it is
    return sorted(got, key=lambda r: str(r.get("read_on")))[-1]["usual_reach"] if got else None  # of two on one day the one written later


def number(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 else None


def times(row, have):
    """This reading as times the account's usual. None when the reach or the usual was never read."""
    base = usual(have, row.get("platform"), row.get("account")); return round(row["reach"] / base, 2) if base and number(row.get("reach")) else None


def rank(r):
    """Of two readings the later one counts. One taken from a public page long after the day it is named for stands behind a real one."""
    return ((r.get("days_out") or 0) <= LATE, AT[r["at"]], str(r.get("read_on")))


def standing(have):
    """The one reading that counts for each film: its latest settled one with a reach. {film: row with "times"}"""
    out, day = {}, {r.get("film"): r["went_out"] for r in have if r.get("kind") == "reading" and r.get("went_out")}  # one reading that names the day is enough
    for r in have:
        if r.get("kind") != "reading" or r.get("at") not in SETTLED or times(r, have) is None: continue
        old = out.get(r.get("film"))
        if not old or rank(r) >= rank(old): out[r["film"]] = dict(r, times=times(r, have), went_out=day.get(r["film"]))
    return out


def by_format(brand, home=None):
    """{(platform, format): {...}} for formats with posted films of ours. A film with early or empty readings is counted as posted and judges nothing."""
    have, known = rows(brand, home), films(brand, home); held, out = standing(have), {}
    for ident in dict.fromkeys(r.get("film") for r in have if r.get("kind") == "reading"):
        film = known.get(ident)
        if film: out.setdefault((film["platform"], film["format"]), []).append(ident)
    said = {}
    for key, idents in out.items():
        done = sorted((held[i] for i in idents if i in held), key=lambda r: str(r["went_out"] or "")); best = max(done, key=lambda r: r["times"], default=None)
        row = dict(posted=len(idents), settled=len(done), readings=sum(r.get("kind") == "reading" and r.get("film") in idents for r in have), middle_times_usual=round(statistics.median(r["times"] for r in done), 2) if done else None,
                   best=dict(film=best["film"], title=known[best["film"]].get("title"), times_usual=best["times"]) if best else None)
        if best and best["times"] >= WINNER: row["winner"] = True; row["winners"] = sum(r["times"] >= WINNER for r in done)
        dated = [r for r in done if r["went_out"]]  # which five were the last is only known of films with a day
        if len(dated) >= TIRED and all(r["times"] < 1 for r in dated[-TIRED:]): row["tired"] = True
        said[key] = row
    return said


def advice(brand, home=None):
    """For .work/advice.json: what our own posted films did, beside the scout's numbers. {} when nothing was read back yet."""
    try: got = by_format(brand, home)
    except (OSError, ValueError, KeyError, TypeError): return dict(our_posted_films=dict(formats={}, note=f"The results written down for {brand} cannot be read (state/results). Nothing is said from them."))  # they never stop a run
    if not got: return {}
    out, last = {}, []
    for (platform, name), r in sorted(got.items(), key=lambda x: bool(x[1].get("tired"))):  # a tired format is named last, never taken out
        said = f"{r['posted']} of our films posted, {r['settled']} with a settled reading ({r['readings']} readings in all)"
        if r["middle_times_usual"] is not None: said += f". The middle one: {r['middle_times_usual']} times the account's usual. The best: \"{r['best']['title']}\", {r['best']['times_usual']} times"
        if r.get("winner"): said += ". That one did twice the usual or more: worth going on with, the same people with a new want" + (". It is one film, so a second one has to show it" if r["winners"] == 1 else "")
        if r.get("tired"): said += f". Its last {TIRED} stayed under the usual: offer it last, and say why"
        out.setdefault(platform, {})[name] = dict(r, said=said)
        if r.get("tired"): last.append(f"{platform}, {name}")
    return dict(our_posted_films=dict(formats=out, **({"offer_last": last} if last else {}), note="It informs. A gap under about double is chance. The search chooses the format, and nothing here takes one out."))


def series(brand, platform, name, home=None):
    """One more line for the idea writer of a format whose film won. Empty without one."""
    try: r = by_format(brand, home).get((platform, name)) or {}
    except (OSError, ValueError, KeyError, TypeError): return ""  # results that cannot be read never stop a batch
    film = films(brand, home).get(r["best"]["film"]) if r.get("winner") else None
    if not film: return ""
    story = " ".join(str(film.get(k) or "") for k in ("subject", "turn", "ending")).strip()
    return f"\nA FILM OF THIS FORMAT DID {r['best']['times_usual']} TIMES THE ACCOUNT'S USUAL: \"{film.get('title')}\"{'. ' + story if story else ''}\nOne or two of your ideas may go on with it as a series: the same people, a NEW want, a new turn and a new end. Only when it is as good as your other ideas.\n"


def guess(film):
    """What the film is expected to do and why, by rule from what its last viewers said, written down before it goes out. Later readings are laid beside it."""
    last = (film.get("seen") or [{}])[-1]; share, sent = last.get("understood"), last.get("sent")
    if sent is None and share is None: return {}
    found = " ".join(str(x.get("text") if isinstance(x, dict) else x) for x in last.get("found") or []).lower(); dull = any(w in found for w in ("drag", "slow", "swipe", "bored", "long"))
    word = "above" if sent and (share is None or share >= .9) and not dull else "under" if sent is False or isinstance(share, (int, float)) and share < .7 else "about"
    why = [("its viewers would send it on" if sent else "its viewers would not send it on") if sent is not None else "", f"{round(share * 100)} in 100 of the story arrived" if isinstance(share, (int, float)) else "", "somebody found a part slow" if dull else ""]
    return dict(guess=dict(expects=f"{word} the account's usual", why=", ".join(x for x in why if x)))
