"""Parts of one large order, and orders of one brand, may work side by side. What they share is kept here:
the lock of a setting while its first film is drawn, the seal over the brief's facts, and the titles this brand already has elsewhere."""
import json, re, time
from contextlib import contextmanager
from pathlib import Path
import batch_past, core, ledger

LOCK, PAUSE = "first.lock", 2.0


def holder(batch, home):
    """The other run that is making this setting right now, or nothing. The computer frees the lock when that run's batch ends, however it ends."""
    path = home / LOCK
    if not path.is_file() or not ledger.busy(path):
        return ""
    with path.open("rb", buffering=0) as fd:
        fd.seek(1); name = fd.read(200).decode("utf-8", "replace").strip()  # the first byte is the locked one
    return "" if name == batch.root.name else name or "another run"


def glance(batch):
    """A batch that only waits still hears its stop file."""
    if (batch.dir / "stop").is_file():
        batch.save()


@contextmanager
def alone(batch, home):
    """This setting for this run alone while its first film, its board or its bought sheets are made: a sister part waits, then uses what was made.
    Gives False when the batch was stopped while it waited."""
    home.mkdir(parents=True, exist_ok=True)
    got = said = None
    while not batch.stop:
        got = ledger.grab(home / LOCK)
        if got:
            break
        if not said:
            said = holder(batch, home) or "another run"
            batch.note("decisions.jsonl", film=home.name, about="setting", decision="waits", reason=f"runs/{said} is making this setting now. This run uses it as soon as it is kept")
        glance(batch); time.sleep(PAUSE)
    try:
        if got:
            got.seek(1); got.truncate(); got.write(batch.root.name.encode()); got.flush()
        yield bool(got)
    finally:
        if got:
            got.close()


# ---- the facts a run was bound to
def facts_id(brief):
    """A seal for every fact and one for the never-list, so a change can be named. Pictures and clips are not in it: adding one is wanted."""
    facts = brief.get("facts") or {}
    rows = facts.items() if isinstance(facts, dict) else enumerate(facts, 1)
    return {**{f"fact {k}": core.digest(v)[:16] for k, v in rows}, "the never-list": core.digest(brief.get("no_go") or [])[:16]}


def moved(root, brief, film=None):
    """The facts that changed or were taken out since this film's script was written (its "sealed"), or since the run was bound. A new one hurts no film that is made already."""
    page = Path(root) / "binding.json"; had = (film or {}).get("sealed") or (core.read(page).get("facts_id") if page.is_file() else None) or {}; now = facts_id(brief)
    return [f"{k} {'was taken out' if k not in now else 'changed'}" for k in had if had[k] != now.get(k)]


def facts(root, brief):
    """What changed in the brief's facts since this run was bound, in words, or nothing. A changed brief is checked again before anything is made from it."""
    had = core.read(root / "binding.json").get("facts_id")
    if not had:
        return "bound before the facts seal: not compared"
    now = facts_id(brief)
    moved = [f"{k} {'is new' if k not in had else 'was taken out' if k not in now else 'changed'}" for k in [*had, *(k for k in now if k not in had)] if had.get(k) != now.get(k)]
    if not moved:
        return ""
    try:
        core.Run(root.name).bi("brief")
    except Exception as error:
        raise ValueError(f"The brief changed since this run was bound ({', '.join(moved[:8])}) and does not pass its check now: {str(error)[:400]}")
    return f"changed since this run was bound: {', '.join(moved[:20])}. The brief was checked again and passed"


# ---- titles
def plain(title):
    return " ".join(re.findall(r"\w+", re.sub(r"#\S+", " ", str(title)).lower()))


def titles(root, brand):
    """The titles this brand already has outside this order: its earlier runs on this computer, the newest first, and the team's list. A test's films never go out, so theirs are free."""
    rows, states = [], (root.parent).glob("*/batch/state.json")
    for state in sorted(states, key=lambda p: p.stat().st_mtime, reverse=True):
        run = state.parents[1]
        try:
            if run == root or core.read(run / "brief.json")["brand"] != brand or (run / "batch.json").is_file() and core.is_test(core.read(run / "batch.json")):
                continue
            rows += [str(f["post"]["title"]) for f in core.read(state)["films"].values() if (f.get("post") or {}).get("title")]
        except (OSError, KeyError, ValueError, AttributeError):
            continue
    return list(dict.fromkeys(rows + [str(r["title"])[:100] for r in batch_past.team_rows(brand) if str(r.get("title") or "").strip()]))
