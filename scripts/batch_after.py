"""Cures for a film that was watched, each a switch of its own under "build" in batch.json. new_line is on for new orders since it took both complaints off a real film (25 Dec 2026), the others wait for a film of their own:

  new_line      a remark sits in one spoken line: that line is written and spoken again, once a film, and the same shot list is played on the new times
  drop_beat     two strangers would not miss the same beat without a voice, or still find it dull after it got another length: it is taken out, once a film
  rescue_voice  a silent film that strangers could not follow is told by a narrator, once a film, before its idea is given up

"pace" uses the first one too: a spoken line that two viewers found slow is said again in clearly fewer words, once a film (the same turn as new_line, whichever comes first).

The first two work on films played from a shot list and with "route" on. The version before always stays, and the usual rule chooses between them (batch_judge.best)."""
import hashlib, json, re
import core, batch_cause as W, batch_film as F, batch_guard, batch_jobs as J, batch_judge as V, batch_remarks as M, batch_sight, batch_talk

ABOUT_WORDS = re.compile(r"\b(narrator|voice|lines?|says?|said|saying|words?|sentences?|spoken|heard|hear)\b", re.I)
PUZZLED = re.compile(r"\b(unclear|confus\w*|understand|understood|did(n't| not) (get|know|follow)|do(n't|es not|esn't) (get|know)|mean(s|t|ing)?|makes? no sense|wrong|odd|misheard)\b", re.I)
SPARE = re.compile(r"\b(would(n't| not) miss|could (go|be cut)|cut (this|that|the) (beat|part|stretch)|not needed|adds? nothing)\b", re.I)
SEEN = .32  # a shot under 0.3 s is left out of the film (shots.py)
STILL = ("t", "who", "at", "ride", "release", "face", "turn", "size", "pose", "mood", "args", "set", "hide", "poof", "still")  # what a step leaves behind once it is over

LINE = """A finished short film has one line that viewers stumbled over. Write that ONE line again.

The whole story, line by line:
{story}

The line: beat {n}, "{line}"
What the picture shows while it is said: {show}
What viewers said about it:
{fix}

True things about the brand (say nothing about it that is not here):
{facts}

Keep what happens, the names and the voice of the story, and about the same length: the same pictures run under it. The plainest words that take the stumble away. No dash, no brand name, no sales line.{second}

Shape: {{"say":"the new line"{voice}}}"""

TRUE = """One line of a short film was written again. Hold it against what is true.

True things:
{facts}

Never shown or said: {never}

The line before: "{old}"
The new line: "{new}"{aloud}
The picture: {show}

Does the new line say or promise something about the brand or the world that is not true or not in the list, or something on the never list? A joke that nobody takes for a fact is fine.{more}

Shape: {{"fine":"yes or no","problem":"what is wrong, or empty"}}"""


def left(film, what):
    return not (film.get("turns") or {}).get(what)


def did(film, what, how, pace=False):
    film.setdefault("turns", {})[what] = 1; film.setdefault("tried", []).append(dict(sits_in="staging", how=how, **({"pace": True} if pace else {})))


def about(x, beats):
    """The spoken beat whose line a remark is about: it speaks of words and of not understanding them, or repeats three words of the line."""
    said, beat = W.said(x), W.beat_of(x, beats); plain = lambda t: re.findall(r"\w+", str(t or "").lower()); have = " " + " ".join(plain(said)) + " "
    if not PUZZLED.search(said): return None
    for b in beats:
        words = plain(b.get("say"))
        if any(" " + " ".join(words[i:i + 3]) + " " in have for i in range(len(words) - 2)): return b
    return beat if beat and beat.get("say") and ABOUT_WORDS.search(said) else None


def spare(rows, film):
    """A beat without a voice that two strangers would not miss. Never the first or the last, never one with written words or with the brand's name."""
    beats = film["beats"]; named = {int(n) for n in re.findall(r"\d+", str(film.get("name_on") or ""))}
    for x in rows:
        b = W.beat_of(x, beats)
        other = b and any(y.get("sits_in") == "length" and f'beat {b["n"]} from ' in y["how"] for y in film.get("tried") or [])  # it really got another length. One whose length was kept on purpose is a wait somebody defended
        if b and (M.record(x, beats).get("said_by") or 0) > 1 and (SPARE.search(W.said(x)) or x.get("spent") == "length" and other) and not b.get("say") and not b.get("written") and b["n"] not in named and 1 < b["n"] < len(beats): return b, x
    return None, None


def wanted(batch, film, way, told, apart):
    """What one of the cures would do with this version's remarks: {"what", "beat", "rows"}, or nothing. Asks nobody."""
    if not hasattr(way, "lengths") or V.broken(told): return None  # only a played film can run its pictures on other times, and what breaks a film is mended first
    rows = [x for x in [*told, *apart] if not V.broken([x])]
    if batch.build.get("drop_beat") and left(film, "beat"):
        b, x = spare(rows, film)
        if b: return dict(what="beat", beat=b["n"], rows=[x])
    if batch.build.get("new_line") and left(film, "new line"):
        for x in rows:
            b = about(x, film["beats"])
            if b: return dict(what="new line", beat=b["n"], rows=[y for y in rows if (c := about(y, film["beats"])) and c["n"] == b["n"]])
    if batch.build.get("pace") and left(film, "new line"):
        b, mine = dragging(rows, film, batch.brief["brand"])
        if b: return dict(what="new line", beat=b["n"], rows=mine, slow=True)
    return None


def moment(s):
    """Where a step of a silent beat lies, for sorting: seconds, or before the end."""
    t = s.get("t", 0)
    if isinstance(t, (int, float)): return t
    m = re.search(r"-\s*(\d+(?:\.\d+)?)", str(t)); return 1e6 - (float(m[1]) if m else 0)


def without(shots, n, held=False):
    """A shot list with beat n taken out. What its steps left behind (who stands where, how, with what) is there when the next beat begins.
    held: the next beat is a surprise and keeps its picture still until its word, so what was left behind is settled with the last frame before it."""
    beats = sorted((dict(b) for b in shots["beats"]), key=lambda b: b["n"]); gone = next((b for b in beats if b["n"] == n), None); out = []
    if not gone: return dict(shots, beats=[dict(b, n=b["n"] - (b["n"] > n)) for b in beats])
    stay = []
    for s in sorted(gone.get("do") or [], key=moment):
        row = {k: v for k, v in dict(s, **({"at": s["go"]} if "go" in s else {})).items() if k in STILL}
        if row.get("who") and set(row) - {"t", "who"}: stay.append(dict({k: v for k, v in row.items() if k != "poof"}, **({"hide": True} if row.get("poof") else {}), t="end" if held else 0))
    for b in beats:
        if b["n"] == n: continue
        out.append(dict(b, n=b["n"] - (b["n"] > n), **({"do": list(b.get("do") or []) + stay} if held and b["n"] == n - 1 else {"do": stay + list(b.get("do") or [])} if not held and b["n"] == n + 1 else {})))
    return dict(shots, beats=out)


SHORTER = """People who watched felt that this part goes on too long. Say the same in clearly fewer words, at least a quarter fewer, so that the picture moves on sooner. Nobody will speak faster. What the story needs from this line (who, what, why, what the place or product does in it, the wait before a joke) stays in it, and so do the names. The plainest words. No dash, no brand name, no sales line.{carries}
When it cannot be shorter without losing something the story needs, send the line back as it is: a little slow is better than a story nobody follows.{second}

Shape: {{"say":"the shorter line, or the same one"{voice},"carries":"yes when this line is the moment that carries the film or what must come before it, else no"}}"""
KEEPS = " And one more thing: does somebody who hears the film once lose something they need, now that the line is shorter: who somebody is, what happens, why, or the wait before a joke? Then answer no as well.\n\nThe whole story, line by line, with the line as it was:\n"


def dragging(rows, film, brand):
    """A spoken beat two viewers found slow, with every remark that says so. Never a line in which a word of the brand's name is said or stands where its name is read, never a short one, and never where something is over too fast."""
    beats = film["beats"]; named = {int(n) for n in re.findall(r"\d+", str(film.get("name_on") or ""))}; name = "|".join(re.escape(w) for w in re.findall(r"\w+", str(brand)) if len(w) > 2 and w.lower() not in ("the", "and", "for")) or re.escape(str(brand)); at = [(W.beat_of(x, beats), x) for x in rows]
    for b, x in at:
        if not b or not b.get("say") or b["n"] in named or len(b["say"].split()) < 6 or re.search(rf"(?<!\w)(?:{name})(?!\w)", b["say"], re.I): continue
        mine = [y for c, y in at if c is b]
        if (M.record(x, beats).get("said_by") or 0) > 1 and W.DRAGS.search(W.said(x)) and not any(W.FAST.search(W.said(y)) for y in mine): return b, [y for y in mine if W.DRAGS.search(W.said(y))]
    return None, None


def mark(shots):
    return hashlib.sha1(json.dumps(shots, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def begin(film, path, keep):
    """The shot list a cure starts from. A stop between writing the list and saving the film leaves a list on the desk that the film knows nothing of: then it starts from the one before (`keep`), never
    from the changed one. Every other list on the desk, also one a person or its writer changed since, is the one to start from."""
    now = core.read(path); had = core.read(keep) if keep.is_file() else {}
    if had.get("made") and had["made"] == mark(now) and had["made"] not in (film.get("list_cured") or []): return had["before"]
    return now


def end(film, path, keep, before, after):
    core.write_json(keep, dict(before=before, made=mark(after)), replace=True); core.write_json(path, after, replace=True); film["list_cured"] = [*(film.get("list_cured") or []), mark(after)]  # every one it ever had: a version from before may be put back


def turning(shots, before, after, inside=None):
    """The music's own seconds are those of the whole film: each turn stays at the same moment of the same beat, so the quiet before the biggest moment does not slip behind it. One whose beat is gone comes with the next beat. inside: the beat that became shorter and how its own seconds moved."""
    if not isinstance(shots.get("bed"), list): return shots
    def to(t):
        if inside and inside[0]["start_s"] <= t < inside[0]["end_s"]: return round(inside[0]["start_s"] + inside[1](t - inside[0]["start_s"]), 2)
        new = batch_sight.now_at(t, before, after)
        if new is None: new = next((batch_sight.now_at(b["start_s"], before, after) for b in before if b["start_s"] > t), after[-1]["end_s"])
        return round(new, 2)
    rows = [[k, to(t) if i else 0] for i, (k, t) in enumerate(shots["bed"])]
    return dict(shots, bed=[r for r, after_it in zip(rows, [*rows[1:], None]) if not after_it or after_it[1] > r[1]])


def squeeze(film, way, before, was, now):
    """The steps and cameras of a beat that became shorter come as much sooner, and a move takes as much less: a step past its end would happen all at once with the others at the last frame. The breath before
    the first word stays as long as it was, with all that lies in it: nothing is shown before the word it waits for. A picture that could be seen is not pressed under the third of a second at which it would be left out."""
    path, keep = way.desk / "shots.json", way.desk / "shots-before-a-cure.json"
    if not path.is_file(): return
    num = lambda t: type(t) in (int, float); long, long_now = (b["end_s"] - b["start_s"] for b in (was, now)); lead, lead_now = (max(0, b.get("say_at", b["start_s"]) - b["start_s"]) for b in (was, now)); share = max(.05, (long_now - lead_now) / max(.05, long - lead))
    def less(t):  # 3, "word+3", "end-0.4". "word-0.3" lies in the breath
        if num(t): return round(t if t <= lead else lead_now + (t - lead) * share, 2)
        return re.sub(r"\d+(?:\.\d+)?", lambda m: f"{float(m[0]) * share:.2f}", t) if isinstance(t, str) and not re.match(r"\s*word\s*-", t) else t
    def sooner(s):
        if not isinstance(s, dict): return s
        at = s.get("t", 0); more = {"len": round(less(at + s["len"]) - less(at) if num(at) else s["len"] * share, 2)} if num(s.get("len")) else {}
        return dict(s, **({"t": less(at)} if "t" in s else {}), **more)
    def second(t, lead, long):
        m = None if num(t) else re.fullmatch(r"\s*(word|end)\s*(?:([+-])\s*(\d+(?:\.\d+)?))?\s*", str(t)); return min(max(t, 0), long) if num(t) else min(max((lead if m[1] == "word" else long) + float((m[2] or "+") + (m[3] or "0")), 0), long) if m else 0
    def cams(rows):
        out = [sooner(s) for s in rows]; order = sorted((second(s.get("t", 0), lead, long), i) for i, s in enumerate(rows) if isinstance(s, dict)); at = [second(out[i].get("t", 0), lead_now, long_now) for _, i in order]; had = [b - a >= .29 for (a, _), b in zip(order, [*(a for a, _ in order[1:]), long])]; new = list(at)
        for k in range(1, len(new)):
            if had[k - 1]: new[k] = max(new[k], new[k - 1] + SEEN)  # first towards the end, so that nothing comes before its word
        for k in reversed(range(len(new))):
            new[k] = max(0, min(new[k], (new[k + 1] if k + 1 < len(new) else long_now) - SEEN * had[k]))  # then back from it, so that the last picture is seen as well
        for (_, i), a, b in zip(order, at, new):
            if abs(a - b) > .005: out[i]["t"] = round(b, 2)
        return out
    shots = begin(film, path, keep)
    end(film, path, keep, shots, turning(dict(shots, beats=[dict(b, **{k: f(b[k]) for k, f in (("cam", cams), ("do", lambda rows: [sooner(s) for s in rows])) if isinstance(b.get(k), list)}) if b.get("n") == was["n"] else b for b in shots["beats"]]), before, film["beats"], (was, less)))


def shifted(film, before):
    """A line became shorter or longer: what the viewers said of later seconds is about the same beats as before. Without this, a remark on one silent beat shortened the wait beside it (27 Dec 2026, a reader's find)."""
    if not film.get("seen"): return
    last, beats = film["seen"][-1], film["beats"]; to = lambda t: round(batch_sight.now_at(t, before, beats), 2)
    def moved(x):
        a, z = x.get("now") or (x.get("from_s"), x.get("to_s"))
        return x if a is None else dict(x, now=[to(a), to(a if z is None else z)])
    last["found"] = [moved(x) for x in M.records(last.get("found"), before, last.get("long"))]
    if last.get("long"): last["long_now"] = round((last.get("long_now") or last["long"]) + beats[-1]["end_s"] - before[-1]["end_s"], 2)


def line(batch, film, cut, way=None):
    beat = film["beats"][cut["beat"] - 1]; hindi = batch.lang == "hi"; facts = "\n".join("- " + str(f["statement"]) for f in batch.brief["facts"].values())
    slow = bool(cut.get("slow")); told = "\n".join(f'{b["n"]}. {b.get("say") or "(nobody speaks: " + b["show"][:80] + ")"}' for b in film["beats"]); form = LINE
    if slow:
        had = batch_guard.heart(batch, film) or {}; form = LINE[:LINE.index("Keep what happens,")] + SHORTER
        carries = f' WHAT CARRIES THIS FILM: {had["moment"]}' + (f' What has to come before it: {had["before"]}' if had.get("before") else "") + " When this line is part of that, send it back as it is." if had.get("moment") else ""
    ask = form.format(**({"carries": carries} if slow else {}), story=told, n=beat["n"], line=beat["say"], show=beat["show"], fix="\n".join("- " + W.said(x) for x in cut["rows"]), facts=facts,
                      second=' "say" is in Roman letters, as in the lines above; "voice" is the same line in Devanagari, as it is read aloud.' if hindi else "", voice=',"voice":"the same line in Devanagari"' if hindi else "")
    got = batch.jobs.ask("new line", film["slot"], ask, ["say", *(["voice"] if hindi else []), *(["carries"] if slow else [])]); new = str(got["say"]).strip()
    if not new or new == beat["say"]: return "the line stayed: no better one was found"
    if slow and J.yes(got.get("carries")): return "the line stayed: it is the moment that carries the film, or what must come before it"
    if slow and (len(new.split()) > .8 * len(beat["say"].split()) or hindi and len(str(got["voice"]).split()) > .8 * len(str(beat.get("voice") or beat["say"]).split())): return "the line stayed: it could not be said in clearly fewer words"
    row = dict({k: v for k, v in beat.items() if k not in ("act", "voice")}, say=new, **({"voice": str(got["voice"]).strip()} if hindi else {})); beats = [dict(b) for b in film["beats"]]; beats[cut["beat"] - 1] = row; before = film["beats"]
    fault = V.wording(beats, batch.brief["brand"], batch.lang)
    if fault: return f'the line stayed: the new one could not be spoken ({fault[:120]})'
    seen = batch.jobs.ask("new line true", film["slot"], TRUE.format(more=KEEPS + told if slow else "", facts=facts, never="; ".join(map(str, batch.brief.get("no_go") or [])) or "nothing", old=beat["say"], new=new, aloud=f' (read aloud, and it has to say the same: "{str(got["voice"]).strip()}")' if slow and hindi else "", show=beat["show"]), ["fine", "problem"], kind="reader", blind=True)
    if not J.yes(seen["fine"]): return f'the line stayed: the fact checker refused the new one ({str(seen["problem"])[:160]})'
    timed(batch, film, beats); now = film["beats"][cut["beat"] - 1]
    if slow and now["end_s"] - now["start_s"] < beat["end_s"] - beat["start_s"]: squeeze(film, way, before, beat, now)
    shifted(film, before)  # last: when anything above fails, the film goes back to its old times and so must these
    film.pop("key", None); film.pop("post", None)  # its strangers are asked about the words that are said now, and the title is written from them
    return f'beat {beat["n"]}: "{beat["say"]}" became "{new}"'


def timed(batch, film, beats):
    """Spoken again through the spending guard (lines that are there already cost nothing) and timed. Silent beats keep their length."""
    for b in beats: b["seconds"] = round(b["end_s"] - b["start_s"], 3)
    if film.get("draft_voice"): film.pop("told_at", None)  # the chosen voice speaks it for the first time: it has a pace of its own
    takes = batch.speak(beats, batch.speed(film))
    if film.get("draft_voice"): takes = batch_talk.told(batch, film, beats, takes, lambda at: batch.speak(beats, at, again=True))
    film["beats"] = F.timed(beats, takes, **F.breaths(film))


def drop(batch, film, way, cut):
    beat = film["beats"][cut["beat"] - 1]; path, keep = way.desk / "shots.json", way.desk / "shots-before-a-cure.json"; following = film["beats"][cut["beat"]] if cut["beat"] < len(film["beats"]) else {}
    before = begin(film, path, keep); shots = without(before, beat["n"], bool(str(following.get("feel")) == "surprise" and following.get("say")))
    had = [dict(b, n=0 if b["n"] == beat["n"] else b["n"] - (b["n"] > beat["n"])) for b in film["beats"]]; timed(batch, film, [dict(b) for b in film["beats"] if b["n"] != beat["n"]]); end(film, path, keep, before, turning(shots, had, film["beats"])); film.pop("key", None)
    move = lambda m: str(int(m[0]) - (int(m[0]) > beat["n"])); film["name_on"] = re.sub(r"(?<=beat )\d+|(?<=beats )\d+", move, str(film.get("name_on") or ""))
    return f'beat {beat["n"]} was taken out ({beat["end_s"] - beat["start_s"]:.1f} s without a voice: {beat["show"][:80]})'


def cure(batch, film, way, cut, others=()):
    """Does it. True when the film has other words or beats now: it is played again on its new times. A cure that fails never costs the film. others: what else was said, which its next viewers judge anew."""
    before = film["beats"]
    try:
        how = line(batch, film, cut, way) if cut["what"] == "new line" else drop(batch, film, way, cut)
    except (J.Limit, J.Stop): raise
    except Exception as error:
        film["beats"] = before; how = "a cure was started and failed"; batch.note("faults.jsonl", film=film["slot"], fault=f"Could not cure ({cut['what']}): " + str(error)[-300:])
    did(film, cut["what"], how, bool(cut.get("slow"))); changed = film["beats"] is not before
    for x in cut["rows"]:
        W.trail(film, x, how)
        if not changed: film.setdefault("why_left", {})[M.text(x)] = "tried: " + how
    if changed:
        for x in others: W.trail(film, x, "not touched yet: the film was changed elsewhere first")
        batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="finished film", found=M.texts(cut["rows"]), decision="fix", reason=how)
    return changed


def told(batch, film, error):
    """rescue_voice: the film was given up because strangers could not follow it without words. It is written once more with a narrator, the same story. True when it goes on."""
    seen = film.get("seen") or []; silent = str((film.get("idea") or {}).get("words", "")).strip().lower() == "none"
    if not batch.build.get("rescue_voice") or not silent or film.get("voice_by") or not left(film, "voice") or not seen or not any(M.starts(x, V.C.LOST) for x in seen[-1]["found"]) or str(batch.brief.get("language", "")).lower().startswith("no words"): return False
    lost = "\n".join("- " + x for x in M.texts(seen[-1]["found"])[:12]); turns = dict(film.get("turns") or {}); V.fresh(film); film["turns"] = turns  # what was done once stays done
    for k in ("session", "post", "sound", "own_waits"): film.pop(k, None)  # "sound" is the silent script that was just given up: it must not come back
    film.update(idea=dict(film["idea"], words="told"), state="script", fixes=0, redo=0, seen=[], way=None, watched="", note="Strangers watched the finished film without words and could not follow it. Tell the same story with a narrator who says what the pictures could not. What they said:\n" + lost)
    did(film, "voice", "a narrator tells it now"); batch.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="voice", decision="a narrator tells it now", reason="Strangers did not understand the finished film from its pictures alone"); batch.save(); return True
