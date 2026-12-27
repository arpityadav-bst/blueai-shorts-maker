"""Where the cause of a remark sits, and who mends it there ("build": {"route": true}).

  join      the last seconds of a film that lands on a real clip: it is landed the softer way, or on a clip that viewers like better
  caption   words that are only written: they stand longer, then the line itself is written anew. Nothing is drawn
  length    a beat without a voice that is too long or over too fast: the shot writer gives it another length
  figures   how a person, the place or the product itself is drawn: the setting's own list (remarks.md), no film can change it
  staging   everything else: the shot writer, as ever

`cause` decides by rule from what the code knows, the first rule that fits. Each mender has its own count, so a small cure never uses up a redraw.
Nothing here knows any brand, format or film."""
import re
from datetime import date
from pathlib import Path
import core, batch_guard, batch_jobs as J, batch_landing as L, batch_remarks as M

CAUSES = ("join", "caption", "length", "figures", "staging")
TURNS = dict(hold=1, line=1, length=1, join=1)
AWAY = r"\b(leaves?|swip\w*|scroll\w*)\b"
REAL = re.compile(r"\breal (life )?(video|footage|clip|film|recording|shots?|place|people)\b|\blive action\b", re.I)
END = re.compile(r"\b(at|in|near|towards) (the )?(very )?end\b|\blast (few )?seconds?\b", re.I)
TURN = re.compile(r"\b(turns?|turned|chang(e|es|ed)|becomes?|became|cuts?|switch\w*|jumps?|sudden\w*|an? ad|advert\w*|commercial|swip\w*)\b", re.I)
GONE = re.compile(r"\bgone before\b|\b(could not|couldn't|did not|didn't|no time to|before i( could)?|not) (even )?(finish(ed)? )?(read|reading|catch|caught)\b|\bin time\b", re.I)
WORDS = re.compile(r"\b(words?|lines?|texts?|captions?|sentences?|subtitles?|read|reads|reading|writing|written)\b", re.I)
SLOW = re.compile(r"\b(little|nothing)( new| much| really)? (is )?happen(s|ing)\b|\b(several|many|\d+) (\w+ )?(wordless|silent|empty|quiet) seconds\b|\b(slow|slowly|bored|boring|dull|dragg?(s|ed|ing)?|itchy|impatient|waver\w*)\b|\b(too|so|runs?|very|quite|feels?|felt) long\b|\blong (walk|stretch|time|silence|part|wait|pause|moment)\b|\bfor (too|so) long\b|" + AWAY, re.I)
FAST = re.compile(r"\bover before\b|\btoo (fast|quick|quickly|short)\b|\bgone before\b|\b(more|longer) time\b|\bmissed (it|that|this)\b", re.I)
DRAGS = re.compile(r"\b(nothing|little|less)( \w+){0,4} (new|happen\w*|to watch|changes?|movement)\b|\bfor (too|so) long\b|\btoo long\b|\blong stretch(es)?\b|\b(almost|nearly|barely|only) (\w+ )?(still|motionless|unchang\w*|moves?|unmoving)\b"
                   r"|\bstands? still\b|\b(sits?|stands?|stays?|waits?|lies|held|holds?) (\w+ )?(still|frozen|without moving|unchang\w*)\b|\brepeat(s|ed|ing)? (the same|a single|a point|one|itself)\b|\bagain and again\b|\bsame\b.{0,60}\b(again|already|return\w*|keeps?|twice|several times)\b"
                   r"|\b(slow|dull|boring|bored|dragging|wordless)\b", re.I)  # "pace": somebody watched and waited. Held against 330 remarks of viewers: it finds 36 of the 40 that said so and takes one other for one. It was written with them at hand, so new words will be missed
FAULTY = re.compile(r"\b(through|float\w*|in (the )?(mid)?air|hover\w*|above the (ground|floor)|cut off|missing|odd|weird|strange\w*|wrong|broken|looks? (like|as if)|backwards?|sideways|upside)\b", re.I)  # how something is drawn, not how long it stands
DRAWN = re.compile(r"\b(body|bodies|torso|faces?|heads?|hands?|arms?|legs?|foot|feet|fingers?|thumbs?|necks?|eyes?|mouths?|teeth|skin|hair|beards?|bearded|moustache|dress(es)?|shirts?|sleeves?|cloth(es|ing)?|skirts?|trousers|shoes?|figures?|dolls?|"
                   r"animals?|dogs?|cats?|birds?|trees?|bush(es)?|plants?|leaves|flowers?|grass|houses?|buildings?|walls?|roofs?|windows?|doors?|rocks?|hills?|father|mother|older|younger|child|kid)\b", re.I)
MISSING = re.compile(r"\b(missing|headless|disappear\w*|vanish\w*|without (a |his |her |its )?(head|face|legs?|arms?|hands?|body)|no (head|face|legs?|arms?|hands?|body))\b", re.I)
LOOKS = re.compile(r"\blook(s|ed|ing)? (like|as if|odd|wrong|strange|weird|broken|unfinished|old|young|fake|cheap|creepy)\b|\breads? (like|as)\b|\bshows? through\b|\bholes?\b|\bbuilt (from|on|of)\b|\bdrawn\b|\bshaped?\b|\bends? in\b|\bmissing\b|\bmelt\w*\b|\bsame (face|body|size)\b|\brude\b", re.I)
SPOT = re.compile(r"\b(behind|beside|above|below|under|in front)\b", re.I)  # only says which one is meant, when the remark is that it looks like something else
LIKE = re.compile(r"\blook(s|ed)? like (a|an|two|three|some|something)\b", re.I)
PROP = re.compile(r"\b(giant|huge|enormous)( \w+){0,2} (hands?|finger\w*|arms?|faces?|heads?)\b|\b(owner|whose|no sign|swallow\w*|merg\w*|belongs? to nobody|stretch\w*|touching)\b", re.I)  # one shot made it so, not the setting
STANDS = re.compile(r"\b(hid(es?|den|ing)|cover(s|ed|ing)?|overlap\w*|block(s|ed|ing)?|bottom edge|far away|too (far|small|big|large|close)|small in|tiny|sideways|upside|turned|float\w*|lands?|touch\w*|rests?|lying|stands? (in|on|at)|stiff\w*|pose[sd]?|moves?|moving|walk\w*|cut off)\b", re.I)
COST = dict(join="the real clip joined on again: nothing is drawn, a minute", caption="the written line stands longer or is written anew: nothing is drawn, a minute", length="another length for the silent beat: one job of the shot writer",
            figures="nothing in this film can change how the setting draws people and places: it is on the setting's list", staging="one more redraw of the beats it is about")


def on(batch):
    return bool((getattr(batch, "build", None) or {}).get("route"))


# ---- the cause, by rule
def said(x):
    """What was said, without what another reader advised, where it was, and why it stayed."""
    return re.split(r"\. (?:Where|Do): ", M.text(x).split(M.STAYED)[0])[0]


def beat_of(x, beats):
    """The beat a remark is about: the one that holds most of its seconds, else the one it names."""
    one = M.record(x, beats); a, z = one.get("now") or (one["from_s"], one["to_s"])  # now: where its seconds lie since a line before them became shorter or longer
    if a is None: return beats[one["beat"] - 1] if one["beat"] and one["beat"] <= len(beats) else None
    held = lambda b: min(b["end_s"], max(z, a + .05)) - max(b["start_s"], a)
    best = max(beats, key=held, default=None)
    return best if best and held(best) > 0 else None


def quoted(words, beats):
    """The silent beat whose written words a remark repeats: three in a row, or all of a shorter line."""
    plain = lambda t: re.findall(r"\w+", str(t or "").lower()); have = " " + " ".join(plain(words)) + " "
    for b in beats:
        line = plain(b.get("written")) if not b.get("say") else []; n = min(3, len(line))
        if n > 1 and any(" " + " ".join(line[i:i + n]) + " " in have for i in range(len(line) - n + 1)): return b
    return None


def unread(words, beats):
    """The silent beat with written words, for a remark that they could not be read when no second was named: the first beat when it is about the start, else the only one there is."""
    own = [b for b in beats if b.get("written") and not b.get("say")]
    if not own or not WORDS.search(words) or not GONE.search(words) and not FAST.search(words): return None
    return own[0] if len(own) == 1 or own[0] is beats[0] and re.search(r"\b(start|beginning|opening|first)\b", words, re.I) else None


def cause(x, beats, end=None, long=None, pace=False):
    """One of CAUSES. end: the second at which the drawn part of a landed film ends, long: the whole film's length."""
    words, one, beat = re.sub(r"\bread(s|ing)? (like|as)\b", "looks like", said(x), flags=re.I), M.record(x, beats, long), beat_of(x, beats); mute = beat if beat and not beat.get("say") else None; at = (one.get("now") or [one["from_s"]])[0]
    if end and (at is not None and (at >= end - .1 or re.search(AWAY, words, re.I) and long and at >= long - 4.5) or REAL.search(words) and TURN.search(words) and (at is None or at >= end - 6) or at is None and (REAL.search(words) or END.search(words) and TURN.search(words))):
        return "join"
    if mute and mute.get("written") and WORDS.search(words) or quoted(words, beats) or not beat and unread(words, beats):
        return "caption"
    if mute and (SLOW.search(words) or FAST.search(words) or pace and (one["said_by"] or 0) > 1 and DRAGS.search(words) and not FAULTY.search(words)):  # these words also stand in what one person said of a wait that works, or of how something is drawn
        return "length"
    if at is not None and DRAWN.search(words) and MISSING.search(words):  # a part that is not there at a named second: that shot is redrawn first, a setting's list cures no film that is going out
        return "staging"
    if DRAWN.search(words) and LOOKS.search(words) and not STANDS.search(words) and not PROP.search(words) and (not (spot := SPOT.search(words)) or LIKE.search(words) and DRAWN.search(words).start() < spot.start()) and not M.starts(x, "Hard to follow"):
        return "figures"
    return "staging"


def sort(rows, beats, end=None, long=None, drawer="", film=None, pace=False):
    """The same remarks with their cause written in. drawer: "stage" when the film is coded and draws its own people, "scene" when it is coded on a kept stage: a coder changes lengths like everything else, and the people only when they are their own.
    film: a cheap cure that was used up and did not help is followed by a redraw ("spent" says which one it was)."""
    out = [dict(M.record(x, beats, long), sits_in=cause(x, beats, end, long, **({"pace": True} if pace else {}))) for x in rows]
    out = [dict(x, sits_in="staging") if drawer and x["sits_in"] == "length" or drawer == "stage" and x["sits_in"] == "figures" else x for x in out]
    return [dict(x, sits_in="staging", spent=x["sits_in"]) if film and (x["sits_in"] == "caption" and not left(film, "line") or x["sits_in"] == "length" and not left(film, "length")) else x for x in out]


def label(batch, film, rows):
    """Reader cause_label: one cheap reader names each cause as well. It stands beside the rule's and changes nothing."""
    if "cause_label" not in batch.build["readers"] or not rows: return rows
    try:
        got = batch.jobs.ask("cause label", film["slot"], "Viewers said this about a short film:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(M.texts(rows), 1)) + "\n\nWhere does the cause of each sit? join: the change to a real clip at the end. caption: words that are only written on the picture. length: a silent part too long or too short. "
                             'figures: how a person, the place or the product itself is drawn. staging: anything else (who does what, where they stand, what is hidden, the sound).\n\nShape: {"causes":{"1":"one of the five words"}}', ["causes"], kind="reader", blind=True)["causes"]
        return [dict(x, label=str(got.get(str(i)) or "").strip().lower()) for i, x in enumerate(rows, 1)]
    except (J.Limit, J.Stop): raise
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault="Nobody labelled the causes, nothing depends on it: " + str(error)[-200:]); return rows


# ---- the menders
WAIT = "\n\nA wait that the story or a joke needs stays as long as it is, also when it was called slow: then leave its number out of \"seconds\". When you are not sure, it stays: a little slow is better than a joke nobody gets."


def left(film, what):
    return film.setdefault("turns", {}).get(what, 0) < TURNS[what]


def did(film, what, how):
    """Counted and written down: a remark that stays says what was tried."""
    film["turns"][what] = film.setdefault("turns", {}).get(what, 0) + 1; film.setdefault("tried", []).append(dict(sits_in=dict(hold="caption", line="caption").get(what, what), how=how))


def tried(film, *where):
    return "; ".join(x["how"] for x in film.get("tried") or [] if x["sits_in"] in where)


def redrawn(film, rows, answer=None):
    """A redraw is something that was tried, too: which beats, and what the shot writer said to each remark."""
    beats = ", ".join(map(str, film.get("redone") or [])); film.setdefault("tried", []).append(dict(sits_in="staging", how="redrawn" + (f" (beat {beats})" if beats else "")))
    said_to = {}
    for a in answer if isinstance(answer, list) else []:
        n = re.search(r"\d+", str(a.get("n") or "")) if isinstance(a, dict) else None
        if n: said_to[int(n[0])] = " ".join(str(a.get("answer") or "").split())[:200]
    moved = beats or film.pop("redone_things", False) or answer is None  # a coder says what it did in words of its own
    for i, x in rows: trail(film, x, ("redrawn" + (f", beat {beats}" if beats else "") if moved else "sent to the shot writer, who changed no beat for it") + (f". Its maker: {said_to[i]}" if said_to.get(i) else ""))


def leave(film, rows):
    """The remarks that stay, with their reason: they are in the report also when no later viewer says them again."""
    for x in rows: trail(film, x, "left. " + str((film.get("why_left") or {}).get(M.text(x)) or "No reason was given"))


def trail(film, x, what):
    """One line for every remark of every version: what was done about it. The report prints the ones nobody repeated; none is lost because a later viewer did not say it."""
    film.setdefault("trail", []).append(dict(text=M.text(x), of=len(film.get("seen") or []) - 1, what=what))


def list_of(batch, home):
    """Where a setting keeps what viewers said of its people and place. A test run never writes into a shared setting: its list lies in the run."""
    return batch.dir / f"remarks-{home.name}.md" if core.is_test(batch.cfg) else home / "remarks.md"


def to_setting(batch, film, home, lines):
    home = home.with_name(home.name.split("@v")[0])  # a film on an older version: what is mended is the newest one
    path = list_of(batch, home); have = path.read_text(encoding="utf-8") if path.is_file() else "# What viewers said about how these people and this place are drawn\n\nMended by `shorts.py setting RUN FORMAT --mend`, never by a film.\n\n"
    new = [x for x in dict.fromkeys(" ".join(str(x).split())[:400] for x in lines) if not any(x in row for row in have.splitlines() if row.startswith("- "))]  # what an earlier mending was about does not count: it is said again
    if new:
        with batch.lock: path.parent.mkdir(parents=True, exist_ok=True); path.write_text(have + "".join(f"- {date.today()} {batch.root.name}/{film['slot']}: {x}\n" for x in new), encoding="utf-8", newline="")


LINE = """This line stands written on a silent picture of a short film, for {seconds:.1f} seconds:

"{line}"

What the picture shows: {show}
What viewers said about it:
{fix}

Write it anew, in the same language and script, so that somebody who just arrived gets it at once: fewer words, the plainest ones, the one thing they must know. Keep every fact and name as it is, add none. When it was gone too soon, it must become shorter.

Shape: {{"written":"the new line"}}"""


def wrong(batch, film, beat, new):
    """Why a written line that was made anew may not stand on the picture, or nothing: the same two checks a spoken one gets."""
    import batch_after as A, batch_judge as V
    fault = V.wording([dict(written=new)], batch.brief["brand"], "en")
    if fault: return fault
    seen = batch.jobs.ask("new line true", film["slot"], A.TRUE.format(more="", aloud="", facts="\n".join("- " + str(f["statement"]) for f in (batch.brief.get("facts") or {}).values()), never="; ".join(map(str, batch.brief.get("no_go") or [])) or "nothing", old=beat["written"], new=new, show=beat["show"]), ["fine", "problem"], kind="reader", blind=True)
    return "" if J.yes(seen["fine"]) else "the fact checker refused it: " + str(seen["problem"])[:160]


def caption(batch, film, rows, held):
    """Longer first, then another line. Returns the remarks it did something about."""
    if not held and left(film, "hold"):
        film["held"] = True; did(film, "hold", "the written words stand for their whole beat"); return rows
    beats = [b for b in film["beats"] if b.get("written") and not b.get("say")]; mine = [(beat_of(x, film["beats"]) if beat_of(x, film["beats"]) in beats else quoted(said(x), film["beats"]) or unread(said(x), film["beats"]), x) for x in rows]
    beat = next((b for b, _ in mine if b), None)
    if not left(film, "line"): return []
    if not beat: did(film, "line", "the words stand for their whole beat already, and nobody could tell which line was meant"); return []
    got = str(batch.jobs.ask("line again", film["slot"], LINE.format(seconds=beat["end_s"] - beat["start_s"], line=beat["written"], show=beat["show"], fix="\n".join("- " + said(x) for b, x in mine if b is beat)), ["written"])["written"]).strip()
    if not got or got == beat["written"] or len(got.split()) > len(beat["written"].split()) + 1: did(film, "line", f'no better line was found than "{beat["written"]}"'); return []
    fault = wrong(batch, film, beat, got)
    if fault: did(film, "line", f'the line stayed, a new one could not be used ({fault})'); return []
    film.pop("key", None); film.pop("post", None)  # its strangers are asked about the words that stand there now, and the title is written from them
    did(film, "line", f'the written line "{beat["written"]}" became "{got}"'); beat["written"] = got; return [x for b, x in mine if b is beat]


def softer(batch, film):
    """The next thing to try at the end: the join that leads in, then a clip that viewers put before this one. Returns whether anything changed."""
    if not left(film, "join") or not film.get("landed"): return False
    if film["landed"] != "lead":
        film["landing"] = "lead"; did(film, "join", "the sound leads into the real clip and the name comes later"); return True
    page = batch.root / "brief-more.json"; order = (core.read(page).get("clip_order") or []) if page.is_file() else []; mine, have = film.get("lands_on"), batch.clips[film["platform"]]
    better = next((k for k in order[:order.index(mine)] if k in have), None) if mine in order else None
    if not better: return False
    film["lands_on"] = better; did(film, "join", f"it lands on {better} in place of {mine}"); return True


def both_ways(rows, beats, pace=False):
    """Remarks on the same silent beat, one that it drags and one that something in it is over too fast, are one matter: the beat is too long for what happens in it. The dull one is said first."""
    return sorted(rows, key=lambda x: not (SLOW.search(said(x)) or pace and DRAGS.search(said(x))))


def lengths(film, way, rows, pace=False, keep=""):
    """New lengths for the silent beats that viewers found too long or over too fast: {number: seconds}. The new steps lie in the desk and are played once the beats have their new times."""
    beats = {b["n"]: b for x in rows if (b := beat_of(x, film["beats"])) and not b.get("say")}
    if not beats or not hasattr(way, "lengths") or not left(film, "length"): return {}
    new = {k: v for k, v in way.lengths("\n".join("- " + M.text(x) for x in both_ways(rows, film["beats"], pace)) + keep, sorted(beats)).items() if k in beats and abs(v - (beats[k]["end_s"] - beats[k]["start_s"])) > .1}
    did(film, "length", ", ".join(f"beat {k} from {beats[k]['end_s'] - beats[k]['start_s']:.1f} to {v:.1f} s" for k, v in new.items()) or "the shot writer kept the length"); return new


def handed_on(rows, answers):
    """The shot writer may say that a remark sits elsewhere: {"n": 2, "cause": "length"}. Those remarks with their new cause."""
    out = []
    for a in answers if isinstance(answers, list) else []:
        n = re.search(r"\d+", str(a.get("n") or "")) if isinstance(a, dict) else None; where = str((a or {}).get("cause") or "").strip().lower() if isinstance(a, dict) else ""
        if n and where in CAUSES[:4] and 0 < int(n[0]) <= len(rows): out.append(dict(M.record(rows[int(n[0]) - 1]), sits_in=where))
    return out


def mend(batch, film, way, home, rows, again):
    """Every remark that is no matter of staging goes to its own mender. `again()` writes the captions anew. Returns (whether anything changed, new lengths of beats, the remarks no cheap cure did anything about: they go to the shot writer)."""
    by = {k: [x for x in rows if x["sits_in"] == k] for k in CAUSES}; done = {}; why = film.setdefault("why_left", {})
    def safe(what, do, nothing):  # a cheap cure that fails never costs the film or the other mendings
        try: return do()
        except (J.Limit, J.Stop): raise
        except Exception as error:
            batch.note("faults.jsonl", film=film["slot"], fault=f"Could not mend at its cause ({what}): " + str(error)[-300:])
            did(film, dict(caption="line").get(what, what), "a mending was started and failed"); return nothing
    if by["figures"]:
        row = core.look_of(film)  # said of a film in a look: whoever mends the setting must know it, the people may be right as they are drawn plain
        to_setting(batch, film, home, [(f"(said of a film shown in the look {row['name']}: {row['seen']}) " if row and row["id"] in core.OWN_FRAME else "") + M.text(x) for x in by["figures"]])
        for x in by["figures"]: why[M.text(x)] = "it is about how the setting itself draws people and places, which no single film can change: it is on that setting's list now, for `setting RUN FORMAT --mend`"
    if by["caption"]:
        done["caption"] = safe("caption", lambda: caption(batch, film, by["caption"], bool(film.get("held") or getattr(batch, "up", None))), [])
        if done["caption"]: again()
    if by["join"]: done["join"] = by["join"] if safe("join", lambda: softer(batch, film), False) else []
    new = safe("length", lambda: lengths(film, way, by["length"], *((True, batch_guard.keep(batch, film) + WAIT) if batch.build.get("pace") else ())), {}) if by["length"] else {}
    if by["length"] and not new and left(film, "length"): did(film, "length", "no silent beat could be found for it")
    done["length"] = [x for x in by["length"] if (beat_of(x, film["beats"]) or {}).get("n") in new]
    changed = bool(done.get("caption") or done.get("join"))
    for k in ("caption", "join", "length"):
        for x in by[k]:
            if x in done.get(k, []): trail(film, x, tried(film, k)); continue
            why[M.text(x)] = f"tried: {tried(film, k)}. A film gets one of these cures" if tried(film, k) else "it lands the softer way already, and no clip is known that viewers like better" if k == "join" else "its cure went to another place in the same film"
            leave(film, [x])
    for x in by["figures"]: trail(film, x, "passed to the setting's list")
    back = [x for k in ("caption", "length") for x in by[k] if x not in done.get(k, [])]
    if changed or new: batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="finished film", found=[M.text(x) for k in ("caption", "join", "length") for x in done.get(k, [])], decision="fix", reason="Mended where the cause sits: " + "; ".join(x["how"] for x in film["tried"]))
    return changed, new, back


def note(rows, film):
    """What the answerer must know of each remark: where it sits, what its cure costs, what was tried."""
    return [f"{M.text(x)} [sits in: {x['sits_in']}. Its cure: {COST[x['sits_in']]}." + (f" Tried already: {tried(film, x['sits_in'], x.get('spent'))}." if tried(film, x["sits_in"], x.get("spent")) else "") + "]" if isinstance(x, dict) and x.get("sits_in") in COST else M.text(x) for x in rows]
