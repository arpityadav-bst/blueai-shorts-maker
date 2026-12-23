"""The direction of every film in one part of a large order, written by the skill itself.

A part has one format, already chosen with the user's plan, so nothing is left to choose: each film's direction is the scout's advice for that
format, with the brand's true facts shared out so the films differ. Nobody types a choices file for a part."""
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
    for n, (key, meta) in enumerate(run.slots.items()):
        platform, source = meta["platform"], meta["source"]
        core.check("+" not in source, "A part with a blend of sources needs its choices written by hand")
        ranked = advice["platforms"][platform][source]
        core.check(ranked, f"{key}: the scout recommends no format for this part. Write recommendations.json for it first")
        top = ranked[0]
        code, rec, seen = top["format"], top["recommendation"], observed[platform][source]["formats"][top["format"]]
        times = list(seen["seconds"]) if source == "campaign" else [e["seconds"] for e in seen["examples"]]  # past results carry their lengths themselves
        low, high = max(min(times), .75 * median(times)), max(times)
        seconds = round(min(high, max(low, min(30, high))), 1)  # about half a minute, inside what the watched clips allow
        mine = ([next(moves)] if moves else []) + [next(ring) for _ in range(min(3 if moves else 4, len(facts)))]  # a game film always has one thing the player does
        slots[key] = {source: code, "contributions": {source: str(seen.get("observation_limit") or seen.get("limit") or rec["reason"])}, "purpose": "story", "hook": rec["subject"], "progression": rec["transfer"],
                      "voice": "One narrator telling it to a friend, quick and warm", "payoff": rec["payoff"], "audience_question": ASKS[n % len(ASKS)],
                      "reason": "The format the plan gives this part. " + str(rec["reason"])[:200], "style": style, "timing_basis": "Watched clips of " + ", ".join(f"{t:g}" for t in times) + " seconds",
                      "seconds": seconds, "facts": list(dict.fromkeys(mine)), "by": "delegated", "authority": words}
    core.write_json(run.root / "choices.json", dict(evidence_id=marker, recommendation_id=advice["recommendation_id"], slots=slots), replace=True)
    return len(slots)
