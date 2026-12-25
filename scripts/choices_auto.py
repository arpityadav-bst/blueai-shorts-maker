"""The direction of every film, written by the skill itself when the choice is its own to make.

A part of a large order has one format, already chosen with the user's plan. An order where the user left the choices to the skill uses as many
formats as the plan says, in the order the trial ideas gave them (trial.py), else in the scout's. Either way each film's direction is the scout's advice for its format, with the brand's true
facts shared out so the films differ, and nobody types a choices file."""
import json
from itertools import cycle
from statistics import median
import core
import trial
from scout import collect

def tells(seen):
    """How the watched clips speak, in the scout's own words. A proposal for the writers: the story decides in the end, and a story nobody follows without words gets a narrator."""
    return str((seen.get("proposed") or seen).get("voice") or "").strip() or "Not noted: a voice only where the story needs one"


def shared(count, films, good):
    """The agreed number of formats, shared out over the places the films go to: one each, then the rest where most films share a format. Never more than its films or its good formats."""
    share = {g: 1 for g in films}
    for _ in range(count - len(share)):
        room = [g for g in films if share[g] < min(films[g], good[g])]
        if not room:
            break
        share[max(room, key=lambda g: films[g] / share[g])] += 1
    return share


def write(run, marker, advice):
    observed, slots = collect(run), {}
    card = run.root / "batch.json"
    style = str((core.read(card) if card.is_file() else {}).get("art_style") or "3D")[:200]
    facts = sorted(run.b["facts"], key=lambda k: (not run.b["facts"][k].get("distinctive"), k))  # the facts only this brand has come first
    ring = cycle(facts)
    moves = [k for k in facts if run.b["facts"][k].get("move")]
    moves = cycle(moves) if moves else None
    words = run.req.get("delegate_picks") or "The user's yes to the plan, which gives this part its format"
    agreed = run.root / ".work/agreed.json"
    count = int((core.read(agreed).get("order") or {}).get("formats") or 1) if agreed.is_file() and not run.req.get("order", {}).get("part") else 1
    turn, used, chosen = {}, {}, {}
    groups = [(m["platform"], m["source"]) for m in run.slots.values()]
    share = shared(count, {g: groups.count(g) for g in groups}, {g: len(advice["platforms"][g[0]].get(g[1]) or []) for g in groups})
    for key, meta in run.slots.items():
        platform, source = meta["platform"], meta["source"]
        core.check("+" not in source, "A film that blends two sources needs its choice written by hand")
        ranked = advice["platforms"][platform][source]
        core.check(ranked, f"{key}: the scout recommends no format for this film. Write recommendations.json for it first")
        ranked = trial.ranked(run, advice, platform, source, ranked); first = ranked[0]  # what the trial ideas showed comes before the scout's own order, and a film departs from that one
        pool = ranked[:max(1, share[(platform, source)])]  # as many formats as the plan says, in the scout's order
        i = turn[(platform, source)] = turn.get((platform, source), -1) + 1
        top = pool[i % len(pool)]  # shared out in turn, so the first format gets the odd film
        code, rec, seen = top["format"], top["recommendation"], observed[platform][source]["formats"][top["format"]]
        works = seen.get("proposed") or seen  # how the watched clips open, move and speak
        used.setdefault(platform, set()).add(str(seen.get("name") or code)); chosen.setdefault(platform, set()).add(code)
        times = list(seen["seconds"]) if source == "campaign" else [e["seconds"] for e in seen["examples"]]  # past results carry their lengths themselves
        seconds = round(max(min(times), .75 * median(times), min(45, median(times))), 1)  # as long as the clips that work, never stretched to the longest of them; a long format is told in three quarters of a minute when its clips allow
        mine = ([next(moves)] if moves else []) + [next(ring) for _ in range(min(3 if moves else 4, len(facts)))]  # a game film always has one thing the player does
        slots[key] = {source: code, "contributions": {source: str(seen.get("observation_limit") or seen.get("limit") or rec["reason"])}, "purpose": "story", "hook": " ".join(x for x in (str(works.get("hook") or ""), "For this brand:", rec["subject"]) if x),
                      "progression": " ".join(x for x in (str(works.get("progression") or ""), "For this brand:", rec["transfer"], "Mind: " + str(rec["risk"]) if rec.get("risk") else "") if x),
                      "voice": tells(seen), "payoff": rec["payoff"], "audience_question": "What a viewer wants to know until the end: " + str(rec["payoff"])[:160],
                      "reason": ("The format the plan gives this part. " if count == 1 else f"One of the {len(pool)} formats the plan asks for. ") + (trial.why(run, platform, code)[:300] or str(rec["reason"])[:200]),
                      "style": style, "timing_basis": "Watched clips of " + ", ".join(f"{t:g}" for t in times) + " seconds",
                      "seconds": seconds, "facts": list(dict.fromkeys(mine)), "by": "delegated", "authority": words,
                      **({"departure": (f"The trial ideas put it at number {ranked.index(top) + 1} for this brand. " if trial.why(run, platform, code) else "") + f"The plan asks for {len(pool)} formats, this film uses the scout's number {rec['rank']}"} if top is not first else {})}
    got = trial.of(run.root) or {}; got = got if got.get("recommendation_id") == advice["recommendation_id"] else {}
    def truly(platform, name):  # the reason is the trial's own, or there is none
        links = {u for v in (advice["strong_formats"].get(platform) or {}).values() if v["name"] == name for u in v.get("links") or []}
        here = [(s, c) for s, view in observed[platform].items() for c, f in view["formats"].items() if core.norm(f.get("name") or c) == core.norm(name) or len(links & {e["url"] for e in f.get("examples") or []}) >= 2]  # also when the shelf keeps an older name for the same clips
        if not here: return "Not tried on this brand: it was not among the formats of this search"
        row = next((r for r in (got.get("platforms") or {}).get(platform, []) if (r["source"], r["format"]) in here), None)
        if not row:
            word = [run.load("recommendations.json")["platforms"][platform][s][c] for s, c in here if s != "reference"]
            skipped = next((r for r in word if r.get("status") == "skip"), None)
            if skipped: return f"Not tried on this brand. The scout left it out: {skipped['reason']}"
            return "Not tried on this brand: the scout ranked other formats before it" + (", and the plan takes no more" if not got else "")
        if row["format"] in chosen.get(platform, ()): return "Used, under the name this search gave it"
        return f"Tried on this brand, and others came out ahead. What spoke against it: {row['against']}" if row.get("against") else f"Tried on this brand, and others came out ahead. Its best story was: {row['best']}"
    left = {p: {v["name"]: truly(p, v["name"])
                for v in rows.values() if v["name"] not in used.get(p, set())} for p, rows in (advice.get("strong_formats") or {}).items()}
    core.write_json(run.root / "choices.json", dict(evidence_id=marker, recommendation_id=advice["recommendation_id"], slots=slots, **({"passed_over": {p: r for p, r in left.items() if r}} if any(left.values()) else {})), replace=True)
    return len(slots)
