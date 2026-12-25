"""How a look can be made and what it costs: the standing looks beside the ones this skill draws, and one line for every recommended format.
Two makers are bought by the batch itself (references/makers.json, "batch"). Every other maker is "by hand-in only": the clips are made elsewhere and handed in as files."""
import sys
from pathlib import Path

import core

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "adapters"))
STANDING = {"anime": ("anime",), "hand-painted anime": ("anime",), "realistic": ("real footage", "photos"), "ultra realistic": ("real footage",), "3d glossy": ("3d glossy",)}  # always shown, each with the labels a scout would have seen it under
DRAWN = {"3d plain": "drawn here in three.js, no extra cost", "3d glossy": "drawn here in three.js as high fidelity, no extra cost"}
LIKE = {"real footage": "realistic", "photos": "realistic"}  # a scout's label, as the look a maker is listed for


def ways(look, films, formats=1):
    """(the maker the batch buys this look from with the whole order's cost, or None; the makers that are only handed in, each with its cost)."""
    import fal_media as M, makers
    table = [r for r in makers.load() if r["kind"] == "clip" and LIKE.get(look, look) in r["looks"]]
    good = next((r for r in table if r.get("batch") == "good"), None)
    price = M.cost(films, formats, maker=M.FINE)["usd"] if good else None
    return (f"{good['name']} on {good['place']}, about {price:.0f} US dollars for {films} film{'s' * (films != 1)}" if good else None,
            [f"{r['name']} on {r['place']}: made by hand-in only, {makers.film_cost(r, films)}" for r in table if not r.get("batch") and (r.get("usd_second") or r.get("credits_10s"))])


def standing(films, formats, seen, samples=()):
    """Every bought look that is always offered: whether this search saw it working, who makes it and for how much, whether a sample may be shown."""
    out = []
    for look, labels in STANDING.items():
        buys, by_hand = ways(look, films, formats); there = [x for x in labels if x in (seen or [])]
        out.append(dict(look=look, seen=f"seen working in this search{'' if look in there else ' (as ' + there[0] + ')'}" if there else "not seen in this search", maker=buys or "by hand-in only", by_hand=by_hand, sample=look in samples))
    return out


def of_run(folder):
    """How many films and formats the order of a run holds, and the looks its search saw working."""
    folder = Path(folder); read = lambda n: core.read(folder / n) if (folder / n).is_file() else {}
    request, agreed, advice = read("request.json"), read(".work/agreed.json").get("order") or {}, read(".work/advice.json")
    films = sum(len(r) for r in (request.get("platforms") or {}).values()) or sum((agreed.get("videos") or {}).values()) or 1
    return films, int(agreed.get("formats") or min(films, 3)), advice.get("looks_seen_working") or []


def said(run, results):
    """For `recommend`: what each format's watched clips look like and how this order would make that look. The user chooses, three.js is always there."""
    import order
    films, formats, _ = of_run(run.root); out = []
    for platform, sources in results.items():
        for rows in sources.values():
            for r in rows:
                looks = [x for x in (r["look"] if isinstance(r.get("look"), list) else [r.get("look")]) if x and x != "mixed"]
                if not looks:
                    if r.get("look"): out.append(f"{platform}, {r['format']}: its watched clips have no one look; in three.js, no extra cost")
                    continue
                buys, by_hand = ways(looks[0], films, formats); drawn = DRAWN.get(looks[0])
                made = drawn or (f"we would make it with {buys}; or in three.js, no extra cost" if buys else f"{by_hand[0]}; or in three.js, no extra cost" if by_hand else "no maker of ours is listed for it; in three.js, no extra cost")
                out.append(f"{platform}, {r['format']}: its watched clips are {' and '.join(looks)}; {made}")
    kept = str(order.noted(run.req["brand"], "batch").get("art_style") or "").strip()
    return dict(formats=out, brand="A brand's films in one look read as one brand." + (f" Its kept look is: {kept[:120]}." if kept else " It has no kept look yet.") + " The user chooses.") if out else {}
