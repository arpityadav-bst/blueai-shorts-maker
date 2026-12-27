"""How fast and how light a batch is: what each film cost, what waited for what, what an order will need, the wait for the plan's 5 hour limit,
and scripts that go to their readers as soon as a few are ready.

`largest five hours` is the most tokens this computer's logs ever show written in any five hours. It is a measure to hold an order against, never a promise:
nobody here can know when the plan's window began or what other sessions use."""
import json, re, statistics, sys, time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait as wait_for
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
import batch_film as F, batch_jobs as J, core

DRAWN = ("shots", "scene", "scene on stage")  # the jobs that draw a film for the first time
EAGER = 3  # so many finished scripts are worth a reading job of their own
LOOK = 5   # seconds between two looks for the stop file while a batch sleeps


# ---- what a film cost
def rows_of(path):
    """The rows of a log, without the lines a stop cut in two."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict): out.append(row)
    return out


def served(row, films):
    """Whom a job worked for: the films it names, the films of a format, or everybody."""
    named = [x.split("#")[0] for x in str(row.get("film")).split(",")]
    return [k for k in films if k in named] or [k for k, f in films.items() if f.get("group") == row.get("film")] or list(films)


def costs(jobs, films, writer="opus"):
    """For each film: all its tokens, the writer model's part of them, its job minutes, and from the drawing on: everything from the drawing that became the film.
    What was drawn or written after a first drawing and thrown away stands by itself. A job for several films is shared out equally."""
    out = {k: dict(tokens=0.0, writer=0.0, minutes=0.0, drawn=0.0, drawn_minutes=0.0, thrown=0.0) for k in films}
    whom = [served(r, films) for r in jobs]; at = {}
    for i, (r, who) in enumerate(zip(jobs, whom)):
        if r.get("role") in DRAWN:
            for k in who: at.setdefault(k, []).append(i)
    for i, (r, who) in enumerate(zip(jobs, whom)):
        written, minutes = (r.get("tokens_out") or 0) / max(1, len(who)), (r.get("seconds") or 0) / 60 / max(1, len(who))
        for k in who:
            c = out[k]; c["tokens"] += written; c["minutes"] += minutes; c["writer"] += written * (r.get("model") == writer)
            if k in at and i >= at[k][-1] and len(who) < max(2, len(films)): c["drawn"] += written; c["drawn_minutes"] += minutes
            elif k in at and at[k][0] <= i < at[k][-1]: c["thrown"] += written
    return out


def on_the_clock(jobs, slot):
    """Minutes from the start of a film's first job to the end of its last one, waiting included."""
    ends = [(datetime.fromisoformat(r["when"]).timestamp(), r.get("seconds") or 0) for r in jobs if slot in [x.split("#")[0] for x in str(r.get("film")).split(",")]]
    return (max(e for e, _ in ends) - min(e - s for e, s in ends)) / 60 if ends else 0


def cut(batch):
    """Jobs that began and left no answer: cut in the middle, failed, or stopped by a limit."""
    count = lambda rows: Counter((r.get("role"), str(r.get("film"))) for r in rows); began = rows_of(batch.dir / "starts.jsonl")
    first = min((r.get("when", "") for r in began), default=""); lost = count(began) - count(r for r in rows_of(batch.dir / "jobs.jsonl") if r.get("when", "") >= first)
    return [f"- {n} times {role} for {film}" for (role, film), n in lost.items()]


def report(batch, jobs, films):
    """The lines of the report. Films of an earlier sitting are counted too: their jobs lie in the same log."""
    if not jobs or not films:
        return []
    got = costs(jobs, batch.s["films"], getattr(batch.jobs, "models", J.MODELS).get("writer")); done = [f["slot"] for f in films]; total = sum(got[k]["tokens"] for k in done)
    out = ["", "## What each film cost", "", "Tokens are what all models wrote. Job minutes are work, not waiting. \"From the drawing on\" begins with the drawing that became the film.", ""]
    out += [f"- {k}: {c['tokens']:,.0f} tokens ({c['writer'] / max(1, c['tokens']):.0%} by the writer model), {c['minutes']:.0f} job minutes, {on_the_clock(jobs, k):.0f} minutes on the clock; from the drawing on {c['drawn']:,.0f} tokens and {c['drawn_minutes']:.0f} job minutes"
            + (f"; thrown away before that {c['thrown']:,.0f} tokens" if c["thrown"] >= 1 else "") for k, c in ((k, got[k]) for k in done)]
    out.append(f"- A finished film on average: {total / len(done):,.0f} tokens.")
    if batch.s.get("estimate"): out.append(f"- Said before it started: {batch.s['estimate']}")
    return out


def lately(home, brand):
    """What the last ten finished films of this brand cost, films of tests left out: (tokens, job minutes) of the middle one."""
    rows = []
    for path in (Path(home) / "runs").glob("*/batch/state.json"):
        root = path.parents[1]
        try:
            if core.read(root / "brief.json")["brand"] != brand or (root / "batch.json").is_file() and core.is_test(core.read(root / "batch.json")): continue
            films = core.read(path)["films"]; jobs = rows_of(path.parent / "jobs.jsonl"); done = [root / "films" / (k + ".mp4") for k, f in films.items() if f.get("state") == "done"]
            done = [p for p in done if p.is_file()]
            rows += [(p.stat().st_mtime, sum(j["tokens_out"] for j in jobs) / len(done), sum(j["seconds"] for j in jobs) / 60 / len(done)) for p in done if jobs]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    last = sorted(rows)[-10:]
    return (statistics.median(t for _, t, _ in last), statistics.median(m for _, _, m in last)) if last else None


def largest(home):
    """The most tokens written in any five hours of this computer's logs. A copied run brings its old rows with it: each row counts once."""
    seen = {}
    for path in (Path(home) / "runs").glob("*/batch/jobs.jsonl"):
        for r in rows_of(path):
            try: seen[(r["when"], r["role"], str(r.get("film")), r["tokens_out"])] = datetime.fromisoformat(r["when"]).timestamp()
            except (KeyError, ValueError, TypeError): continue
    rows = sorted((t, k[3]) for k, t in seen.items()); best = total = first = 0
    for t, n in rows:
        total += n
        while t - rows[first][0] > 5 * 3600: total -= rows[first][1]; first += 1
        best = max(best, total)
    return best


def estimate(home, brand, films):
    """One line on what so many films will need, or nothing when this brand has no finished film here."""
    one = lately(home, brand) if films else None
    if not one:
        return ""
    return (f"{films} film{'s' * (films > 1)}: about {one[0] * films:,.0f} tokens written and {one[1] * films:.0f} job minutes, by the middle of this brand's last finished films. "
            f"The most this computer ever wrote in five hours is {largest(home):,.0f}.")


# ---- what waited for what
def waited(film, what, seconds):
    if F.STEPS and seconds >= 1:
        with F.WRITE, open(F.STEPS, "a", encoding="utf-8") as log:
            log.write(json.dumps(dict(at=datetime.now().isoformat(timespec="seconds"), film=film["slot"], idea=film.get("tries"), wait_for=what, lasted=round(seconds, 1))) + "\n")


@contextmanager
def turn(film, what, lock):
    """A film stands in line for `lock`. How long is written down."""
    t = time.time()
    with lock:
        waited(film, what, time.time() - t); yield


# ---- the plan's 5 hour limit
def reset(said, now=None):
    """The moment a message like "You've hit your 5-hour limit, resets 9:50pm (Asia/Kolkata)" names, or None. Only the 5 hour limit, and only the next six hours."""
    found = re.search(r"5.?hour (?:rate )?limit.*?resets\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*([ap])\.?m\.?(?:\s*\(([^)]+)\))?", str(said), re.I | re.S)
    if not found or not 1 <= int(found[1]) <= 12:
        return None
    try:
        from zoneinfo import ZoneInfo
        zone = ZoneInfo(found[4].strip()) if found[4] else None
    except Exception:  # no list of time zones on this computer: the plan names the hour of the place the user is in
        zone = None
    now = (now or datetime.now().astimezone()).astimezone(zone)
    at = now.replace(hour=int(found[1]) % 12 + 12 * (found[3].lower() == "p"), minute=int(found[2] or 0), second=0, microsecond=0)
    if at < now: at = now if now - at < timedelta(minutes=10) else at + timedelta(days=1)
    return at if at - now <= timedelta(hours=6) else None


def sleeps(batch, nap=time.sleep, clock=lambda: datetime.now().astimezone()):
    """After a batch paused: True when it slept until the 5 hour limit was over and shall go on. It keeps its lock while it sleeps, and the stop file ends the sleep.
    When it woke once and not one job was finished since, it ends as every pause does: nothing here hammers at a closed door."""
    why = getattr(batch, "limited", None)
    if not batch.build["wait_on_limit"] or not batch.paused or getattr(why, "kind", "") != "hours":
        return False
    count = len(rows_of(batch.dir / "jobs.jsonl"))
    until = reset(str(why), clock())
    if not until or count == getattr(batch, "woke_at", -1):
        return False
    until += timedelta(minutes=1); batch.s["waits_until"] = until.isoformat(timespec="minutes"); batch.save()
    print(f"The plan's 5 hour limit is reached. The batch sleeps until {until:%H:%M} and goes on by itself. To end it: make the file runs/{batch.root.name}/batch/stop", file=sys.stderr, flush=True)
    stopped = False
    while clock() < until and not stopped:
        nap(LOOK); stopped = (batch.dir / "stop").is_file()
    batch.s.pop("waits_until", None); batch.save()
    if stopped:
        return False
    batch.stop, batch.paused, batch.limited, batch.seen, batch.woke_at = "", False, None, {}, count
    batch.note("decisions.jsonl", film="all", about="the plan's 5 hour limit", decision="waited and went on", reason=str(why)[:300])
    return True


# ---- scripts wait less for each other
def eager(batch, films, send):
    """As `settle`, but no script waits for the slowest one: as soon as three are written, or nobody else is writing, they go to their readers together."""
    todo, writing, reading, ready = [f for f in films if f["state"] in ("script", "read")], {}, {}, []
    with ThreadPoolExecutor(batch.lanes) as pens, ThreadPoolExecutor(batch.lanes) as eyes:
        while True:
            for f in [f for f in todo if not batch.stop and not batch.held(f)]:
                todo.remove(f)
                if f["state"] == "script": writing[pens.submit(batch.one_script, f)] = f
                elif f["state"] == "read": ready.append(f)
            while ready and not batch.stop and (len(ready) >= EAGER or not writing):
                some, ready = ready[:batch.chunk], ready[batch.chunk:]; reading[eyes.submit(batch.reading, some, send)] = some
            if not writing and not reading and (batch.stop or not todo):
                return
            if not writing and not reading: time.sleep(.5); continue  # these wait for a setting another film or run is drawing
            for job in wait_for([*writing, *reading], timeout=1 if todo else None, return_when=FIRST_COMPLETED).done:
                if job in writing:
                    job.result()
                    f = writing.pop(job)
                    if f["state"] == "read": ready.append(f)
                    elif send: send([f] if f["state"] == "build" else [])  # a mending that failed: the script before it goes on. A film that is given up is told too: others may wait for it
                else: reading.pop(job); todo += job.result() or []
