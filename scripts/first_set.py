"""What the plan says about a brand's first films: a small set before a large one, and what kind of set this order is. Local files only."""
import core

SMALL = 3  # films that are made and seen before the rest, while the brand (or its look) has no finished film on this computer
SHAPES = {  # order.json "shape": the plan's line, and what it means for whoever runs the order
    "test": "A test set: every film tries another story, so that the numbers can say later what works for this brand",
    "variations": "Variations of one film: one format, the same kind of story told again with another opening, place or turn",
    "series": "A series: one format, the same people come back in the same place",
    "stock": "Stock: films to post over many weeks, in formats that have results already",
}
ONE_FORMAT = ("variations", "series")


def shape(order, results):
    """What the user said, else: without any posted results every set is a test, with them a large order is stock."""
    return order.get("shape") or ("stock" if results and sum(n for n in (order.get("videos") or {}).values() if type(n) is int) > 10 else "test")


def look_of(cfg):
    """The look a run is drawn or bought in, as one word to compare."""
    if str(cfg.get("way") or "") == "clips": return "bought " + str(cfg.get("look") or "").strip().lower()
    grade = "high" if str(cfg.get("grade") or "").strip().lower().replace("-", " ") in ("high", "fine", "high fidelity") else "plain"
    drawn = str((cfg.get("build") or {}).get("look3d") or "")
    return f"{grade} {dict(toon='cel', pbr='pristine').get(drawn, drawn) or 'toon'}"  # "toon" stands for no look at all in the faces kept so far, so look 3 of the sheet is "cel" here; look 1 is the look kept as "pristine" before the sheet


def finished(brand):
    """The looks of this brand's finished films on this computer, one entry a film. Tests do not count."""
    out = []
    for state in (core.HOME / "runs").glob("*/batch/state.json"):
        run = state.parents[1]
        try:
            cfg = core.read(run / "batch.json") if (run / "batch.json").is_file() else {}
            if core.norm(core.read(run / "brief.json")["brand"]) == core.norm(brand) and not core.is_test(cfg):
                out += [look_of(cfg)] * sum(f.get("state") == "done" for f in core.read(state)["films"].values())
        except (OSError, ValueError, KeyError, AttributeError):
            continue
    return out


def due(order, cfg=None):
    """Why a small set comes first, in a few words, or nothing: the order is small, the user said no or left everything to the skill, or there are films already."""
    total = sum(n for n in (order.get("videos") or {}).values() if type(n) is int)
    if total <= SMALL or order.get("stop", "films") != "films" or order.get("first_set") == "no" or order.get("scripts") == "wait" or core.text(order.get("decide")) and "all" in (order.get("decide_covers") or ["all"]):
        return ""
    had = finished(order["brand"])
    if not had: return f"no film for {order['brand']} was finished on this computer yet"
    chosen = cfg and ("art_style" in cfg or "grade" in cfg or "way" in cfg)
    return "this look is new for the brand" if chosen and look_of(cfg) not in had else ""


def line(order, cfg=None):
    why, total = due(order, cfg), sum(n for n in (order.get("videos") or {}).values() if type(n) is int)
    return f"{SMALL} films first, then the other {total - SMALL}: {why}, so you see these before the rest is made. Say so if all should be made in one go." if why else ""


def told(order, cfg, out):
    """What whoever runs the order does about it, beside the next step. Nothing once the first films are there."""
    why = due(order, cfg)
    if not why or out.get("state") not in ("GO", "PARTS"): return out
    return dict(out, first_set=f"The plan promised a small set first ({why}). Bind and prepare as usual, then make only {SMALL} films: batch RUN --only with the first {SMALL} film ids of the run (of a large order: of its first part, and start no other part). "
                "Show them, ask one thing, go on or change something, and only then run batch RUN without --only and the other parts. If the user does not want this, write \"first_set\": \"no\" beside their words")
