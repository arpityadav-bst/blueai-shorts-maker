"""The order: what the person asked for, the choices they really have, the plan they agreed to. Local files only.

runs/NAME/order.json holds the person's words and answers. `shorts.py order NAME` says the one next thing:
ASK (questions with options), NEED (a fact or a watched clip), PLAN (show it, get a yes), GO, PICK (formats), PARTS (progress).
Nothing starts before the yes, and `followed` keeps the run to it.
"""
import re
import shutil
import face, first_set
from datetime import datetime
from textwrap import shorten
import core
from core import *
from links import video
from scout import complete, watched
from wishes import *

REQUIRED = True


def row(name, clips, observed, area="direct", query="chosen by name"):
    """A scouted format written from what the readers saw."""
    docs = [(c, watched(video(c["url"])[1])) for c in clips]
    d = docs[0][1]
    def shot(doc, at):
        s = doc["scenes"]
        return s[int((len(s) - 1) * at)]["picture"]
    return dict(name=name, observed=observed, opening=shot(d, 0), pacing=d["engine"], payoff=d["best_moment"], voice=d["voice"],
        structure_basis=f"{len(docs)} clip(s) watched in full. They show how this format works, not that it always wins.",
        transfer=dict(area=area, query=query, driver=d["why_a_child_follows"], risk="Copying its title, characters or words instead of how it works"),
        examples=[dict(url=c["url"], creator=c.get("creator") or "not recorded", posted=c.get("posted"), metric=f"{c['views']} views" if c.get("views") else "views not recorded",
            seconds=doc["seconds"], viewed=True, opening=shot(doc, 0), middle=shot(doc, .5), ending=doc["ending"], audio=doc["music"]) for c, doc in docs])


def write_sources(o, h, folder, slots, anew):
    """The parts of the evidence that need no typing. Returns what still needs a person or a reader."""
    used, missing = {s for rows in slots.values() for x in rows for s in x.split("+")}, []
    if "reference" in used:
        links = [r["link"] for r in o["references"] if r.get("link")]
        blind = [u for u in links if not complete(watched(video(u)[1]))]
        if blind:
            missing.append("Watch the reference first: python -B -X utf8 adapters/watch.py " + " ".join(blind))
        elif anew or not (folder / "reference.json").is_file():
            rows = {}
            for i, u in enumerate(links, 1):
                card = next((f for f in h["ready"] if u in [video(c["url"])[2] for c in f["watched"]]), None)
                rows[f"ref-{i}"] = row(card["name"], card["watched"], card["seen"]) if card else \
                    row(f"Like your reference {i}", [dict(url=u)], watched(video(u)[1])["watched"])
            write_json(folder / "reference.json", dict(brand=o["brand"], formats={p: rows for p in o["videos"]}), replace=True)
    if "saved" in used and (anew or not (folder / "saved.json").is_file()):
        made = {p: {slug(f["name"])[:60]: dict(row(f["name"], f["watched"], f["seen"]), **({"rides_on": f["rides_on"]} if f.get("rides_on") else {})) for f in h["ready"] if f["platform"] == p} for p in o["videos"]}
        write_json(folder / "saved.json", dict(brand=o["brand"], formats=made), replace=True)
    own = folder / "campaign.json"
    if "campaign" in used and not own.is_file():
        mine = o.get("results") or {}
        if not mine and h["results"]:
            write_json(own, read(h["results"]), replace=True)  # the plan named this file and the user said yes
        else:
            read_it = f"Read {mine['youtube']} with python -B -X utf8 adapters/channel_results.py {mine['youtube']}. " if (mine.get("youtube") or "").startswith("https://") else ""
            missing.append(f"Past results are part of this plan. {read_it}Group the videos by format and write campaign.json with campaign \"{o.get('campaign') or folder.name}\", "
                           "see references/scouting.md under Campaign. Never invent a number")
    if "fresh" in used and not (folder / "fresh.json").is_file():
        missing.append("Scout now and write fresh.json, see references/scouting.md under Fresh")
    if not (folder / "brief.json").is_file():
        missing.append("Write brief.json with 15 sourced facts, see references/scouting.md" + (f". Start from the checked one in {h['before'][0][0]} if the product is the same" if h["before"] else ""))
    return missing


def history(o, h, folder):
    """Pitches already used for this brand on this computer, so no idea comes back."""
    path, seen = folder / "used-ideas.md", []
    if path.is_file():
        seen = [x.strip() for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    for run, _ in h["before"]:
        chosen = run / ".work/selected.json"
        if chosen.is_file():
            seen += [norm(x["pitch"]) for x in read(chosen).values() if isinstance(x, dict) and text(x.get("pitch"))]
    if seen:
        path.write_text("\n".join(dict.fromkeys(seen)) + "\n", encoding="utf-8")
    return bool(seen)


def request(o, h, folder, slots, plan, stage, **more):
    old = read(folder / "request.json") if (folder / "request.json").is_file() else {}
    paired = o.get("same_story") is True
    styles = [r["style"] for r in o["references"] if not r.get("link")]
    def slot(source, i):
        return dict(source=source, **({"pair": f"p{i:02}"} if paired else {}), **({"style": styles[0]} if len(styles) == 1 else {}))
    results = folder / "campaign.json"
    new = dict(brand=o["brand"], campaign=o.get("campaign") or (read(results)["campaign"] if results.is_file() else folder.name), mode="private", stage=stage,
        method="local-with-critiques", platforms={p: [slot(s, i) for i, s in enumerate(rows, 1)] for p, rows in slots.items()},
        group_size=5, allow_local_media=stage == "production", order=dict(plan=plan, scripts=o.get("scripts") or "show", **({"end_card": "yes"} if o.get("end_card") == "yes" else {}), **({"shape": o["shape"]} if o.get("shape") else {}), **more))
    if any(s == "campaign" for rows in slots.values() for s in rows):
        new["campaign_only"] = o["agreed"]["words"]
    if sum(map(len, slots.values())) > o["formats"] or more:
        new["format_series"] = True
    if any("fresh" in s for rows in slots.values() for s in rows):
        new["research_started"] = old.get("research_started") or datetime.now().astimezone().isoformat(timespec="seconds")
        if o.get("scout_from") and not more:
            new["research_started"] = read(core.HOME / "runs" / core.identifier(str(o["scout_from"])) / "request.json")["research_started"]
    if not history(o, h, folder):
        new["history_gap"] = f"No earlier {o['brand']} film is recorded on this computer"
    if covers(o, "formats"):
        new["delegate_picks"] = o["decide"]
    keep = {k: v for k, v in old.items() if k not in new and k not in ("campaign_only", "format_series", "history_gap", "delegate_picks", "research_started")}
    write_json(folder / "request.json", dict(keep, **new), replace=True)


def borrow(o, folder):
    """A second order for the same brand takes over a scout of the last 30 days, with its brief, its advice and its pictures: nothing is searched or watched twice."""
    src = core.HOME / "runs" / core.identifier(str(o["scout_from"]))
    check("fresh" in str(o.get("formats_from", "")), "scout_from takes over a fresh scout: set formats_from to fresh, or take scout_from out")
    check((src / "fresh.json").is_file() and (src / "request.json").is_file(), f"scout_from: runs/{o['scout_from']} has no scout")
    theirs = read(src / "request.json")
    began = datetime.fromisoformat(theirs["research_started"])
    asked = read(src / "order.json") if (src / "order.json").is_file() else {}
    check(not (o.get("product") and asked.get("product")) or norm(o["product"]) == norm(asked["product"]), f"scout_from: that scout and its brief are for the product {asked.get('product')!r}, this order is for {o.get('product')!r}")
    check(theirs["brand"] == o["brand"] and (datetime.now().astimezone() - began).days < 30, f"scout_from: that scout is for {theirs['brand']} and began {began.date()}. Only a scout of the same brand from the last 30 days is taken over")
    for name in ("fresh.json", "recommendations.json", "brief.json", "brief-more.json", "batch.json", "trial.json"):  # batch.json: the look and the voice the user chose for this brand
        mine = read(folder / name) if name == "batch.json" and (folder / name).is_file() else {}  # the switches this run began with are no settings of the user's: the look and the voice still come over
        if (src / name).is_file() and (not (folder / name).exists() or set(mine) == {"build"}):
            shutil.copyfile(src / name, folder / name)
            if name == "batch.json":  # the look and the voice hold for the brand. A yes to money, the amount, how far that order went, that it was a test and what it switched on were for that order alone
                theirs_ = read(folder / name); tried = core.is_test(theirs_) or "purpose" in theirs_  # of a test only the look and the voice are the user's choice
                worn = str((theirs_.get("build") or {}).get("look3d") or "") if isinstance(theirs_.get("build"), dict) else ""  # the look of the three.js sheet the user picked is theirs like the words beside it: the other switches of that run are not
                kept = {k: v for k, v in theirs_.items() if (not tried or k in ("art_style", "art_style_by", "look", "grade", "way", "voice", "voice_yes", "speed", "speed_said")) and k not in ("cost_yes", "spend_limit_usd", "until", "max_jobs", "lanes", "purpose", "purpose_lifted", "build", "series_from", "bought_from", "maker")} | mine
                if worn and str(kept.get("art_style", "")).startswith("three.js, look "): kept["build"] = {**(kept.get("build") or {}), "look3d": worn}
                write_json(folder / name, kept, replace=True)
    if (src / "assets").is_dir() and not (folder / "assets").exists():
        shutil.copytree(src / "assets", folder / "assets")  # the pictures the brief names


def plan_id(raw):
    return digest({k: v for k, v in raw.items() if k not in ("agreed", "said")})[:12]


def brand_notes(brand):
    """What the owner has already said about this brand for every video (platforms, language, never-dos), from state/brand-notes/. Never asked again."""
    import re
    slug = re.sub("[^a-z0-9]+", "-", str(brand).lower()).strip("-")
    folder = core.HOME / "state/brand-notes"
    found = [p for p in sorted(folder.glob("*.md")) if p.stem == "_all" or slug and (slug == p.stem or slug.startswith(p.stem + "-"))] if folder.is_dir() else []  # _all.md holds for every brand; sunny.md also serves "Sunny Stays Goa"
    if not (folder / "_all.md").is_file():  # nobody wrote standing notes on this computer: what the skill's owner decided for every brand holds
        found = [p for p in (core.KIT / "references/owner-rules.md",) if p.is_file()] + found
    return "\n\n".join(filter(None, (p.read_text(encoding="utf-8-sig").strip() for p in found)))


def noted(brand, word):
    """What the standing notes settle for every order of a brand, as data. A notes file may hold one line `order: {...}` (platform, market, look,
    formats, formats_from, product, product_source, end_card) and one line `batch: {...}` (voice, voice_yes, speed, art_style, grade, and "build": {"look3d": ...} for a look of the three.js sheet): the answers the
    owner already gave, so they are never asked again. A brand's own file wins over _all.md."""
    import re
    found = {}
    for line in brand_notes(brand).splitlines():
        got = re.match(rf"\s*-?\s*`?{word}:\s*(.*?)`?\s*$", line)
        if got:
            try:
                row = json.loads(got[1])
                check(isinstance(row, dict), "not an object")
            except ValueError:
                raise ValueError(f"The standing notes hold a line '{word}: ...' that is not one JSON object and nothing else (no date or words after it): {line.strip()[:120]}")
            found.update(row)
    return found


def from_notes(raw):
    """The order with the noted answers filled into what the user left open. Returns it and the names of what came from the notes."""
    asked, took = dict(raw), []
    advice = core.HOME / "runs" / core.identifier(str(raw["scout_from"])) / "recommendations.json" if raw.get("scout_from") else None
    if advice and not raw.get("formats") and advice.is_file():  # a reused scout: as many formats as it recommends, nothing is scouted again for one more
        ranked = [len([1 for row in rows.values() if isinstance(row, dict) and row.get("status") == "recommend"]) for sources in read(advice).get("platforms", {}).values() for rows in sources.values()]
        if ranked and min(ranked) > 0:
            most = min(min(ranked), sum(n for n in (raw.get("videos") or {}).values() if isinstance(n, int)) or 1); asked["formats"] = most; took.append(f"formats ({most}, the reused scout recommends {min(ranked)})")
    for key, value in noted(raw.get("brand", ""), "order").items():
        v = asked.get("videos") or {}
        if key == "platform" and isinstance(value, str) and value in PLATFORMS and "any" in v:
            asked["videos"] = {value: v["any"]}; took.append("platform")
        elif key in ("market", "look", "formats_from", "product", "product_source", "end_card") and not asked.get(key):
            asked[key] = value; took.append(key)
        elif key == "formats" and not asked.get("formats") and type(value) is int:
            asked[key] = value; took.append(key)
    return asked, took


def order(name):
    """One look at the order, one next thing. Every answer carries the brand's standing notes, so they are in front of whoever reads it."""
    folder = core.HOME / "runs" / identifier(name); had = read(folder / "batch.json") if (folder / "batch.json").is_file() else {}
    out = look(name)
    if (folder / "order.json").is_file():
        took = from_notes(read(folder / "order.json"))[1]
        settings = noted(read(folder / "order.json").get("brand", ""), "batch")
        there = read(folder / "batch.json") if (folder / "batch.json").is_file() else {}
        lacking = {k: v for k, v in settings.items() if k not in there}
        if "art_style" in lacking and isinstance(settings.get("build"), dict) and settings["build"].get("look3d") and isinstance(there.get("build"), dict) and not there["build"].get("look3d"):
            lacking["build"] = {**there["build"], "look3d": settings["build"]["look3d"]}  # the look comes with its words, also into a run that already has its switches
        if lacking and not (folder / "binding.json").exists():  # the voice and the look the owner already chose for this brand: added, never written over
            write_json(folder / "batch.json", {**there, **lacking}, replace=True)
        new = [k for k in settings if k not in had]
        if new and not (folder / "binding.json").exists(): took.append("batch.json (" + ", ".join(new) + ")")
        only = noted(read(folder / "order.json").get("brand", ""), "order").get("platform")
        if only and out.get("state") == "ASK":  # no number yet: the question may only offer the platform the notes allow
            out = dict(out, only_platform=f"The standing notes say {only} only. Ask how many, never where, and write the answer as videos: {{\"{only}\": N}}")
        if isinstance(out.get("plan"), list) and str(settings.get("voice", "")).startswith("fal:"):  # the plan never calls a bought voice free
            out = dict(out, plan=[x.replace("The voice is the free one.", f"The voice is a bought one, {settings['voice'].split(':')[-1]} through fal.ai, as your notes say: about 10 US cents a film, and the report says what it cost.") for x in out["plan"]])
        reused = read(folder / "order.json").get("scout_from")
        if reused and isinstance(out.get("plan"), list):  # the plan never promises a new search when it takes over an earlier scout
            out = dict(out, plan=[x for x in (y.replace("Formats come from a fresh scout.", f"Formats come from the scout already made for this brand (run {reused}): nothing is searched or watched again.") for y in out["plan"]) if x != "The scout opens public pages in a browser."])
        if took:
            out = dict(out, from_notes="Taken from the standing notes, not asked: " + ", ".join(took) + ". Say so to the user in one line")
        wanted = read(folder / "order.json")
        if out.get("state") in ("PLAN", "GO") and wanted.get("stop") == "films" and isinstance(wanted.get("videos"), dict):
            import batch_pace
            needs = batch_pace.estimate(core.HOME, wanted.get("brand", ""), sum(n for n in wanted["videos"].values() if type(n) is int))
            if needs: out = dict(out, this_order_needs=needs)
        cfg = read(folder / "batch.json") if (folder / "batch.json").is_file() else {}
        out = first_set.told(tidy(from_notes(wanted)[0], have(wanted, name)), cfg, face.told(wanted.get("brand", ""), cfg, out)) if out.get("state") in ("GO", "PARTS") else face.told(wanted.get("brand", ""), cfg, out)
    notes = brand_notes(read(folder / "order.json").get("brand", "")) if (folder / "order.json").is_file() else ""
    private = core.HOME / "state/for-the-session.md"  # the owner's own words to whoever runs an order. Nothing else reads this file: a writer would take it for a wish about films
    if private.is_file(): out = dict(out, for_the_session=private.read_text(encoding="utf-8"))
    return dict(out, standing=notes, mind="These standing notes hold for every video of this brand. Follow them, never ask what they already answer, and tell the user at once when the order goes against one") if notes else out


def look(name):
    folder = core.HOME / "runs" / identifier(name)
    check((folder / "order.json").is_file(), f"Write runs/{name}/order.json first, copy references/examples/order.json and keep only what the user said")
    raw = read(folder / "order.json")
    require(raw, "brand said", "order.json")
    plan, mark = plan_id(raw), folder / ".work/agreed.json"
    frozen = read(mark) if mark.is_file() else None
    split_up = (folder / "parts.json").exists()
    h = have(raw, name)
    if frozen and frozen["plan"] == plan:
        o, slots = frozen["order"], frozen["slots"]
    else:
        check(not (folder / "binding.json").exists(), "This run already started on the agreed plan. Put order.json back, or start a new run for the new wish")
        if split_up and frozen and not raw.get("end_card"):  # an order whose parts already started keeps what it had: it is not asked about an end card now
            raw = dict(raw, end_card=frozen["order"].get("end_card") or "no")
        found = settled(raw, h, plan)
        if "state" in found:
            return found
        o, slots = found["order"], found["slots"]
        check(not split_up or fixed(o) == fixed(frozen["order"]), "The parts already started. More films or formats can be added, the brand, product, market, stop, the script rule and the end card cannot change")
    big = sum(o["videos"].values()) > ONE_RUN
    if (folder / "binding.json").exists():
        return dict(state="GO", next=[step(o) + " " + name])
    if o.get("scout_from"):
        borrow(o, folder)  # before anything is asked for: its scout and brief are this run's own
    if not (folder / "request.json").is_file():
        card = folder / "batch.json"; there = read(card) if card.is_file() else {}; notes = noted(o.get("brand", ""), "batch"); said = {k: v for k, v in notes.items() if k not in there or k == "build" and v == there[k]}
        if isinstance(said.get("build"), dict): said["build"] = {**read(core.NEW_RUNS), **said["build"]}  # a brand's own switch stands beside the ones every new run gets, never in their place
        if said: write_json(card, {**there, **said}, replace=True)  # what the brand's notes settle comes before the switches of today, or a look named there would be lost
        core.new_run(folder)  # after the borrowed settings: a new run starts with the switches of today
    # new counts keep the evidence, only another source or reference needs new files
    missing = write_sources(o, h, folder, slots, not frozen or any(frozen["order"].get(k) != o.get(k) for k in ("formats_from", "references", "results", "split", "videos") if k != "videos" or not big))
    request(o, h, folder, slots, plan, "scout" if big else STOPS[o["stop"]])
    write_json(mark, dict(plan=plan, order=o, slots=slots), replace=True)
    if big and o["stop"] != "scout" and not missing:
        if (folder / "formats.json").is_file():
            return parts(name, o, h, folder)
        if (folder / "recommendations.json").is_file():
            return pick(name, o)
    then = f", until the scout is DONE, then order {name}" if big and o["stop"] != "scout" else ""
    return dict(state="GO", plan=lines(o, h, slots), **({"tell": "The user left the choices to you: show this plan, say they can change it, and go on without waiting"} if covers(o, "all") else {}), needs=missing, next=[f"advance {name}" + then])


def settled(raw, h, plan):
    """From the person's words to a plan they said yes to, or the next thing to ask."""
    o = tidy(json.loads(json.dumps(from_notes(raw)[0])), h)
    if text(o.get("decide")):
        rows = o.get("decide_covers")
        check(isinstance(rows, list) and rows and set(map(str, rows)) <= set(COVERS), f'The user left something to you: write beside "decide" what their words cover, "decide_covers": a list from {", ".join(COVERS)}. '
              '"You decide" about everything is ["all"], "choose yourself if they need a voice" is ["voice"]. Only what they said, never more: the rest is asked')
        o = settle(o, h)
    open_ = questions(o, h)
    if open_:
        return dict(state="ASK", have=told(h, o), questions=open_, then="Ask all of these now, in one go (four at a time if your question tool takes no more), as they are. The user may also answer in their own words. "
                    "Write each answer into its field of order.json, for a style into means, then run order again")
    needs = []
    if text(o.get("product")) and VAGUE.search(o["product"]) and not text(o.get("product_source")):
        needs.append(f"'{o['product']}' is not a name. Look on {o['brand']}'s own site for {o.get('market') or 'the market'}, "
                     "or a news page when that shows nothing, write the exact name in product and the page in product_source. If the user meant it as the name, put user in product_source")
    for r in o["references"]:
        todo = dict(find="Show the user three real videos in that style, with links. Put the one they choose in link and remove means",
                    link="Wait for the user's link, put it in link and remove means", describe="Write in means, in one line, what you take this style to be")
        if not r.get("link") and r.get("means") in todo:
            needs.append(f"Style '{r['style']}': " + todo[r["means"]])
    if "campaign" in o["formats_from"] and not o.get("results") and not h["results"]:
        needs.append("Ask the user where their results are. For YouTube a channel link is enough, you read the public numbers yourself. For Instagram they paste titles and views, "
                     "or give any file or screenshot. Write it into results. If they have none, take past results out of formats_from")
    if needs:
        return dict(state="NEED", have=told(h, o), needs=needs)
    o["stop"] = o.get("stop") or "films"
    total = sum(o["videos"].values())
    check(not o.get("split") or total <= ONE_RUN, f"split is for up to {ONE_RUN} films. A larger order shares its films out when the formats are picked")
    slots, big = shape(o, h)
    low, high = bounds(o, h, slots, big)
    o["formats"] = o.get("formats") or suggested(o, h)
    check(low <= o["formats"] <= high, f"This plan can hold {low} to {high} formats, order.json says {o['formats']}. Each platform and each source needs its own, "
          "and a format comes from the scout, the watched ones or the reference. Tell the user and change formats, videos or formats_from")
    check(not o.get("same_story") or len(o["videos"]) == 2 and len(set(o["videos"].values())) == 1 and not big,
          f"One story for both platforms needs equal counts and at most {ONE_RUN} films")
    yes = o.get("agreed") or (dict(plan=plan, words=o["decide"]) if covers(o, "all") else {})
    if yes.get("plan") != plan or not text(yes.get("words")):
        return dict(state="PLAN", plan=lines(o, h, slots), have=told(h, o), can_change=changes(o), plan_id=plan,
                    then='Show the plan and what can change. On a clear yes write "agreed": {"plan": "' + plan + '", "words": "the exact words"} and run order again. '
                    "A change goes into its field and gives a new plan")
    return dict(order=dict(o, agreed=yes), slots=slots)


def fixed(o):
    """What a started large order can never change. More films or formats may still be added."""
    return dict(brand=o["brand"], product=o.get("product"), market=o.get("market"), stop=o["stop"], scripts=o.get("scripts") or "show", end_card=o.get("end_card") or "no")


def title(folder, platform, source, code):
    """The name a person would use for this format."""
    if source == "campaign":
        return code
    one = read(folder / (source + ".json"))["formats"][platform][code]
    return one.get("name") or code


def standing(picks):
    return [p for p in picks if not text(p.get("skip"))]


def pick(name, o, chosen=()):
    from scout import recommend, report
    run = Run(name)
    seen, advice = report(run), recommend(run)
    import trial
    if not chosen and trial.needed(run, advice):
        return dict(state="TRIAL", next=f"trial {name}", then=trial.ask_for(run) + f". Then run order {name} again: it offers the formats in that order")
    have_ = {(p["platform"], p["source"], p["format"]) for p in chosen}
    before = read(run.root / "formats.json")["evidence_id"] == seen["evidence_id"] if chosen else False
    offer = []
    for p, rows in advice["platforms"].items():
        for s, ranked in rows.items():
            for x in trial.ranked(run, advice, p, s, ranked):
                if (p, s, x["format"]) not in have_:
                    one = read(run.root / (s + ".json"))["platforms" if s == "campaign" else "formats"][p][x["format"]]
                    offer.append(dict(platform=p, source=s, format=x["format"], name=title(run.root, p, s, x["format"]), why=trial.why(run, p, x["format"]) or x["recommendation"]["reason"], seconds=x["observed_seconds"],
                                      watch=[e["url"] for e in one.get("examples", [])][:2], **({"note": "not chosen last time"} if before else {})))
    going = standing(chosen)
    left = {p: n - sum(c["videos"] for c in going if c["platform"] == p) for p, n in o["videos"].items()}
    left = {p: n for p, n in left.items() if n > 0}
    want = o["formats"] - len(going)
    share = split(want, left) if want >= len(left) and left else {}
    short = [f"{NAMES[p]}: {sum(x['platform'] == p for x in offer)} good formats to choose from, {n} wanted" for p, n in share.items() if sum(x["platform"] == p for x in offer) < n]
    more = f"Scout more: add new formats to the scout file, run advance {name}, write recommendations.json again for all formats, then order {name}"
    out = dict(films_left=left, suggested_split={p: list(split(left[p], {i: 1 for i in range(n)}).values()) for p, n in share.items() if n <= left[p]})
    if chosen:
        ways = ["a new format: add its pick after the ones in formats.json and set evidence_id there to " + seen["evidence_id"] if offer else "a new format. None is left from the last scout. " + more,
                "more films of a format already chosen: raise videos in its pick", "fewer films: lower videos and formats in order.json"]
        return dict(out, state="PICK", formats=offer, page=seen["report"], tell="These films have no format yet: " + ", ".join(many(n, p) for p, n in left.items()) + ". Ask the user which way", ways=ways)
    how = "Take them in the order shown, as many as agreed, and tell the user which and why, with their links. Ask only if the user said they want to pick themselves. "
    return dict(out, state="PICK", formats=offer, page=seen["report"], **({"short": short + ["Tell the user. " + more + ". Or lower formats in order.json and make more films of each"]} if short else {}),
        then="Before the parts are made: the art style and the voice are settled and written into batch.json (SKILL.md, steps 2b and 2c), every part copies it. " + how + 'Write formats.json: {"evidence_id": "' + seen["evidence_id"] + '", "words": "the exact words", "picks": [{"platform", "source", "format", "videos"}]}, then run order again')


def started(run):
    return (core.HOME / "runs" / run / "binding.json").exists()


def settings(folder, d, o):
    """The art style, the grade, the voice and the other settings of the order hold for every part, also when chosen later. What was set for one part alone stays."""
    if not (folder / "batch.json").is_file():
        return
    want, part = read(folder / "batch.json"), core.HOME / "runs" / d["run"]
    if type(want.get("spend_limit_usd")) in (int, float):  # the amount the user agreed to is for the whole order: each part gets its share by its number of films
        want["spend_limit_usd"] = round(want["spend_limit_usd"] * d["videos"] / max(1, sum(o["videos"].values())), 2)
    has = read(part / "batch.json") if (part / "batch.json").is_file() else {}
    last = read(part / ".work/order-settings.json") if (part / ".work/order-settings.json").is_file() else {}
    if last:  # what still stands as the order wrote it follows the order, what somebody changed in this part alone stays
        new = {k: v for k, v in has.items() if k in want or k not in last or v != last[k]}
        new.update({k: v for k, v in want.items() if k not in has or has[k] == last.get(k)})
    else:
        new = {**has, **want}
    (part / ".work").mkdir(parents=True, exist_ok=True)
    write_json(part / "batch.json", new, replace=True); write_json(part / ".work/order-settings.json", want, replace=True)


def parts(name, o, h, folder):
    """One small run per chosen format. Once a part has its direction it is never touched again, before that its films may still move."""
    import trial
    chosen = read(folder / "formats.json")
    require(chosen, "words evidence_id", "formats.json")
    picks = chosen["picks"]
    done = read(folder / "parts.json")["parts"] if (folder / "parts.json").exists() else []
    keys = [[p["platform"], p["source"], p["format"]] for p in picks]
    check(len({tuple(k) for k in keys}) == len(keys), "A format is picked twice. Raise videos in its first pick instead")
    begun = [list(k) for k in dict.fromkeys(tuple(d["pick"]) for d in done)]
    check(begun == keys[:len(begun)], "Keep the picks already there, in the same order. Add new ones after them, or give one a skip with the user's words")
    check(all(type(p["videos"]) is int and p["videos"] > 0 for p in picks), "Every picked format needs its number of films")
    going = standing(picks)
    found = read(folder / "recommendations.json").get("platforms") if (folder / "recommendations.json").is_file() else {}
    good = {(p, s, code) for p, rows in (found or {}).items() for s, said in rows.items() for code, x in said.items() if x.get("status") == "recommend" and not trial.hollow(trial.of(folder), p, s, code)} | {tuple(k) for k in keys}
    check(len(going) <= o["formats"] and (begun or len(going) >= min(o["formats"], len(good))),  # fewer only when the scout found no more good ones
          f"The plan says {o['formats']} formats, formats.json has {len(going)}. Change one of them, a changed order needs a new yes")
    open_ = False
    for p, n in o["videos"].items():
        got = sum(x["videos"] for x in going if x["platform"] == p)
        check(got == n or begun and got < n, f"The plan says {n} films for {NAMES[p]}, the picks add up to {got}")
        open_ = open_ or got < n
    if len(picks) > len(begun):
        now_ = digest(read(folder / "observations.json"))
        check(chosen["evidence_id"] == now_, f"formats.json belongs to another scout. Pick new formats from the latest one and set evidence_id to {now_}. Formats already there stay as they are")
    rows, write = [], []
    for i, (p, key) in enumerate(zip(picks, keys), 1):
        mine = [dict(d) for d in done if d["pick"] == key]
        if not text(p.get("skip")) and p["videos"] != sum(d["videos"] for d in mine):
            free, fixed_ = [d for d in mine if not started(d["run"])], sum(d["videos"] for d in mine if started(d["run"]))
            rest = p["videos"] - fixed_
            check(rest >= len(free), f"{key[2]} already started with {fixed_} films, it cannot go below that. Leave single films out with drop, or the whole format with a skip")
            if not mine:
                usable(folder, key)
            wanted, used = max(len(free), -(-rest // PART)), {d["run"] for d in mine}
            base = f"{name[:56]}-f{i:02}"
            names = [base] if not mine and wanted == 1 else [base + c for c in ("abcdefghijklmnopqrstuvwxyz" if not mine else "bcdefghijklmnopqrstuvwxyz") if base + c not in used]
            while len(free) < wanted:
                new = dict(run=names.pop(0), pick=key, videos=0, name=title(folder, *key))
                held = core.HOME / "runs" / identifier(new["run"]) / "request.json"
                check(not held.exists() or read(held).get("order", {}).get("part") == name, f"runs/{new['run']} already holds other work")
                free.append(new)
                mine.append(new)
            for d, n in zip(free, split(rest, {j: 1 for j in range(wanted)}).values()):
                if d["videos"] != n:
                    d["videos"] = n
                    write.append(d)
        rows += mine
    for d in write:
        make_part(name, o, h, folder, d, chosen["words"])
    for d in rows:  # a look or a voice settled after the parts were made reaches every part that has not begun its films
        if d not in write and not (core.HOME / "runs" / d["run"] / "batch/state.json").is_file():
            settings(folder, d, o)
    write_json(folder / "parts.json", dict(parts=rows), replace=True)
    result = progress(rows, {tuple(k): p.get("skip") for k, p in zip(keys, picks)}, o, h)
    if not open_:
        return result
    try:
        offer = pick(name, o, picks)
    except ValueError as error:  # a new scout is half done, the other parts still show
        offer = dict(state="NEED", needs=[str(error)])
    return dict(offer, parts=result["parts"], next=result["next"], then="The other parts can go on meanwhile. After the answer run order again")


def usable(folder, key):
    platform, source, code = key
    data = read(folder / (source + ".json"))["platforms" if source == "campaign" else "formats"].get(platform, {})
    check(code in data, f"{code} is not in {source}.json for {platform}")
    if source != "campaign":
        links = [e["url"] for e in data[code]["examples"]]
        blind = [u for u in links if not complete(watched(video(u)[1]))]
        need = min(2, len(links)) - (len(links) - len(blind))
        check(need <= 0, f"Watch {code} before it gets films: python -B -X utf8 adapters/watch.py " + " ".join(blind[:max(need, 0)]))


def make_part(name, o, h, folder, d, words):
    platform, source, code = d["pick"]
    part, main = core.HOME / "runs" / d["run"], read(folder / "request.json")
    if not (part / "request.json").exists():
        data, box = read(folder / (source + ".json")), "platforms" if source == "campaign" else "formats"
        slim = dict(data, **{box: {platform: {code: data[box][platform][code]}}}, **({"coverage": {platform: data["coverage"][platform]}} if "coverage" in data else {}))
        write_json(part / (source + ".json"), slim, replace=True)
        write_json(part / "brief.json", read(folder / "brief.json"), replace=True)
        if (folder / "brief-more.json").is_file(): shutil.copyfile(folder / "brief-more.json", part / "brief-more.json")
        for row in (read(folder / "brief.json").get("assets") or {}).values():  # and its real pictures go with the brief that names them
            src = (folder / str(row.get("file", ""))).resolve()
            if src.is_file() and folder.resolve() in src.parents:
                dst = part / src.relative_to(folder.resolve()); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst)
        write_json(part / "request.json", {k: main[k] for k in ("research_started",) if k in main}, replace=True)
    settings(folder, d, o)
    check(not re.search(r"(?<!no )(?<!not )\b(hindi|hinglish)\b", str(o.get("market", "")), re.I) or re.match(r"\W*(hindi|hinglish)\b", str(read(folder / "brief.json").get("language", "")), re.I),
          f'The order says "{o.get("market")}" but brief.json has no "language": "Hinglish" (or "Hindi"), so the narrator would speak English. Put the language into the brief')
    request(dict(o, formats=1, same_story=False, campaign=main["campaign"], agreed=dict(o["agreed"], words=words)), h, part,
            {platform: [source] * d["videos"]}, o["agreed"]["plan"], STOPS[o["stop"]], part=name)
    advice = read(folder / "recommendations.json")["platforms"][platform][source].get(code, {})
    if advice.get("status") == "recommend" and not (part / "recommendations.json").exists():
        write_json(part / "recommendations.json", dict(evidence_id=digest(evidence(d["run"])), platforms={platform: {source: {code: dict(advice, rank=1)}}}), replace=True)


def evidence(name):
    from scout import collect
    return collect(Run(name))


def step(o):
    """After the formats are bound: the batch makes every film in one go, unless the user asked to approve each script."""
    return "batch" if o["stop"] in ("films", "ideas") and o.get("scripts") != "wait" else "advance"


def progress(rows, skipped, o, h):
    out, free, stuck, later = [], [], [], []
    for r in rows:
        folder, skip = core.HOME / "runs" / r["run"], skipped[tuple(r["pick"])]
        about = dict(run=r["run"], format=r["name"], platform=NAMES[r["pick"][0]], films=r["videos"])
        if text(skip):
            out.append(dict(about, state="left out", words=skip))
            continue
        if not (folder / "binding.json").exists():
            if history(o, h, folder):  # ideas of the parts before this one
                req = read(folder / "request.json")
                req.pop("history_gap", None)
                write_json(folder / "request.json", req, replace=True)
        made = folder / "batch/state.json"
        if step(o) == "batch" and (made.is_file() or (folder / "binding.json").exists()):  # the batch makes every film of a part in one go
            films = sum(bool(f.get("idea")) if o["stop"] == "ideas" else f["state"] == "done" for f in read(made)["films"].values()) if made.is_file() else 0
            short = made.is_file() and all(f["state"] in ("done", "short") for f in read(made)["films"].values())  # it ran to its end and some films gave up: the next part goes first
            out.append(dict(about, made=films, state="done" if films >= r["videos"] else "short, the report says why" if short else "in progress" if made.is_file() else "ready for its films"))
            if films < r["videos"]:
                (later if short else free).append("batch " + r["run"])
            continue
        point = folder / ".work/checkpoint.json"
        now_ = read(point) if point.is_file() else {}
        needs = [] if now_.get("state") == "DONE" else [shorten(str(n), 200, placeholder=" ...") for n in now_.get("needs", {})]
        held = any(n.startswith("HOLD") for n in needs)
        out.append(dict(about, made=len(list(folder.glob("*/video.mp4"))), state="done" if now_.get("state") == "DONE" else "stuck" if held else "in progress" if now_ else "not started",
                        **({"waits_for": needs[:2]} if needs else {})))
        if now_.get("state") != "DONE":
            (stuck if held else free).append("advance " + r["run"])
    return dict(state="PARTS", parts=out, next=free or (stuck or later)[:1], then="Every line under next is free: start them side by side, each batch in the background. A part reads the ideas its sisters picked, and waits by itself when a sister draws the setting both need. "
                "`advance` prepares a part up to its formats, `batch` makes its films. A part that is stuck may wait while another goes on. Run order again at any time to see where everything is")


def followed(run):
    """Before anything is reported or bound: the run is what the person agreed to."""
    row = run.req.get("order")
    if not row:
        check(not REQUIRED, "Start with the order: write order.json with what the user said and run order " + run.root.name)
        return
    if row.get("part"):
        main = core.HOME / "runs" / identifier(row["part"])
        mine = next((p for p in read(main / "parts.json")["parts"] if p["run"] == run.root.name), None)
        check(mine and len(run.slots) == mine["videos"] and {s["platform"] for s in run.slots.values()} == {mine["pick"][0]} and
              {s["source"] for s in run.slots.values()} == {mine["pick"][1]}, f"This part no longer matches the agreed order. Run order {row['part']}")
        check(not any(text(p.get("skip")) and [p["platform"], p["source"], p["format"]] == mine["pick"] for p in read(main / "formats.json")["picks"]), "The user left this format out")
        return
    agreed = read(run.root / ".work/agreed.json")
    mine = {p: [s["source"] for s in run.slots.values() if s["platform"] == p] for p in run.req["platforms"]}
    check(plan_id(read(run.root / "order.json")) == agreed["plan"] == row["plan"] and mine == agreed["slots"],
          "The order or the request changed after the yes. Run order " + run.root.name)


def kept(run, advice):
    """At binding: the films use as many formats as agreed, and every reference is used."""
    import trial
    row = run.req.get("order")
    if not row or row.get("part"):
        return
    agreed, picks = read(run.root / ".work/agreed.json")["order"], run.load("choices.json")["slots"]
    used = {(s["platform"] if s["source"] != "reference" else "", src, picks[k][src]) for k, s in run.slots.items() for src in s["source"].split("+") if src != "campaign" or s["source"] == "campaign"}
    places = {u[:2] for u in used}
    good = {(p if s != "reference" else "", s, x["format"]) for p, rows in advice["platforms"].items() for s, ranked in rows.items() for x in ranked if not trial.hollow(trial.of(run.root), p, s, x["format"])} | used
    good = {g for g in good if g[:2] in places}  # fewer than agreed is right only when the scout found no more: a weak format is never used to reach a number, and nobody is asked for it
    check(min(agreed["formats"], len(good)) <= len(used) <= max(agreed["formats"], len(places)), f"The user agreed to {agreed['formats']} formats, choices.json uses {len(used)}. Choose again, or change formats in order.json and ask for a new yes")
