"""The direction of every film, written by the skill itself when the choice is its own to make.

A part of a large order has one format, already chosen with the user's plan. An order where the user left the choices to the skill uses as many
formats as the plan says, in the scout's order. Either way each film's direction is the scout's advice for its format, with the brand's true
facts shared out so the films differ, and nobody types a choices file."""
import json
from itertools import cycle
from statistics import median
import core
from scout import collect

ASKS = ["Will this ever stop?", "What finally wins?", "What comes next?", "Who gives in first?", "Is there any excuse left?", "What happens when they try it?",
        "Will they admit it?", "How long can they hold out?", "What does it take to change their mind?", "Who was right in the end?", "What is the one thing they cannot resist?",
        "Do they get their way?", "What gives them away?", "How does this end?"]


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
    turn, used = {}, {}
    for n, (key, meta) in enumerate(run.slots.items()):
        platform, source = meta["platform"], meta["source"]
        core.check("+" not in source, "A film that blends two sources needs its choice written by hand")
        ranked = advice["platforms"][platform][source]
        core.check(ranked, f"{key}: the scout recommends no format for this film. Write recommendations.json for it first")
        pool = ranked[:max(1, min(count, len(ranked)))]  # as many formats as the plan says, in the scout's order
        i = turn[(platform, source)] = turn.get((platform, source), -1) + 1
        top = pool[i % len(pool)]  # shared out in turn, so the first format gets the odd film
        code, rec, seen = top["format"], top["recommendation"], observed[platform][source]["formats"][top["format"]]
        used.setdefault(platform, set()).add(str(seen.get("name") or code))
        times = list(seen["seconds"]) if source == "campaign" else [e["seconds"] for e in seen["examples"]]  # past results carry their lengths themselves
        low, high = max(min(times), .75 * median(times)), max(times)
        seconds = round(min(high, max(low, min(30, high))), 1)  # about half a minute, inside what the watched clips allow
        mine = ([next(moves)] if moves else []) + [next(ring) for _ in range(min(3 if moves else 4, len(facts)))]  # a game film always has one thing the player does
        slots[key] = {source: code, "contributions": {source: str(seen.get("observation_limit") or seen.get("limit") or rec["reason"])}, "purpose": "story", "hook": rec["subject"], "progression": rec["transfer"],
                      "voice": "One narrator telling it to a friend, quick and warm", "payoff": rec["payoff"], "audience_question": ASKS[n % len(ASKS)],
                      "reason": ("The format the plan gives this part. " if count == 1 else f"One of the {len(pool)} formats the plan asks for, in the scout's order. ") + str(rec["reason"])[:200],
                      "style": style, "timing_basis": "Watched clips of " + ", ".join(f"{t:g}" for t in times) + " seconds",
                      "seconds": seconds, "facts": list(dict.fromkeys(mine)), "by": "delegated", "authority": words,
                      **({"departure": f"The plan asks for {len(pool)} formats, so this film uses the scout's number {ranked.index(top) + 1}"} if top is not ranked[0] else {})}
    left = {p: {v["name"]: "Not among the formats the plan's number allows: the scout ranks the ones in use higher, or it is the same format under another name"
                for v in rows.values() if v["name"] not in used.get(p, set())} for p, rows in (advice.get("strong_formats") or {}).items()}
    core.write_json(run.root / "choices.json", dict(evidence_id=marker, recommendation_id=advice["recommendation_id"], slots=slots, **({"passed_over": {p: r for p, r in left.items() if r}} if any(left.values()) else {})), replace=True)
    return len(slots)
