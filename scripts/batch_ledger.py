"""The ledger of remarks, and the beats a mending touches. Two switches under "build" in batch.json. Both are bookkeeping and one check more:
neither decides what is mended, and neither takes a check away.

  remark_ledger  every mending turn of the shot writer leaves one row in the film's folder (ledger.jsonl): the remarks it was shown, what it answered to
                 each and which beats and things it names for it, and what code found really changed between the list before and the list after.
                 The answer is laid in whole, as ever, and the film's record is saved in the same breath as the list. Only then is a changed beat or
                 thing that no answer names asked about, once, and nothing is refused. A mending that could not be played and was put back is never
                 counted as made and never called redrawn.
  touched_beats  after a mending the narrow check also looks at the beats code finds touched: a beat whose text changed, every beat in which a thing
                 that changed stands or is named, the beat after a changed beat, and the next beat that shows somebody a changed beat leaves otherwise.

For every film, whatever the switches (`pictures`): when the check after a mending wants more pictures than it draws, every beat it names keeps one, and
the beats that were sent keep theirs first. Before 27 Dec 2026 the first 36 in time were drawn and the last beats of the check had none.

Why (26 Dec 2026, a stranger read the plan and the code): a mending thrown away after three failed corrections still counted as made and stood in the
report as "redrawn"; a stop between writing the list and saving the record sent the same remarks to the writer again, uncounted; and the check after a
mending saw only the beats that were sent, while things belong to the whole film, a beat's end is the next beat's start and a camera lasts until the next one.

Nothing here knows any brand, format or film."""
import hashlib, json, re
from datetime import datetime
import core, shots as S, batch_jobs as J, batch_versions as VS

FILE = "ledger.jsonl"
LOOK = "shots one look"
MOST = 36  # the pictures one check draws (batch_sheets.draw)
CURE = "A smaller change does not cure it. "  # the end of what batch_judge.urgent puts before a remark that breaks the film
NOT_USED = "a mending was written and could not be played, also after three corrections: the list stayed as it was"

NAMES = """
In each answer also name what you changed for it: "beats": [their numbers] and "things": [their names]. A beat you changed only because the beat before it now ends otherwise gets an entry of its own in "answered": {"follows": 4, "beats": [5]}.{own} Whatever you change stays in. A changed beat or thing that no entry names is only asked about once more, for its reason."""
OWN = ' A shot you made better as its director needs no remark behind it: it gets {"n": "own look", "beats": [...], "things": [...]}.'
BACK = """

Your last answer to these remarks could not be played, also after three corrections, so none of it was used: the shot list is exactly as it was before that answer. Send the mending again, as the plainest changes that play."""
WHY = """Your answer is in the film as you sent it, and it stays. One thing is missing: it changes {what}, and no entry of "answered" says what for.

Say what each was for. Add an entry to "answered" that names it: {entry}, or {{"follows": 4, "beats": [5]}} for a beat that changed only because the beat before it now ends otherwise.{own} A change you made on purpose because it makes the film better is reason enough: say so in a few words.

Only something that changed by accident, a beat or a thing you never meant to touch, goes into "back": that one alone returns to how it was before your answer. Never take back a change you meant.

Send {{"answered": [the new entries only]}}, with "back": [numbers or names] only for an accident."""
OWN_WHY = ' What you changed for your own look as its director gets {"n": "own look", "beats": [...], "things": [...]}: a better shot needs no remark behind it.'
REACHED = "\nALSO DRAWN, found by code: beat {beats}. You did not send {them}, but your changes reach {them}: {why}. Check that each still shows what its script says, and that nothing in it moved, vanished or stands where it should not.\n"


def on(batch):
    return bool((getattr(batch, "build", None) or {}).get("remark_ledger"))


def idea(film):
    """The number of the idea this film is made from. `idea_no` counts on when a film gets a second set of ideas or is swapped, `tries` begins anew."""
    return film.get("idea_no", film.get("tries"))


def mine(film):
    """The rows of the idea this film is made from now. A new idea is a new film and starts with none."""
    return [r for r in film.get("ledger") or [] if r.get("idea") == idea(film)]


def viewing(film):
    """The number of the version that was watched last (the N of video-N.mp4). It counts on when a film is told anew, so it names one viewing and no other."""
    seen = film.get("seen") or []
    return VS.number(seen[-1].get("video")) if seen else None


def mark(shots):
    """A short fingerprint of a shot list: two rows with the same mark were made for the same list."""
    return hashlib.sha256(json.dumps(shots, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def ints(value):
    return [int(x) for x in (value if isinstance(value, list) else [value]) if isinstance(x, (int, str)) and not isinstance(x, bool) and str(x).strip().isdigit()]


def named(value):
    return [x.strip() for x in (value if isinstance(value, list) else [value]) if isinstance(x, str) and x.strip()]


def short(words):
    return str(words).split(CURE)[-1][:90]


# ---- what really changed, and what that touches
def differs(old, new):
    """The beats and the things that are not the same in two shot lists: (numbers, names). One that only one of the lists has counts as well."""
    was, now = ({b.get("n"): b for b in (x or {}).get("beats") or [] if isinstance(b, dict)} for x in (old, new))
    had, has = ((x or {}).get("things") or {} for x in (old, new))
    return sorted((n for n in {*was, *now} if was.get(n) != now.get(n)), key=lambda n: (not isinstance(n, int), str(n).zfill(6))), sorted(k for k in {*had, *has} if had.get(k) != has.get(k))


def names(beat):
    """Every thing a beat names: who acts, what the camera must see, and what somebody stands by, goes to, faces or rides on."""
    out = set()
    for c in beat.get("cam") or []:
        out |= {x.partition(".")[0] for x in (c.get("see") or [] if isinstance(c, dict) else []) if isinstance(x, str)}
    for s in beat.get("do") or []:
        if not isinstance(s, dict): continue
        for k in ("who", "at", "go", "face", "ride"):
            v = s.get(k); v = v.get("by", v.get("on")) if isinstance(v, dict) else v
            if isinstance(v, str): out.add(v)
    return out


def clock(way):
    """When a step of a beat happens, as a frame of the film: (beat number, its "t") to frame. A surprise beat holds its early steps until the word, as the checker does."""
    beats = {b["n"]: b for b in way.script["beats"]}
    return lambda n, t: max(S.when(beats[n], t, lambda *a: None), S.surprised(beats[n])) if n in beats else 0


def steps(beat, when=None):
    """The steps of a beat in the order they happen. when: `clock` of the film. Without it they are sorted as their times read."""
    from batch_after import moment
    rows = [s for s in (beat or {}).get("do") or [] if isinstance(s, dict)]
    try:
        return sorted(rows, key=(lambda s: when(beat.get("n"), s.get("t", 0))) if when else moment)
    except Exception:  # a time nobody can read: the checker says so, here the order they were written in will do
        return rows


def leaves(beat, when=None):
    """What each thing is left with when a beat is over: where it stands, how, and on what, each as its last step left it and in the order those steps came.
    The next beat that shows it begins there."""
    from batch_after import STILL
    out = {}
    for s in steps(beat, when):
        if not isinstance(s.get("who"), str): continue
        mine_ = out.setdefault(s["who"], {})
        for k, v in dict(s, **({"at": s["go"]} if "go" in s else {})).items():
            if k in STILL and k not in ("t", "who"): mine_.pop(k, None); mine_[k] = v
    return {who: list(d.items()) for who, d in out.items() if d}


def stands(rows, when=None):
    """{name: the numbers of the beats in which it stands in the world}: from the beat that places it, on through every beat until it is hidden, and again
    once it is shown. Whether the camera of a beat has it in the picture only the picture can say, so every such beat counts."""
    out, there = {}, {}
    for b in rows:
        for s in steps(b, when):
            who = s.get("who")
            if not isinstance(who, str): continue
            out.setdefault(who, set()).add(b["n"])
            there[who] = False if s.get("hide") or s.get("poof") else True if {"at", "go", "ride", "size"} & set(s) else there.get(who, False)
        for who, here in there.items():
            if here: out[who].add(b["n"])
    return out


def touched(old, new, when=None):
    """Every beat that a change from `old` to `new` touches, with the reason: {number: why}. The text of a beat nobody sent stays letter for letter, its picture
    may not: things belong to the whole film, what a beat leaves behind is where the next one begins, and a camera lasts until the next camera."""
    changed, things = differs(old, new)
    rows = sorted((b for b in new.get("beats") or [] if isinstance(b, dict) and isinstance(b.get("n"), int)), key=lambda b: b["n"])
    was = {b.get("n"): b for b in old.get("beats") or [] if isinstance(b, dict)}; world = stands(rows, when) if things else {}
    out = {n: "its own steps or camera changed" for n in changed if isinstance(n, int)}
    for b in rows:
        hit = sorted(names(b) & set(things)); there = sorted(k for k in things if k not in hit and b["n"] in world.get(k, ()))
        if hit: out.setdefault(b["n"], f"it uses {', '.join(hit)}, which changed")
        elif there: out.setdefault(b["n"], f"{', '.join(there)}, which changed, stands in it")
    for i, b in enumerate(rows):
        if b["n"] not in changed: continue
        for later in rows[i + 1:]:  # the beat after it, and on for as long as no new camera begins
            out.setdefault(later["n"], f"it follows beat {b['n']}, which changed")
            if later.get("cam"): break
        a, z = leaves(was.get(b["n"]), when), leaves(b, when)
        for who in sorted({*a, *z}):
            nxt = next((x for x in rows[i + 1:] if who in names(x)), None) if a.get(who) != z.get(who) else None
            if nxt: out.setdefault(nxt["n"], f"it shows {who}, left otherwise by beat {b['n']}")
    return out


def also(way, spans, sent):
    """Behind "touched_beats": the beats the check after a mending must look at besides those it looks at today, and the line that tells the writer so.
    The list that was last watched is held against the list as it stands. Whatever goes wrong here adds nothing and costs no film."""
    if not way.B.build.get("touched_beats"): return set(), ""
    try:
        seen = way.film.get("seen") or []; home = VS.whole(way.B.folder(way.film), VS.number(seen[-1]["video"]))[0] if seen else None
        if not home or not (home / "desk/shots.json").is_file() or not way.shots: return set(), ""
        got = {n: why for n, why in touched(core.read(home / "desk/shots.json"), way.shots, clock(way)).items() if n in spans and n not in sent}
    except Exception as error:
        way.B.note("faults.jsonl", film=way.key, fault=f"The beats a mending touched could not be worked out, the check looks at what it always looked at: {type(error).__name__} {str(error)[-200:]}"); return set(), ""
    by = {}
    for n in sorted(got): by.setdefault(got[n], []).append(n)  # one reason said once, for all the beats it holds for
    return set(got), REACHED.format(beats=", ".join(map(str, sorted(got))), them="it" if len(got) == 1 else "them", why="; ".join(f"beat {', '.join(map(str, ns))}: {why}" for why, ns in by.items())) if got else ""


def thin(rows, most):
    """`most` of these, spread evenly over all of them, never the first ones only."""
    rows = sorted(rows)
    if most <= 0 or len(rows) <= most: return rows if most > 0 else []
    return [rows[len(rows) // 2]] if most == 1 else sorted({rows[round(i * (len(rows) - 1) / (most - 1))] for i in range(most)})


def pictures(way, frames, spans, beats, sent):
    """The frames the check after a mending draws, and how many: for every film, whatever its switches (the owner, 27 Dec 2026). The check draws 36 pictures
    and used to take the first ones in time, so a check of many beats showed nothing of its last ones: in 13 of 20 stored checks a changed beat had no
    picture, faults at a named second fell twice as often on such beats, and 2 of 16 films went out with a fault in one. Now every beat the check
    names keeps the picture of its middle, the beats that were sent keep their end too and then the rest of theirs, and what room is left goes to the
    other beats, spread evenly. Nothing is cut from the end. A check that fits into 36 pictures is drawn as it always was."""
    if len(set(frames)) <= MOST: return frames, MOST
    at = lambda f: next((n for n, (a, z) in spans.items() if a <= f <= z), None); part = lambda n, k: round(spans[n][0] + (spans[n][1] - spans[n][0]) * k)
    named_, sent = [n for n in beats if n in spans], [n for n in sorted(sent) if n in spans]
    keep = list(dict.fromkeys([part(n, .5) for n in named_]))  # a film of more than 36 named beats gets more sheets, never a beat without a picture
    keep += thin([f for f in dict.fromkeys(part(n, .95) for n in sent) if f not in keep], MOST - len(keep))
    theirs = [f for f in frames if at(f) in sent and f not in keep]; rest = [f for f in frames if at(f) not in sent and f not in keep]
    more = thin(theirs, MOST - len(keep)); more += thin(rest, MOST - len(keep) - len(more))
    out = sorted({*keep, *more}); return out, max(MOST, len(out))


# ---- the ledger
def remarks(fix):
    """The remarks of a mending as its writer was shown them: [(number, words)]. Numbered when the run sorts remarks by their cause, else in their order."""
    head = str(fix or "").split("\n\n")[0].splitlines()
    return [(int(m[1]), m[2]) for m in (re.match(r"(\d+)\. (.*)", x) for x in head) if m] or [(i, x[2:]) for i, x in enumerate((x for x in head if x.startswith("- ") and not x.startswith("- (")), 1)]


def breaks(shown):
    """Whether one of these remarks breaks the film or the brand. Nothing is ever asked back of a turn that mends such a one."""
    import batch_judge as V
    return any(head in words for _, words in shown for head in V.BREAKS)


def entries(said):
    """The writer's answers as rows: which remark, what it said, and the beats and things it names for it."""
    out = []
    for a in said if isinstance(said, list) else []:
        if not isinstance(a, dict): continue
        n = re.search(r"\d+", str(a.get("n"))) if a.get("n") is not None and not isinstance(a.get("n"), bool) else None
        out.append(dict(n=int(n[0]) if n else None, **({"own": str(a["n"])[:40]} if a.get("n") is not None and not n else {}), **({"follows": ints(a["follows"])[0]} if ints(a.get("follows")) else {}),
                        **({"cause": str(a["cause"])[:20]} if a.get("cause") else {}), remark=" ".join(str(a.get("remark") or "").split())[:120], answer=" ".join(str(a.get("answer") or "").split())[:300],
                        beats=sorted(set(ints(a.get("beats")))), things=sorted(set(named(a.get("things"))))))
    return out


def unnamed(changed, rows, sent=None):
    """The changed beats and things that no answer names. sent: only those the writer's own answer changed, not what changed while the player's faults were corrected."""
    beats, things = {n for r in rows for n in r["beats"]}, {k for r in rows for k in r["things"]}
    return [n for n in changed[0] if n not in beats and (sent is None or n in sent[0])], [k for k in changed[1] if k not in things and (sent is None or k in sent[1])]


def second(before, changed, more):
    """What the writer's answer to "what for" changes in the list, as a correction of its own: what it took back returns to how it stood in `before`, what it
    sent again replaces what it sent. Only what really changed can be taken back, and only on the writer's word: code takes nothing back by itself.
    Returns (the correction, the new entries of "answered")."""
    back = more.get("back") if isinstance(more.get("back"), list) else []
    was = {b.get("n"): b for b in before.get("beats") or [] if isinstance(b, dict)}; had = before.get("things") or {}
    beats = {n: was[n] for n in ints(back) if n in was and n in changed[0]}; things = {k: had.get(k) for k in named(back) if k in changed[1]}  # a thing that was new goes (null)
    beats.update({b.get("n"): b for b in more.get("beats") or [] if isinstance(b, dict)}); things.update(more["things"] if isinstance(more.get("things"), dict) else {})
    return dict(**({"beats": list(beats.values())} if beats else {}), **({"things": things} if things else {})), [a for a in more.get("answered") or [] if isinstance(a, dict)] if isinstance(more.get("answered"), list) else []


def asks(way, own=False, fix=""):
    """What the ledger adds to the prompt of a mending turn. It also notes whether the turn goes to a writer who never saw the film: nothing is asked back of that one.
    That its last answer was not used is said only where it is true: the row before is a thrown one, made after this same viewing and for remarks that stand here again."""
    if not on(way.B): return ""
    way.handed = not way.film.get("session"); last = (mine(way.film)[-1:] or [{}])[0]; now = {short(w) for _, w in remarks(fix)}
    again = last.get("thrown") and last.get("version") == viewing(way.film) and bool(not now or now & set(last.get("why") or []))
    return NAMES.replace("{own}", OWN if own else "") + (BACK if again else "")


def write(B, film, row, again=False):
    """The row of a turn into the film's ledger.jsonl. again: it takes the place of the last line, which was written before the writer said what its changes were for.
    A file that cannot be written never costs the film: the short row in its record is kept all the same."""
    try:
        path = B.folder(film) / FILE; had = path.read_text(encoding="utf-8").splitlines() if again and path.is_file() else None
        if had: path.write_text("\n".join([*had[:-1], json.dumps(row, ensure_ascii=False)]) + "\n", encoding="utf-8")
        else:
            with path.open("a", encoding="utf-8") as out: out.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError as error:
        B.note("faults.jsonl", film=film.get("slot"), fault=f"The row of a mending could not be written to {FILE}, the film goes on: {str(error)[-200:]}")


def marked(film, role, n, sent, beats, has_things):
    """What the film's record must say the moment a new list lies on the desk, or a mending turn was used up: its count, which beats the check after it looks
    at (what was sent, as ever, and whatever else really changed while the list was corrected), and that it is drawn and watched whatever comes."""
    film["redone"] = list(sent) + [x for x in beats if x not in sent]; film["redone_things"] = bool(has_things); film["redo"] += n
    if role == LOOK: film["looked"] = True


def laid(way, role, data, said, fix):
    """One mending turn of the shot writer, laid in whole as ever, with its row in the ledger. The record is saved before the list is touched (what is about
    to happen) and in the same breath after it, so that no stop, limit or kill between the two leaves a list the record knows nothing of. Only then is the
    writer asked what an unnamed change was for: a stop inside that question costs nothing.
    Returns (what the writer answered to each remark, whether its answer held a change)."""
    B, film, before, rows, shown = way.B, way.film, way.shots, entries(said), remarks(fix)
    seen = film.get("seen") or []; tried = bool({"beats", "things"} & set(data)); way.thrown, way.put_back = False, None
    n = int(role != LOOK or tried and not str(fix).startswith("- ("))  # as batch_mend.shoot counts: every mending turn, and a look only when it changed something for a remark
    sent = [b.get("n") for b in data.get("beats") or [] if isinstance(b, dict)]; own = None
    try:
        own = differs(before, S.merged(before, data)) if tried else ([], [])  # what the answer itself changes, before any correction
    except Exception:  # an answer of the wrong shape: the checker says so in its own words, as ever
        pass
    if tried:
        film["laying"] = dict(list=mark(before), idea=idea(film), viewing=viewing(film), role=role, n=n, data=data, said=said, fix=str(fix), handed=bool(getattr(way, "handed", False))); B.save()  # the paid answer is on the disk before the list is touched: if the batch stops or dies from here on, `resumed` goes on with it
        way.take(data)
    lost = (str(way.put_back) or "the player could not play it") if tried and way.put_back is not None else ""; made = tried and not lost
    beats, things = differs(before, way.shots) if made else ([], []); own = own or (beats, things); loose = unnamed((beats, things), rows, own); turn = len(mine(film)) + 1
    brief = dict(idea=idea(film), turn=turn, role=role, after_viewing=len(seen), version=viewing(film), laid=made, changed=bool(beats or things), thrown=bool(lost), beats=beats, things=things,
                 no_reason=[*loose[0], *loose[1]], why=[short(w) for _, w in shown] or (["its writer's own look at the first drawing"] if role == LOOK else []))
    film.pop("laying", None); film.setdefault("ledger", []).append(brief)
    if lost:  # nothing changed: nothing is checked, drawn or watched for it, and `thrown` tells the loop so
        for k in ("redone", "redone_for", "redone_things"): film.pop(k, None)
        if role == LOOK: film["looked"] = True
        way.thrown = True
    else:
        marked(film, role, n, sent, beats, data.get("things")); way.counted = bool(n)
        if made or role != LOOK: film["unwatched"] = True  # a mending turn is followed by a drawing and a viewing, as ever, also when the batch stops right here
    B.save()  # first the record, which the loop goes by: the row in the file is for whoever reads the run afterwards
    if lost: B.note("faults.jsonl", film=way.key, fault="A mending of the shot list could not be played after three corrections and was not used. The film stays as it was watched, and nothing is reported as redrawn: " + lost[-300:])
    ask = made and any(loose) and not breaks(shown) and not getattr(way, "handed", False)
    def row(**more):
        reach = {}
        try:
            reach = {str(k): why for k, why in touched(before, way.shots, clock(way) if hasattr(way, "script") else None).items()} if made else {}
        except Exception:  # only written down, never worth a film
            pass
        by = lambda k, key: sorted({x for r in rows if r["n"] == k for x in r[key]})
        return dict(when=datetime.now().isoformat(timespec="seconds"), film=way.key, idea=idea(film), turn=turn, role=role, after_viewing=len(seen), version=viewing(film), list=mark(before), list_now=mark(way.shots),
                    laid=made, sent=sent, sent_things=sorted(data["things"]) if isinstance(data.get("things"), dict) else [], changed=beats, changed_things=things,
                    changed_while_corrected=[x for x in beats if x not in own[0]] + [k for k in things if k not in own[1]], no_reason=brief["no_reason"], asked_why=ask, touched=reach,
                    remarks=[dict(n=k, words=words, answer=" | ".join(r["answer"] for r in rows if r["n"] == k and r["answer"]), beats=by(k, "beats"), things=by(k, "things")) for k, words in shown],
                    answers=rows, **({"not_played": lost[-600:]} if lost else {}), **more)
    write(B, film, row(**({"reason": "asked, not answered yet"} if ask else {})))
    if not ask: return said, tried
    what = " and ".join(x for x in ("beat " + ", ".join(map(str, loose[0])) if loose[0] else "", "the thing " + ", ".join(loose[1]) if loose[1] else "") if x); stop, how, back = None, "answered", {}
    entry = '{"n": the number of the remark, "beats": [...], "things": [...]}' if any(r["n"] for r in rows) or re.match(r"\d+\. ", str(fix)) else '{"remark": "which remark, in a few words", "beats": [...], "things": [...]}'
    try:
        more = way.ask("shots reason", WHY.format(what=what, entry=entry, own=OWN_WHY if role == LOOK else ""))
        back, new = second(before, (beats, things), more); rows += entries(new); said = [*said, *new] if isinstance(said, list) else new or said
        if back:  # its own correction of its own answer: laid over the list like any other. One that cannot be played leaves the first answer in whole
            way.put_back = None; way.take(back)
            if way.put_back is not None: how = "answered, and its correction could not be played: the first answer stays in whole"
            beats, things = differs(before, way.shots)
    except (J.Limit, J.Stop) as error:  # the mending is in the film and in the record already: the pause costs only the reason
        stop, how = error, "the batch stopped while the writer was asked"
    except Exception as error:  # nobody answered, or not in a shape that can be read: the answer is in whole, as it would be without the ledger
        how = "no usable answer"; B.note("faults.jsonl", film=way.key, fault=f"The shot writer was asked what a change was for and gave no usable answer, its mending stays in whole: {type(error).__name__} {str(error)[-200:]}")
    loose = unnamed((beats, things), rows, ([*own[0], *(b.get("n") for b in back.get("beats") or [])], [*own[1], *(back.get("things") or {})]))
    brief.update(changed=bool(beats or things), beats=beats, things=things, no_reason=[*loose[0], *loose[1]]); film["redone"] = list(sent) + [x for x in beats if x not in sent]
    B.save(); write(B, film, row(reason=how, corrected=sorted(map(str, {*(b.get("n") for b in back.get("beats") or []), *(back.get("things") or {})}))), again=True)  # corrected: what its second answer took back or sent again
    if stop: raise stop
    return said, tried


def sync(B, film):
    """After a crash in the instant between the record and the file, the file is a row short: the short row of the record is written in its place."""
    try:
        path = B.folder(film) / FILE; have = len(path.read_text(encoding="utf-8").splitlines()) if path.is_file() else 0
        for r in mine(film)[have:]: write(B, film, dict(r, film=film.get("slot"), from_the_record=True))
    except OSError:
        pass


def resumed(way, got=None):
    """Called when a film is taken up again with the list that lies on its desk. If the batch stopped or died while a mending was being laid in, the record
    says so (`laying`) and holds the writer's answer. When the list on the desk is still the one the answer was written for, the answer never reached it:
    it is laid in now, and the writer is not asked for it a second time. When the list is another one, the mending is in the film and the record never
    knew: it is written down now, with its count and its row. Either way the list is drawn and watched, and its remarks are not sent again."""
    film = way.film; note = film.pop("laying", None) if isinstance(film.get("laying"), dict) else None
    if note and note.get("idea") == idea(film) and note.get("viewing") == viewing(film) and way.shots:
        role, fix, said = str(note.get("role")), str(note.get("fix") or ""), note.get("said")
        if mark(way.shots) == note.get("list") and isinstance(note.get("data"), dict):
            try:
                way.handed = bool(note.get("handed")); laid(way, role, note["data"], said, fix); note = None
            except (J.Limit, J.Stop):  # a pause: the answer stays on the record for the next start
                raise
            except Exception as error:  # an answer that breaks the checker itself must not break the film at every start: it is let go, and its remarks go to the writer again, as they would without the ledger
                film.pop("laying", None); way.B.note("faults.jsonl", film=way.key, fault=f"A mending kept on the record could not be laid in when the film was taken up again, its remarks are sent once more: {type(error).__name__} {str(error)[-200:]}")
            finally:
                way.counted = way.thrown = False  # counted on the record already. A thrown one has its row, and its remarks are taken up as after any viewing
        if note and mark(way.shots) == note.get("list"):
            way.B.save()
        elif note:
            home = VS.whole(way.B.folder(film), viewing(film))[0] if viewing(film) is not None else None; old = home / "desk/shots.json" if home else None
            beats, things = differs(core.read(old), way.shots) if old and old.is_file() else ([], []); rows, shown = entries(said), remarks(fix); loose = unnamed((beats, things), rows)
            brief = dict(idea=idea(film), turn=len(mine(film)) + 1, role=role, after_viewing=len(film.get("seen") or []), version=viewing(film), laid=True, changed=bool(beats or things), thrown=False, beats=beats, things=things,
                         no_reason=[*loose[0], *loose[1]], why=[short(w) for _, w in shown] or (["its writer's own look at the first drawing"] if role == LOOK else []), recovered=True)
            film.setdefault("ledger", []).append(brief); marked(film, role, int(note.get("n") or 0), [x for x in film.get("redone") or [] if x is not None], beats, film.get("redone_things")); film["unwatched"] = True
            way.B.save(); write(way.B, film, dict(brief, when=datetime.now().isoformat(timespec="seconds"), film=way.key, list=note.get("list"), list_now=mark(way.shots), changed=beats, changed_things=things, answers=rows))
    elif note:
        way.B.save()
    if film.get("ledger"): sync(way.B, film)
    return got


def counted(way):
    """True once, for a mending turn that `laid` has already written into the film's count."""
    return bool(way is not None and way.__dict__.pop("counted", False))


def thrown(batch, film, way, rows):
    """True when the mending turn just taken could not be played and the list was put back. Each remark says so in its trail, never "redrawn".
    The first one after a viewing is not counted: its remarks are taken up once more, with nothing drawn or watched between, because nothing changed.
    A second one after the same viewing uses up one of the film's mendings, so that the same remarks cannot go round for ever; the ledger still says it
    was never made. Rows from before the film was told anew belong to other viewings and count for nothing here."""
    if not on(batch) or not getattr(way, "thrown", False): return False
    import batch_cause as W
    way.thrown = False
    for x in rows: W.trail(film, x, NOT_USED)
    if sum(1 for r in mine(film) if r.get("thrown") and r.get("version") == viewing(film)) > 1: film["redo"] += 1
    return True


def report(films):
    """One plain line for each film that kept a ledger, saying what really happened in each mending turn of its shot writer: how many changed the list (after
    which viewing, which beats, for what), how many sent the list again and changed nothing, how many were written and thrown away, how many sent nothing."""
    out = []
    for f in films:
        rows = mine(f); real = [r for r in rows if r.get("laid") and r.get("changed", bool(r.get("beats") or r.get("things")))]; lost = sum(1 for r in rows if r.get("thrown"))
        same = sum(1 for r in rows if r.get("laid") and r not in real); none = len(rows) - len(real) - same - lost
        if not rows: continue
        nums = [VS.number(v.get("video")) for v in f.get("seen") or []]; drawn = lambda r: r.get("version") in nums[:-1]  # a later version of the same telling was watched
        told = [f"{i}) after viewing {r['after_viewing']}, " + ("beat " + ", ".join(map(str, r["beats"])) if r["beats"] else "no beat") + (" and the thing " + ", ".join(r["things"]) if r["things"] else "")
                + (", for: " + " | ".join(r["why"][:4]) + (f" | and {len(r['why']) - 4} more" if len(r["why"]) > 4 else "") if r["why"] else "") + (" (drawn and watched after it)" if drawn(r) else "") for i, r in enumerate(real, 1)]
        bare = sorted({str(x) for r in real for x in r.get("no_reason") or []}); s = lambda k, one, many: f" {k} {one if k == 1 else many}" if k else ""
        out.append(f"- {f['slot']}: {len(real)} {'mending' if len(real) == 1 else 'mendings'} changed its shot list" + (": " + "; ".join(told) if told else "") + "."
                   + s(same, "answer sent the list again and changed nothing.", "answers sent the list again and changed nothing.") + s(lost, "was written and thrown away, because the player could not play it.", "were written and thrown away, because the player could not play them.")
                   + s(none, "turn sent nothing to change.", "turns sent nothing to change.") + (f" Changed with no reason given: {', '.join(bare)}." if bare else ""))
    return ["", "## What each mending turn of the shot writer really did", "", *out] if out else []
