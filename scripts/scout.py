"""Evidence intake is local. Discovery and editorial interpretation are separate."""
import re
from datetime import date, datetime, timezone
from html import escape
import core
import look_ways
import scout_marks as H
from core import *
from links import video


AREAS = ("direct", "indirect", "adjacent", "wildcard")
INDIRECT_SINCE = datetime.fromisoformat("2026-12-24T21:00:00+05:30")  # what people choose INSTEAD of the product became its own hunt
SAID = {"3d plain": r"3-?d|three.dimension|low.?poly|cgi|render", "3d glossy": r"3-?d|three.dimension|cgi|render|gloss", "2d flat": r"2-?d|flat|hand.?drawn|vector|cartoon", "anime": r"anime|manga",
        "real footage": r"real|live.?action|footage|filmed|camera|phone video|people on", "photos": r"photo|still pictures|slideshow", "screen recording": r"screen"}  # a label, and what the watcher of a clip must have written for it
LOOKS = ("3d plain", "3d glossy", "2d flat", "anime", "real footage", "photos", "screen recording", "mixed")

BREAKOUTS_SINCE = datetime.fromisoformat("2026-12-24T00:00:00+05:30")
JUDGED_SINCE = datetime.fromisoformat("2026-12-24T18:00:00+05:30")  # from here on every fresh format shows its four conditions


def day(value):
    if len(value) == 8 and value.isdigit():
        return datetime.strptime(value, "%Y%m%d").date()
    return date.fromisoformat(value[:10])


def url_id(platform, url):
    home, ident, _ = video(url)
    check(home == platform, f"Need the actual {platform} player URL")
    return ident


def clock(value):
    """Seconds from "M:SS", "H:MM:SS" or a number. Nothing for a time that cannot be read."""
    try:
        return sum(float(part) * 60 ** i for i, part in enumerate(reversed(str(value).split(":"))))
    except (TypeError, ValueError):
        return None


def breakout(row):
    """The fifth hunt: what explodes right now with no thought of the brand. Its searches may name any look. Hits alone prove nothing, so the misses are counted, and the comments are read."""
    check(isinstance(row, dict), 'coverage has no "breakout" area: the hunt for what small accounts are breaking out with right now, any subject, any look (scouting.md, Breakouts; python -B -X utf8 adapters/breakouts.py RUN "search" ...)')
    require(row, "access finding limits", "breakout")
    check(row.get("status") in ("observed", "inaccessible"), "breakout: record actual access")
    if row["status"] == "inaccessible":
        unique(row.get("queries") or [], 1, "breakout: write down the search that was tried before it counts as not open. Searches")
        return
    unique(row["queries"], 6, "breakout: at least six searches from different worlds. Searches")
    seen = [x for x in row.get("seen") or [] if isinstance(x, dict) and text(x.get("url")) and text(x.get("why")) and text(x.get("kind")) and positive(x.get("views") or x.get("likes"))]
    seen = list({str(x["url"]).split("?")[0].rstrip("/") if "watch?" not in str(x["url"]) else str(x["url"]): x for x in seen}.values())  # one video counts once
    check(len(seen) >= 6 and len({norm(x["kind"]) for x in seen}) >= 3, 'breakout: "seen" needs at least six different hits of three different kinds, each with url, kind, views or likes, followers, and "why": what people react to, from their comments')
    check(sum(bool(x.get("comments_read")) for x in seen) >= 3, 'breakout: read the comments of at least three hits ("comments_read": true): what do people argue about, pick or send')
    check(type(row.get("misses")) is int and row["misses"] >= 5, 'breakout: "misses" is how many videos of the same kinds went nowhere, at least five looked at. Hits alone say nothing about the odds')


def coverage(run, platform, data):
    rows = data["coverage"][platform]
    queries = []
    check(run.req.get("research_started"), "Put research_started in request.json, the time with offset when the search began")
    start = datetime.fromisoformat(run.req["research_started"])
    check(start.tzinfo is not None, "Research start needs timezone")
    for area in AREAS:
        if area == "indirect" and start < INDIRECT_SINCE and area not in rows and (not getattr(run, "root", None) or (run.root / "binding.json").is_file()):  # films already made from it stay valid; a new order that takes this scout over makes the missing hunt first
            continue
        check(isinstance(rows.get(area), dict), f'coverage has no "{area}" area (scouting.md, Search words)')
        row = rows[area]
        require(row, "access finding limits", area)
        check(row["status"] in ("observed", "no matches", "inaccessible"), "Record actual access")
        unique(row["queries"], 1 if row["status"] == "inaccessible" else 3, area + ": an area needs at least three different searches before it counts as searched, or as having no matches (scouting.md, Search words). Searches for " + area)
        queries.extend(row["queries"])
    unique(queries, 3, "Search terms across areas")
    if start >= BREAKOUTS_SINCE or rows.get("breakout"):  # a scout made before this hunt existed stays usable
        breakout(rows.get("breakout"))
    plan = data.get("search_plan") if isinstance(data.get("search_plan"), dict) else {}
    queries = [str(q) for q in queries + list((rows.get("breakout") or {}).get("queries") or [])]
    added = plan.get("added")
    check(text(plan.get("checked_by")) and isinstance(added, list) and (added or text(plan.get("said"))), 'Before searching, a fresh reader who knows only the brief checks the search words. Put "search_plan": {"checked_by": who, "added": [the searches they named], "said": what they answered} in fresh.json (scouting.md, Search words)')
    have = {norm(q) for q in queries}
    skipped = [str(q) for q in added if norm(str(q)) not in have]
    check(not skipped, "The fresh reader named these searches and they were never run: " + ", ".join(skipped) + ". Run them and list them in coverage, each in its area")
    return start


def closed(run, platform, source):
    """True when this platform could not be opened for the scout at all (no sign-in): what was watched elsewhere may then stand in, and the report says so."""
    rows = (run.load(source + ".json").get("coverage") or {}).get(platform)
    return isinstance(rows, dict) and bool(rows) and all(isinstance(r, dict) and r.get("status") == "inaccessible" for a, r in rows.items() if a != "breakout")


def trend(run, platform, source, code, row, start):
    require(row, "observed opening pacing voice payoff structure_basis", code)
    stamp = day(row["observed"])
    check(stamp <= datetime.now().astimezone().date(), "Future scout date")
    transfer = row["transfer"]
    require(transfer, "driver risk", code)
    area = transfer["area"]
    check(area in (*AREAS, "breakout"), "Missing search area")
    check(area != "breakout" or text(transfer.get("job")), code + ': a breakout is only of use when the brand can do a job in it. transfer.job: what they fight over, the goal, where the strength comes from, the secret or the proof. No job, no format')
    if start and start >= JUDGED_SINCE and source == "fresh":
        check(text(transfer.get("job")), code + ': transfer.job is missing: what this brand really does in this way of telling (the goal, what helps, where it turns, where the strength comes from, the secret, the proof). No job, no format')
    if start:
        looks = row.get("look") if isinstance(row.get("look"), list) else [row.get("look")]
        check(looks and all(x in LOOKS for x in looks) and len(set(looks)) == len(looks), code + ': say what the watched clips look like, "look": one of ' + ", ".join(LOOKS) + ', or a list of them when its clips differ (take it from the look line of the watched files, never from what this skill draws)')
    examples, seen, creators, watcher = [], set(), set(), []
    for e in row["examples"]:
        require(e, "url creator opening middle ending metric audio", code)
        uid = video(e["url"])[1] if source == "reference" or source == "fresh" and closed(run, platform, source) else url_id(platform, e["url"])
        check(e.get("viewed") is True and uid not in seen, "Require distinct inspected players")
        seen.add(uid)
        creators.add(norm(e["creator"]))
        if e.get("posted"):
            check(day(e["posted"]) <= stamp, "Publication later than observation")
        if start:
            seen_file = core.HOME / "state/watched" / (uid + ".json")
            if seen_file.is_file():
                doc = read(seen_file)  # what the watcher measured comes from its own file and wins over anything typed by hand
                watcher.append(str(doc.get("look") or ""))
                if positive(doc.get("seconds")):
                    marks = [(clock(x.get("start")), clock(x.get("end"))) for x in doc.get("scenes", []) if isinstance(x, dict)]
                    times = [t for a, b in marks for t in (a, b, (a + b) / 2 if None not in (a, b) else None) if t is not None]  # two pictures a second were seen: a scene's middle was looked at too
                    mine = sorted({round(min(max(t, 0), doc["seconds"]), 1) for t in times})
                    whole = bool(mine) and min(mine) <= doc["seconds"] * .25 and max(mine) >= doc["seconds"] * .75 and any(.25 < t / doc["seconds"] < .75 for t in mine)
                    typed = positive(e.get("seconds")) and isinstance(e.get("samples"), list) and text(e.get("observed_at"))
                    if whole or not typed:  # a file that covers the clip wins over anything typed by hand; typed numbers only stand where the file holds less
                        e.update(seconds=doc["seconds"], samples=mine, observed_at=datetime.fromtimestamp(seen_file.stat().st_mtime).astimezone().isoformat(timespec="seconds"))
            require(e, "access metric_type", code)
            check(isinstance(e.get("samples"), list) and text(e.get("observed_at")), code + ": " + str(e["url"]) + " was never watched. Watch it: python -B -X utf8 adapters/watch.py URL (the scout then takes seconds, samples and observed_at from the watched file)")
            when = datetime.fromisoformat(e["observed_at"])
            check(when.tzinfo and when <= datetime.now(timezone.utc), code + ": observed_at needs a time zone and cannot lie in the future")
            age = (datetime.now(timezone.utc) - when).days  # a clip watched in the last 30 days counts, also by an earlier run: nothing is watched twice
            check(age <= RECENT, code + ": " + str(e["url"]) + f" was watched {age} days ago. A scout rests on clips of the last {RECENT} days: watch it again, python -B -X utf8 adapters/watch.py --again URL")
            check(0 <= (stamp - when.astimezone(start.tzinfo).date()).days <= RECENT or abs((when.astimezone(start.tzinfo).date() - stamp).days) <= 1, code + ': "observed" is the day the format was looked at, not before its clips were watched')
            samples = e["samples"]
            check(positive(e.get("seconds")) and len(samples) >= 3 and
                  all(type(t) in (int, float) and 0 <= t <= e["seconds"] for t in samples) and
                  min(samples) <= e["seconds"] * .25 and max(samples) >= e["seconds"] * .75 and
                  any(.25 < t/e["seconds"] < .75 for t in samples), code + ": samples (the seconds at which the clip was looked at) must reach its opening, middle and ending. Watch the clip with adapters/watch.py and leave seconds, samples and observed_at out: the scout takes them from the watched file")
        if e.get("seconds") is not None:
            check(positive(e["seconds"]), "Invalid runtime")
        examples.append({k: e.get(k) for k in ("url", "creator", "posted", "metric", "metric_type", "seconds",
                          "opening", "middle", "ending", "audio", "access", "observed_at", "samples")} | (H.numbers(e, check, f"{code}, {e['creator']}") if H.begun(run) else {}))
    check(examples, "No inspected evidence")
    if start and any(watcher):  # the label must be what the watcher of the clips wrote down, never what the scout hoped for
        for label in [x for x in looks if x in SAID]:
            check(any(re.search(SAID[label], w, re.I) for w in watcher), code + f': the look is given as "{label}", but none of its watched clips was described that way. Their watchers wrote: '
                  + " | ".join(w[:110] for w in watcher if w)[:420] + ". Take the look from those lines")
    named = dict(name=row["name"]) if text(row.get("name")) else {}
    named.update(look=row["look"]) if start else None
    named.update(rides_on=row["rides_on"]) if source == "saved" and H.ride(row) else None  # from a shelf card that lives from a date
    return dict(named, id=code, area=area, source=source, observed=row["observed"], examples=examples,
                confidence=("single creator hypothesis" if len(creators) < 2 else "multiple creators, assess comparability") + ("" if any(e.get("posted") and 0 <= (stamp - day(e["posted"])).days <= 90 for e in row["examples"]) else ", none of its clips is known to be from the last 90 days"),
                observation_limit=row["structure_basis"], risk=transfer["risk"], appeal=transfer["driver"],
                proposed=dict(hook=row["opening"], progression=row["pacing"], voice=row["voice"], payoff=row["payoff"]))


@lru_cache(maxsize=1)
def collect(run):
    report = {}
    for platform in run.req["platforms"]:
        sources = {s for slot in run.slots.values() if slot["platform"] == platform for s in slot["source"].split("+")}
        view = report[platform] = {}
        for src in sorted(sources):
            data = run.load(src + ".json")
            check(data["brand"] == run.req["brand"], "Source brand mismatch")
            if src == "campaign":
                check(data["campaign"] == run.req["campaign"], "Incorrect campaign snapshot")
                rows = data["platforms"][platform]
                for code, row in rows.items():
                    require(row, "source cohort result limit hook progression payoff voice", code)
                    check(row.get("settled") is True and row.get("seconds") and all(map(positive, row["seconds"])),
                          "Campaign direction requires settled results with observed timing")
                view[src] = dict(formats=rows)
                continue
            start = coverage(run, platform, data) if src == "fresh" else None
            formats = {}
            for code, row in data["formats"].get(platform, {}).items():
                value = trend(run, platform, src, code, row, start)
                if start:
                    area = data["coverage"][platform][value["area"]]
                    check(area["status"] == "observed" and row["transfer"]["query"] in area["queries"],
                          "Evidence is outside the recorded search")
                formats[code] = value
            hunts = data.get("coverage", {}).get(platform, "Saved coverage unavailable")
            if src == "fresh" and H.begun(run):
                for x in (hunts.get("breakout") or {}).get("seen") or []:
                    if isinstance(x, dict): H.numbers(x, check, f"breakout, {x.get('url')}")
                H.handed_on(hunts, formats, platform, check)
            else:
                hunts = H.without_new(hunts)
            view[src] = dict(formats=formats, coverage=hunts)
    return report


def report(run):
    data = collect(run)
    marker = digest(data)
    if not (run.root / "binding.json").exists():
        scout_sources(run)
        write_json(run.root / "observations.json", data, replace=True)
    stable(run.root / "observations.json", data)
    page = run.root / "scout.html"
    body = ['<!doctype html><meta charset="utf-8"><title>Scout evidence</title>',
            '<style>body{font:16px/1.5 system-ui;margin:3em auto;max-width:62em;padding:0 1em;color:#16302c}article{border-top:1px solid #bdcec7}h2,a{color:#166854}small{color:#455663}p{overflow-wrap:anywhere}</style>',
            "<h1>"+escape(run.req["brand"])+" | Scout evidence</h1>"]
    for platform, srcs in data.items():
        for name, src in srcs.items():
            body.append(f"<h2>{platform.title()} / {name}</h2>")
            for row in src.get("coverage", {}).values() if isinstance(src.get("coverage"), dict) else []:
                body.append("<p>"+escape(row["finding"]+" · "+row["limits"])+"</p>")
            for code, row in src["formats"].items():
                body.append("<article><h3>"+escape(code)+"</h3>")
                if name == "campaign":
                    body.append("<p>"+escape(" · ".join(str(row[k]) for k in ("source","cohort","result","seconds","limit")))+"</p>")
                else:
                    body.append("<small>"+escape(" · ".join([row["observed"],row["area"],row["confidence"]]))+"</small>")
                    for e in row["examples"]:
                        info = " · ".join(str(e[k] if e[k] is not None else "unmeasured") for k in ("creator","posted","metric","seconds"))
                        body.append('<p><a href="'+escape(e["url"])+'">'+escape(info)+'</a><br>'+
                                    escape(" → ".join(e[k] for k in ("opening","middle","ending")))+"<br>"+escape(e["audio"])+"</p>")
                    body.append("<p><b>Interpretation</b> "+escape(row["appeal"])+"</p><p>"+
                                escape(row["observation_limit"]+" "+row["risk"])+"</p>")
                body.append("</article>")
    page.write_text("\n".join(body), encoding="utf-8")
    return dict(report=str(page), evidence_id=marker,
                formats={p:{k:list(v["formats"]) for k,v in src.items()} for p,src in data.items()})


def direction(run, key, observed):
    meta = run.slots[key]
    pl, mode = meta["platform"], meta["source"]
    choice = run.load("choices.json")["slots"][key]
    require(choice, "hook progression voice payoff audience_question reason style timing_basis", key)
    check(positive(choice["seconds"]), "Choose a measured or explained runtime")
    if meta.get("style"):
        check(choice["style"] == meta["style"], "Explicit style was lost")
    check(choice["by"] in ("user","delegated") and text(choice["authority"]), "Missing selection authority")
    refs, lengths, proof, contributions = [], [], [], {}
    for src in mode.split("+"):
        selected = observed[pl][src]["formats"][choice[src]]
        proof.append(selected)
        if src == "campaign":
            refs.append(selected["source"])
            lengths.extend(selected["seconds"])
        else:
            for e in selected["examples"]:
                check(positive(e.get("seconds")), "Recover missing seconds before selection")
                lengths.append(e["seconds"])
                refs.append(f'{e["url"]} {e["seconds"]}s {e["metric"]}')
        contributions[src] = choice["contributions"][src]
        check(text(contributions[src]), "Explain the source contribution")
    if "+" in mode:
        require(choice, "tradeoff priority", key)
        check(choice["priority"] in contributions, "Name the priority in this blend")
        refs = refs[1:]
    facts = choice["facts"]
    unique(facts,1,"Transfer evidence")
    check(set(facts) <= run.b["facts"].keys(), "Unsupported proposed transfer")
    check(run.b["category"]!="game" or any(run.b["facts"][f].get("move") for f in facts),
          "Choose at least one fact that records a move. A feature name cannot carry a game story")
    if choice["by"]=="delegated" and "campaign" not in mode and len(facts)==1:
        if any(k not in facts and f.get("verified") and f.get("permitted") for k,f in run.b["facts"].items()):
            check(text(choice.get("focus_reason")), "Keep multiple relevant facts open or explain the single focus in focus_reason")
    recipe = " / ".join(choice[k] for k in ("hook","progression","voice","payoff"))
    slot = dict(id=key, brand=run.b["brand"], campaign=run.req["campaign"], platform=pl, source_mode=mode,
                evidence=refs, recipe=recipe, method=run.req["method"], observed_seconds=lengths,
                direction=choice, source_id=digest(proof), policy=run.policy)
    if run.ranked(key):
        slot["script_review"]="ranked"
    if run.combined():
        slot["critique_mode"]="combined"
    if "campaign" in mode:
        slot["campaign_source"] = proof[0]["source"]
    if meta.get("pair"):
        pair = meta["pair"]
        pool = run.load("choices.json")["pairs"][pair]
        check(isinstance(pool,dict) and len(pool)>=4, "Assign shared premise alternatives before platform adaptation")
        for pid in pool:
            identifier(pid)
        unique(list(pool.values()),4,"Shared premises")
        slot.update(pair=pair, premises=pool)
    return slot


STRONG = 3  # separate creators
RECENT = 30  # days a trend stays worth an answer


def scout_sources(run):
    """Before anything is reported or bound: a brand's own results may not choose a format alone."""
    for key, row in run.slots.items():
        check(row["source"] != "campaign" or text(run.req.get("campaign_only")),
              key + ": campaign results alone cannot choose the format. In request.json give the slot saved, fresh, campaign+saved or campaign+fresh, "
              "or put the user's own words asking for it in campaign_only")


STUDY = "goal engine why_a_child_follows best_moment ending must_not_be_dropped voice music look"


def watched(ident):
    """What a reader saw in this video, on this computer or shipped with a format in formats/. Empty when nobody watched it."""
    path = core.HOME / "state/watched" / (ident + ".json")
    if path.is_file():
        doc = read(path)
        if str(doc.get("rounds")).strip().isdigit():  # a watcher that wrote "2" has counted (a clip was refused as unwatched over this, 24 Dec 2026)
            doc["rounds"] = int(doc["rounds"])
        return doc
    for card in sorted((core.HOME / "formats").glob("*.json")):
        doc = read(card)["watched"].get(ident)
        if doc:
            return doc
    return {}


def complete(doc):
    return bool(doc.get("scenes") and doc.get("speech") and type(doc.get("rounds")) is int and all(text(doc.get(k)) for k in STUDY.split()))


def studied(run, raw):
    """At binding: a scouted format is used only after its clips were really watched. Returns how each one works, for the writers."""
    choices, out = run.load("choices.json")["slots"], {}
    for key, row in run.slots.items():
        for src in row["source"].split("+"):
            if src == "campaign":
                continue
            clips = raw[row["platform"]][src]["formats"][choices[key][src]]["examples"]
            seen, missing = [], []
            for e in clips:
                doc = watched(video(e["url"])[1])
                if complete(doc):
                    seen.append(dict({k: doc[k] for k in STUDY.split()}, rounds=doc["rounds"], url=e["url"], seconds=doc["seconds"],
                                     scenes=[" | ".join(str(s.get(k) or "") for k in ("start", "picture", "spoken")) for s in doc["scenes"]]))
                else:
                    missing.append(e["url"])
            check(len(seen) >= min(2, len(clips)), f"{key}: watch this format before using it, picture and words. "
                  "Run python -B -X utf8 adapters/watch.py " + " ".join(missing[:2 - len(seen)]))
            out.setdefault(key, {})[src] = seen[:3]
    return out


def format_name(row):
    return row.get("name") or row["proposed"]["hook"]


def strong_formats(run, raw):
    """Remember what worked for several separate creators, then list every recent one by platform. Local, never committed."""
    from ledger import exclusive
    path = run.root.parents[1] / "state/formats" / (digest(norm(run.req["brand"]))[:16] + ".json")
    today = datetime.now().astimezone().date()
    with exclusive(path.with_suffix(".lock")):
        try:
            shelf = read(path) if path.is_file() else dict(brand=run.req["brand"], formats={})
            for platform, sources in raw.items():
                known = shelf["formats"].setdefault(platform, {})
                for r in [r for src, view in sources.items() if src not in ("campaign", "reference") for r in view["formats"].values()]:
                    key, makers = norm(format_name(r)), {norm(e["creator"]) for e in r["examples"]}
                    twin = next((k for k, v in known.items() if k != key and len(set(v.get("links", [])) & {e["url"] for e in r["examples"]}) >= 2), None)
                    if twin:  # two of its clips are another name's clips: the same format, kept under the key and the name it already has
                        key, r = twin, dict(r, name=known[twin]["name"])
                    if len(makers) >= STRONG and (key not in known or day(r["observed"]) >= day(known[key]["seen"])):
                        known[key] = dict(name=format_name(r), creators=len(makers), seen=r["observed"],
                                          seconds=[e["seconds"] for e in r["examples"]], links=[e["url"] for e in r["examples"]])
            recent = {p: {k: v for k, v in shelf["formats"][p].items() if (today - day(v["seen"])).days <= RECENT} for p in raw}
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"The remembered formats cannot be read ({error}). Repair or move away {path}") from error
        write_json(path, shelf, replace=True)
    return recent


def passed_over(run, raw):
    """At binding: every strong recent format is really used by a slot, or choices.json says why not."""
    choices, out = run.load("choices.json"), {}
    for platform, known in strong_formats(run, raw).items():
        if set(raw[platform]) == {"reference"} or run.req.get("order", {}).get("part"):
            continue  # the user named the format, nothing was passed over in silence
        used = {norm(format_name(raw[platform][src]["formats"][choices["slots"][k][src]]))
                for k, row in run.slots.items() if row["platform"] == platform for src in row["source"].split("+") if src != "campaign"}
        told = {norm(k): v for k, v in choices.get("passed_over", {}).get(platform, {}).items()}
        silent = [v["name"] for k, v in known.items() if k not in used and not text(told.get(k))]
        check(not silent, "Strong formats no slot uses on " + platform + ": " + "; ".join(silent)
              + ". Use them, or give each a reason in choices.json under passed_over." + platform)
        left = {v["name"]: told[k] for k, v in known.items() if k not in used}
        if left:
            out[platform] = left
    return out


@lru_cache(maxsize=1)
def recommend(run):
    """Keep editorial rankings transparent and separate from the measured observations."""
    raw=collect(run)
    check(digest(raw)==digest(run.load("observations.json")), "Observations changed since report")
    rec=run.load("recommendations.json")
    check(rec["evidence_id"]==digest(raw),"The scout has new evidence. Write recommendations.json again for all formats, with evidence_id "+digest(raw))
    results={}
    for platform, sources in raw.items():
        results[platform]={}
        for src, view in sources.items():
            proposals=rec["platforms"][platform][src]
            check(set(proposals)==set(view["formats"]), "Explain recommended and rejected formats")
            ordered=[]
            for code, row in proposals.items():
                require(row,"reason",code)
                if row["status"]=="skip":
                    continue
                require(row,"transfer payoff risk subject",code)
                check(row["status"]=="recommend" and type(row["rank"]) is int and row["rank"]>0,
                      "Rank a supported recommendation or skip with a reason")
                evidence=view["formats"][code]
                times=evidence["seconds"] if src=="campaign" else [e["seconds"] for e in evidence["examples"]]
                ordered.append(dict(format=code,observed_seconds=times,look=evidence.get("look"),speaks=(evidence.get("proposed") or evidence).get("voice"),
                                 **({"rides_on":H.ride(row,evidence)} if H.ride(row,evidence) else {}),support=evidence.get("confidence",evidence.get("cohort")),recommendation=row))
            check(len({x["recommendation"]["rank"] for x in ordered})==len(ordered),"Resolve tied suggestions")
            late = not (run.root / "binding.json").is_file()  # films that are bound keep the order they were chosen from
            results[platform][src]=sorted(ordered,key=lambda r:(bool(late and H.passed(r)), r["recommendation"]["rank"]))
    seen=sorted({x for sources in results.values() for rows in sources.values() for r in rows if r.get("look") for x in (r["look"] if isinstance(r["look"], list) else [r["look"]]) if x != "mixed"})
    return dict(platforms=results,recommendation_id=digest(rec),looks_seen_working=seen, **({"notes": H.notes(run, raw, results)} if H.begun(run) else {}),
                **({"looks_and_cost": look_ways.said(run, results)} if not (run.root / "binding.json").is_file() else {}))
