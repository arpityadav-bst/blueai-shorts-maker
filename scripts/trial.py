"""Research, formats and ideas decide together. Which of the formats the scout found working is right for THIS brand is not guessed from their numbers alone:

  1. every recommended format, from whichever hunt it came (direct, indirect, adjacent, wildcard, breakouts), gets a few real ideas for this brand
  2. one reader who wrote none of them looks at all the ideas together, with how strongly each format is working beside them
  3. a format is as good as the best story this brand can tell in it. That order picks the formats, the reasons are kept, and the good ideas go on into the batch

`python -B -X utf8 scripts/shorts.py trial RUN` writes runs/RUN/trial.json. It draws nothing, buys nothing and asks nobody."""
import json, re, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from types import SimpleNamespace as NS
import core
import batch_jobs as J, batch_story as S

IDEAS, FORMATS = 4, 8  # ideas written for each format, formats tried for each platform (the scout's best ones)
plain = lambda x: re.sub("[^a-z0-9+]+", "-", str(x).lower()).strip("-")


def rows(advice):
    """Every recommended format by platform, best of the scout first. A reference is the user's own choice and is not tried against anything."""
    out = {}
    for platform, sources in advice["platforms"].items():
        found = [dict(platform=platform, source=s, format=r["format"], rank=r["recommendation"]["rank"], advice=r["recommendation"]) for s, ranked in sources.items() if s != "reference" for r in ranked]
        out[platform] = sorted(found, key=lambda r: r["rank"])[:FORMATS]
    return out


def of(root):
    """The trial of this run, or of the large order it is a part of."""
    for folder in (root, root.parent / re.sub(r"-f\d+[a-z]?$", "", root.name)):
        if (folder / "trial.json").is_file():
            return core.read(folder / "trial.json")
    return None


def needed(run, advice):
    """Whether the formats still have to be tried: more than one to choose from, and no trial of this very advice yet."""
    if run.req.get("order", {}).get("part") or not any(len(r) > 1 for r in rows(advice).values()):
        return False
    return (of(run.root) or {}).get("recommendation_id") != advice["recommendation_id"]


def ask_for(run):
    return f"Let the formats prove themselves on this brand: python -B -X utf8 scripts/shorts.py trial {run.root.name} (a few minutes, in the background). It writes ideas in every recommended format, compares them and puts the formats in order"


def ranked(run, advice, platform, source, found):
    """The scout's formats for one place, in the order the trial gave them. A format the trial did not see keeps its place behind them."""
    got = of(run.root)
    if not got or got.get("recommendation_id") != advice["recommendation_id"]:
        return found
    order = [r["format"] for r in got["platforms"].get(platform, []) if r["source"] == source]
    found = [r for r in found if not hollow(got, platform, source, r["format"])] or found
    return sorted(found, key=lambda r: order.index(r["format"]) if r["format"] in order else len(order) + r["recommendation"]["rank"])


def large(run):
    """An order too big for one run goes on with `order`, which cuts it into parts, one format each."""
    import order
    agreed = run.root / ".work/agreed.json"
    return agreed.is_file() and sum(core.read(agreed)["order"]["videos"].values()) > order.ONE_RUN


def hollow(got, platform, source, code):
    """The trial wrote ideas in this format and none of them was a whole story for this brand: it is no format for this order, however well it works elsewhere."""
    row = next((r for r in ((got or {}).get("platforms") or {}).get(platform, []) if r["format"] == code and r["source"] == source), None)
    return bool(row) and not row["ideas"]


def why(run, platform, code):
    row = next((r for r in ((of(run.root) or {}).get("platforms") or {}).get(platform, []) if r["format"] == code), None)
    return f"Its best trial story: {row['best']}. {row['why']}" if row else ""


def seeds(root, card):
    """The trial ideas of a batch's format. They were written already: the picker of the batch sees them beside its new ones."""
    return [dict(i) for r in ((of(root) or {}).get("platforms") or {}).get(card["platform"], []) if plain(r["format"]) == card["name"] for i in r["ideas"]]


def studied(examples):
    from links import video
    from scout import watched
    out = []
    for e in examples:
        try:
            doc = watched(video(e["url"])[1])  # watched on this computer, or shipped with the skill
        except (ValueError, OSError, KeyError):
            continue
        out += [{k: str(doc[k])[:700] for k in ("goal", "engine", "why_a_child_follows", "best_moment", "ending", "must_not_be_dropped") if doc.get(k)}] if doc.get("engine") else []
    return out[:2]


def card(run, row, seen):
    """What the idea writer gets about one format: the same things the batch gives it later."""
    works = seen.get("proposed") or seen
    fmt = dict(hook=works.get("hook"), progression=works.get("progression"), payoff=works.get("payoff"), voice=works.get("voice"), for_this_brand={k: row["advice"][k] for k in ("subject", "transfer", "payoff", "risk")}, how_it_works=studied(seen.get("examples") or []))
    fmt.update(S.people(run.root, row["platform"], [(row["source"], row["format"])]))
    return dict(platform=row["platform"], format=fmt)


def compare(platform, formats, taste, count):
    return f"""You choose which ways of telling a small studio uses for its next short videos on {platform}. All of them were found working right now, for other people. The question is which of them THIS brand can tell something great in. For each one a few ideas were written. You wrote none of them.

WHAT THE OWNER WANTS
{taste}

THE WAYS OF TELLING, each with how strongly it works right now, where it was found, and its trial ideas
{json.dumps(formats, ensure_ascii=False, indent=1)}

First the ideas, each one:
- "send": 0 to 10. Picture the exact person it would be sent to and what the message says. 5 is an ordinary video, forgotten by tonight.
- "comment": 0 to 10. Would a stranger stop to write under it: take a side, tell their own story, tag somebody?
- "brand": 0 to 10. An hour later, would they remember the place or product and one reason to want it? 0 when it is only a name in the background, or when any other brand could stand there.
- "clear": 0 to 10. Seen once, half looking, knowing nothing: is it plain who or what everybody is, what they want and why it gets worse? 3 or less when a figure means something only this text explains.
- "story": yes or no. Does something begin, and does the end answer it?
Then the ways of telling, best first:
- A way of telling is worth what the best story in it is worth, for this brand. A huge hit in which the brand has nothing to do comes last. A smaller one that gives the brand the turning point of a story goes before it.
- Between two that are about as good: the one that works more strongly right now, on newer clips, from more makers, above all from small accounts. Then the one that is most unlike those already in front of it, so that a set of {count} never feels like one film.
- Where it was found (rivals, what people choose instead, the audience's life, somewhere else entirely) is no merit and no fault by itself.
- "why": in one plain sentence, what makes it right for this brand. "against": the strongest thing that speaks against it.

Shape: {{"ideas":{{"idea id":{{"send":0,"comment":0,"brand":0,"clear":0,"story":"yes or no","reason":"the weakest point"}}}},"formats":{{"format id":{{"best":"idea id","why":"","against":""}}}},"order":["format ids, best first"]}}"""


def proof(row, seen, data):
    """How strongly a format works, in the scout's own numbers. Hits alone say nothing about the odds, so the misses stand beside them where they were counted."""
    area = seen.get("area"); hunt = ((data.get("coverage") or {}).get(row["platform"]) or {}).get(area) or {}
    return dict(found_in=area, clips=[{k: e[k] for k in ("creator", "posted", "metric", "seconds") if e.get(k)} for e in (seen.get("examples") or [])[:4]], support=seen.get("confidence"),
                **({"same_kind_that_went_nowhere": hunt["misses"]} if hunt.get("misses") else {}), scout_says=row["advice"]["reason"])


def trial(run, jobs=None):
    from scout import collect, recommend
    import batch, order
    advice, observed, brief = recommend(run), collect(run), run.load("brief.json")
    taste = (core.HOME / "references/taste.md").read_text(encoding="utf-8") + ("\nThis brand also never shows: " + "; ".join(brief["no_go"]) + ".\n" if brief.get("no_go") else "")
    notes = order.brand_notes(brief["brand"])
    taste += "\nSTANDING NOTES FROM THE OWNER, they hold for every video of this brand:\n" + notes + "\n" if notes else ""
    (run.root / ".work").mkdir(exist_ok=True)
    jobs = jobs or J.Jobs(run.root / ".work/trial-jobs.jsonl")
    old = [dict(earlier=x[:200]) for x in batch.Batch.past(NS(root=run.root, brief=brief))[-60:]]
    paint = (run.load("batch.json") if (run.root / "batch.json").is_file() else {}).get("way") == "clips"
    lock = threading.Lock(); agreed = (run.req.get("order") or {}).get("formats") or 3
    out, kept = {}, run.root / ".work/trial-ideas.json"  # what was written before a stop is not written again
    done = core.read(kept) if kept.is_file() else {}
    done = done if done.get("recommendation_id") == advice["recommendation_id"] else dict(recommendation_id=advice["recommendation_id"], ideas={})
    for platform, found in rows(advice).items():
        if not found:  # only the user's own reference here: nothing to choose
            continue
        def write(pair):
            n, row = pair
            seen = observed[platform][row["source"]]["formats"][row["format"]]; data = run.load(row["source"] + ".json")
            mark = f"{platform} {row['source']} {row['format']}"
            got = dict(ideas=done["ideas"][mark]) if mark in done["ideas"] else jobs.ask("ideas", f"{platform} {row['format']}", S.ideas(card(run, row, seen), brief, taste, IDEAS, old, drawn=not paint), ["ideas"])
            good = [dict(i, id=f"f{n}.{i['id']}") for i in got["ideas"] if isinstance(i, dict) and all(i.get(k) for k in ("id", "title", "subject", "turn")) and not S.missing(i) and i.get("fact") in brief["facts"]]
            if good:  # an answer nothing could be made of is not kept: the next start asks for new ideas
                with lock:
                    done["ideas"][mark] = got["ideas"]; core.write_json(kept, done, replace=True)
            return dict(row, id=f"f{n}", name=str(seen.get("name") or row["format"]), proof=proof(row, seen, data), ideas=good)
        with ThreadPoolExecutor(6) as many:
            tried = list(many.map(write, enumerate(found, 1)))
        full = [t for t in tried if t["ideas"]]
        core.check(full, f"{platform}: no whole story came out of any format. Start the trial again")
        said = jobs.ask("picker", platform, compare(platform, [dict(id=t["id"], name=t["name"], how_it_works=(observed[platform][t["source"]]["formats"][t["format"]].get("proposed") or {}), how_strongly=t["proof"], ideas=t["ideas"]) for t in full], taste, agreed), ["ideas", "formats", "order"])
        place = {str(k): i for i, k in enumerate(said["order"])}
        ranked_ = sorted(tried, key=lambda t: (not t["ideas"], place.get(t["id"], len(place)), t["rank"]))
        out[platform] = []
        for t in ranked_:
            word = said["formats"].get(t["id"]) or {}; marks = {i["id"]: said["ideas"].get(i["id"]) or {} for i in t["ideas"]}
            best = sorted(t["ideas"], key=lambda i: (i["id"] != str(word.get("best")), -S.pull(marks[i["id"]])))
            out[platform].append(dict(format=t["format"], source=t["source"], name=t["name"], found_in=t["proof"]["found_in"], scout_rank=t["rank"], best=best[0]["title"] if best else "none: no whole story came out of it", why=str(word.get("why") or ""), against=str(word.get("against") or ""),
                                      marks=marks, ideas=[i for i in best if J.yes(marks[i["id"]].get("story", "yes"))]))
    kept.unlink(missing_ok=True); beyond = {p: n for p, srcs in advice["platforms"].items() if (n := sum(len(r) for s, r in srcs.items() if s != "reference") - FORMATS) > 0}
    core.write_json(run.root / "trial.json", dict(recommendation_id=advice["recommendation_id"], when=datetime.now().astimezone().isoformat(timespec="seconds"), platforms=out), replace=True)
    return dict(state="TRIED", **({"not_tried": {p: f"the {n} the scout ranked last" for p, n in beyond.items()}} if beyond else {}), platforms={p: [{k: r[k] for k in ("format", "name", "found_in", "scout_rank", "best", "why", "against")} for r in v] for p, v in out.items()},
                next=f"The order above picks the formats. Go on: python -B -X utf8 scripts/shorts.py {'order' if large(run) else 'advance'} {run.root.name}")
