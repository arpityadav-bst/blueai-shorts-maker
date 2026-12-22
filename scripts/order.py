"""The order: what the person asked for, the choices they really have, the plan they agreed to. Local files only.

runs/NAME/order.json holds the person's words and answers. `shorts.py order NAME` says the one next thing:
ASK (questions with options), NEED (a fact or a watched clip), PLAN (show it, get a yes), GO, PICK (formats), PARTS (progress).
Nothing starts before the yes, and `followed` keeps the run to it.
"""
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
        made = {p: {slug(f["name"])[:60]: row(f["name"], f["watched"], f["seen"]) for f in h["ready"] if f["platform"] == p} for p in o["videos"]}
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
        group_size=5, allow_local_media=stage == "production", order=dict(plan=plan, scripts=o.get("scripts") or "show", **more))
    if any(s == "campaign" for rows in slots.values() for s in rows):
        new["campaign_only"] = o["agreed"]["words"]
    if sum(map(len, slots.values())) > o["formats"] or more:
        new["format_series"] = True
    if any("fresh" in s for rows in slots.values() for s in rows):
        new["research_started"] = old.get("research_started") or datetime.now().astimezone().isoformat(timespec="seconds")
    if not history(o, h, folder):
        new["history_gap"] = f"No earlier {o['brand']} film is recorded on this computer"
    if o.get("decide"):
        new["delegate_picks"] = o["decide"]
    keep = {k: v for k, v in old.items() if k not in new and k not in ("campaign_only", "format_series", "history_gap", "delegate_picks", "research_started")}
    write_json(folder / "request.json", dict(keep, **new), replace=True)


def plan_id(raw):
    return digest({k: v for k, v in raw.items() if k not in ("agreed", "said")})[:12]


def order(name):
    """One look at the order, one next thing."""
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
        found = settled(raw, h, plan)
        if "state" in found:
            return found
        o, slots = found["order"], found["slots"]
        check(not split_up or fixed(o) == fixed(frozen["order"]), "The parts already started. More films or formats can be added, the brand, product, market, stop and the script rule cannot change")
    big = sum(o["videos"].values()) > ONE_RUN
    if (folder / "binding.json").exists():
        return dict(state="GO", next=["advance " + name])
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
    return dict(state="GO", plan=lines(o, h, slots), **({"tell": "The user left the choices to you: show this plan, say they can change it, and go on without waiting"} if text(o.get("decide")) else {}), needs=missing, next=[f"advance {name}" + then])


def settled(raw, h, plan):
    """From the person's words to a plan they said yes to, or the next thing to ask."""
    o = tidy(json.loads(json.dumps(raw)), h)
    if text(o.get("decide")):
        o = settle(o, h)
    open_ = questions(o, h)
    if open_:
        return dict(state="ASK", have=told(h, o), questions=open_[:4], then="Ask these as they are, the user may also answer in their own words. "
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
    yes = o.get("agreed") or (dict(plan=plan, words=o["decide"]) if text(o.get("decide")) else {})
    if yes.get("plan") != plan or not text(yes.get("words")):
        return dict(state="PLAN", plan=lines(o, h, slots), have=told(h, o), can_change=changes(o), plan_id=plan,
                    then='Show the plan and what can change. On a clear yes write "agreed": {"plan": "' + plan + '", "words": "the exact words"} and run order again. '
                    "A change goes into its field and gives a new plan")
    return dict(order=dict(o, agreed=yes), slots=slots)


def fixed(o):
    """What a started large order can never change. More films or formats may still be added."""
    return dict(brand=o["brand"], product=o.get("product"), market=o.get("market"), stop=o["stop"], scripts=o.get("scripts") or "show")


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
    have_ = {(p["platform"], p["source"], p["format"]) for p in chosen}
    before = read(run.root / "formats.json")["evidence_id"] == seen["evidence_id"] if chosen else False
    offer = []
    for p, rows in advice["platforms"].items():
        for s, ranked in rows.items():
            for x in ranked:
                if (p, s, x["format"]) not in have_:
                    one = read(run.root / (s + ".json"))["platforms" if s == "campaign" else "formats"][p][x["format"]]
                    offer.append(dict(platform=p, source=s, format=x["format"], name=title(run.root, p, s, x["format"]), why=x["recommendation"]["reason"], seconds=x["observed_seconds"],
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
    how = "There are exactly as many as agreed. Show them with their links and ask if that is fine. " if len(offer) == want else "Show these with their links, best first. The user picks. "
    return dict(out, state="PICK", formats=offer, page=seen["report"], **({"short": short + ["Tell the user. " + more + ". Or lower formats in order.json and make more films of each"]} if short else {}),
        then=how + 'Write formats.json: {"evidence_id": "' + seen["evidence_id"] + '", "words": "the exact words", "picks": [{"platform", "source", "format", "videos"}]}, then run order again')


def started(run):
    return (core.HOME / "runs" / run / "binding.json").exists()


def parts(name, o, h, folder):
    """One small run per chosen format. Once a part has its direction it is never touched again, before that its films may still move."""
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
    check(len(going) <= o["formats"] and (begun or len(going) == o["formats"]),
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
        write_json(part / "request.json", {k: main[k] for k in ("research_started",) if k in main}, replace=True)
    request(dict(o, formats=1, same_story=False, campaign=main["campaign"], agreed=dict(o["agreed"], words=words)), h, part,
            {platform: [source] * d["videos"]}, o["agreed"]["plan"], STOPS[o["stop"]], part=name)
    advice = read(folder / "recommendations.json")["platforms"][platform][source].get(code, {})
    if advice.get("status") == "recommend" and not (part / "recommendations.json").exists():
        write_json(part / "recommendations.json", dict(evidence_id=digest(evidence(d["run"])), platforms={platform: {source: {code: dict(advice, rank=1)}}}), replace=True)


def evidence(name):
    from scout import collect
    return collect(Run(name))


def progress(rows, skipped, o, h):
    out, free, stuck = [], [], []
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
        point = folder / ".work/checkpoint.json"
        now_ = read(point) if point.is_file() else {}
        needs = [] if now_.get("state") == "DONE" else [shorten(str(n), 200, placeholder=" ...") for n in now_.get("needs", {})]
        held = any(n.startswith("HOLD") for n in needs)
        out.append(dict(about, made=len(list(folder.glob("*/video.mp4"))), state="done" if now_.get("state") == "DONE" else "stuck" if held else "in progress" if now_ else "not started",
                        **({"waits_for": needs[:2]} if needs else {})))
        if now_.get("state") != "DONE":
            (stuck if held else free).append("advance " + r["run"])
    return dict(state="PARTS", parts=out, next=(free or stuck)[:1], then="Take one part through step 4, then the next one, so later ideas know the earlier ones. "
                "A part that is stuck may wait while another goes on. Run order again at any time to see where everything is")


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


def kept(run):
    """At binding: the films use as many formats as agreed, and every reference is used."""
    row = run.req.get("order")
    if not row or row.get("part"):
        return
    agreed, picks = read(run.root / ".work/agreed.json")["order"], run.load("choices.json")["slots"]
    used = {(s["platform"] if s["source"] != "reference" else "", src, picks[k][src]) for k, s in run.slots.items() for src in s["source"].split("+") if src != "campaign" or s["source"] == "campaign"}
    check(len(used) == agreed["formats"], f"The user agreed to {agreed['formats']} formats, choices.json uses {len(used)}. Choose again, or change formats in order.json and ask for a new yes")
