"""`shorts.py brand-report BRAND`: one page for whoever reports to the brand, made from the records only (state/results, state/made.jsonl, the runs' own files). It posts nothing and answers nobody.
Every number stands as times the account's usual. Sends never stand alone. What nobody read is said to be unread. Answers to viewers' questions are drafts for whoever holds the account, each from the brief's checked facts."""
import json
from datetime import date
from pathlib import Path
import core, posted

SAID = """People wrote these questions under short videos of {brand}:
{questions}

The checked facts about it, the only things you may say:
{facts}

Draft one short, friendly, true answer for each, in the language of the question, for the person who holds the account. When no fact answers it, the answer is "" . No price, no promise, no web address that is not in the facts.

Shape: {{"answers":{{"1":"the draft, or empty"}}}}"""


def told(film, home):
    """What a film was for and what a stranger said back about it, from its own run, as far as that run is still here."""
    root = home / "runs" / str(film.get("run")); state, brief = root / "batch/state.json", root / "brief.json"
    f = (core.read(state).get("films") or {}).get(film.get("slot")) or {} if state.is_file() else {}; f = f if posted.number_of(f) == str(film["id"]).rsplit("/", 1)[-1] else {}  # another story stands there by now
    b = core.read(brief) if brief.is_file() else {}
    return f, b


def number(x):
    return f"{x:g} times the usual" + (" (under about double is chance)" if 1 / posted.CHANCE < x < posted.CHANCE else "")


def rate(r):
    """Sends beside the reach they came from, against nothing: a bare count of sends says nothing."""
    return f"{1000 * r['sends'] / r['reach']:.0f} of every 1,000 who saw it sent it on (what is usual for this account nobody has read)" if isinstance(r.get("sends"), (int, float)) and posted.number(r.get("reach")) else ""


def write(brand, jobs=None, home=None):
    home = home or core.HOME; have, films = posted.rows(brand, home), posted.films(brand, home); held = posted.standing(have); out_ = [f"# {brand}: what became of the films", "", f"Written {date.today().isoformat()} from the readings on this computer.", ""]
    readings = [r for r in have if r.get("kind") == "reading" and r.get("film") in films]; ids = list(dict.fromkeys(r["film"] for r in readings)); facts, unknown = {}, []
    if not ids: return dict(status="NOTHING", reason=f"No reading of a posted film of {brand} is written down yet: adapters/results.py {brand!r} FILE")
    out_ += ["## What went out", ""]
    for i in ids:
        film = films[i]; f, b = told(film, home); facts.update({x["statement"]: x["statement"] for x in (b.get("facts") or {}).values() if isinstance(x, dict) and x.get("statement")}); mine = [r for r in readings if r["film"] == i]; last = held.get(i)
        when = next((r["went_out"] for r in mine if r.get("went_out")), None); back = f.get("said_back") or {}; guess = film.get("guess") or {}
        out_.append(f"### {film.get('title')} ({film.get('platform')}, {film.get('format')})"); out_.append("")
        out_.append(f"- Out: {when or 'nobody wrote down when'}" + (f", with {mine[-1]['others_that_day']} other posts that day" if isinstance(mine[-1].get("others_that_day"), int) else ""))
        out_.append(f"- What it was for: {b.get('campaign_goal') or 'not said'}{'. ' + b['takeaway'] if b.get('takeaway') else ''}")
        out_.append(f"- What a stranger said back before it went out: {(back.get('has') or 'nothing they remember') if back.get('noticed') else 'did not notice whose film it was' if back else 'nobody was asked'}")
        if guess: out_.append(f"- Expected before it went out: {guess.get('expects')} ({guess.get('why')})")
        if last: out_.append(f"- What happened after {str(last['days_out']) + ' days' if last.get('days_out') else last['at']}: {number(last['times'])}" + (f"; {rate(last)}" if rate(last) else ""))
        else: unknown.append(f"{film.get('title')}: " + ("only early readings so far" if any(r.get("reach") is not None for r in mine) else "nobody read its reach yet") + ("" if any(posted.usual(have, r.get("platform"), r.get("account")) for r in mine) else ", and the account's usual was never written down"))
        out_.append("")
    asked = list(dict.fromkeys(str(q).strip() for r in readings for q in r.get("questions") or [] if str(q).strip())); drafts = {}
    if asked and facts:
        try:
            import batch_jobs as J
            jobs = jobs or J.Jobs(posted.place(brand, home).with_suffix(".jobs.jsonl"))
            drafts = jobs.ask("answers", posted.slug(brand), SAID.format(brand=brand, questions="\n".join(f"{n}. {q}" for n, q in enumerate(asked, 1)), facts="\n".join("- " + x for x in facts.values())), ["answers"], kind="reader")["answers"]
        except Exception as error: unknown.append("The drafts for the questions could not be written: " + str(error)[-160:])  # the page never waits for them
    if asked:
        out_ += ["## What people asked, word for word", "", "Drafts for whoever holds the account. Nothing was answered.", ""]
        for n, q in enumerate(asked, 1): draft = str((drafts or {}).get(str(n)) or "").strip() if isinstance(drafts, dict) else ""; out_ += [f"- \"{q}\"", f"  - {draft or 'No checked fact answers this: ask the brand.'}"]
        out_.append("")
    out_ += ["## What was learned", ""]; got = posted.by_format(brand, home)
    learned = [f"- {name} ({platform}): {x['settled']} films with a settled reading, the middle one {number(x['middle_times_usual'])}, the best \"{x['best']['title']}\" {number(x['best']['times_usual'])}." + (" Its best film is worth going on with: the same people, a new want." + (" One film is a hint, so the next one has to show it." if x["settled"] < 3 else "") if x.get("winner") else "") + (f" Its last {posted.TIRED} stayed under the usual." if x.get("tired") else "")
               for (platform, name), x in got.items() if x["settled"]]
    out_ += learned or ["- Nothing yet: no film has a settled reading (72 hours or later) beside a known usual."]
    few = [f"{name}: only {x['settled']} film{'s' if x['settled'] != 1 else ''}, which proves nothing about the format" for (_, name), x in got.items() if 0 < x["settled"] < 3]
    out_ += ["", "## What cannot be said yet", ""] + [f"- {x}" for x in [*unknown, *few]] + ["- Whether anybody bought or booked because of a film: no number here shows it."]
    path = posted.place(brand, home).with_name(posted.slug(brand) + "-report.md"); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("\n".join(out_) + "\n", encoding="utf-8", newline="")
    return dict(status="WRITTEN", page=str(path), films=len(ids), settled=len(held), questions=len(asked))
