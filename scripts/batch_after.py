"""Three cures for a film that was watched, each a switch of its own under "build" in batch.json. new_line is on for new orders since it took both complaints off a real film (25 Dec 2026), the others wait for a film of their own:

  new_line      a remark sits in one spoken line: that line is written and spoken again, once a film, and the same shot list is played on the new times
  drop_beat     two strangers would not miss the same beat without a voice, or still find it dull after it got another length: it is taken out, once a film
  rescue_voice  a silent film that strangers could not follow is told by a narrator, once a film, before its idea is given up

The first two work on films played from a shot list and with "route" on. The version before always stays, and the usual rule chooses between them (batch_judge.best)."""
import re
import core, batch_cause as W, batch_film as F, batch_jobs as J, batch_judge as V, batch_remarks as M

ABOUT_WORDS = re.compile(r"\b(narrator|voice|lines?|says?|said|saying|words?|sentences?|spoken|heard|hear)\b", re.I)
PUZZLED = re.compile(r"\b(unclear|confus\w*|understand|understood|did(n't| not) (get|know|follow)|do(n't|es not|esn't) (get|know)|mean(s|t|ing)?|makes? no sense|wrong|odd|misheard)\b", re.I)
SPARE = re.compile(r"\b(would(n't| not) miss|could (go|be cut)|cut (this|that|the) (beat|part|stretch)|not needed|adds? nothing)\b", re.I)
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
The new line: "{new}"
The picture: {show}

Does the new line say or promise something about the brand or the world that is not true or not in the list, or something on the never list? A joke that nobody takes for a fact is fine.

Shape: {{"fine":"yes or no","problem":"what is wrong, or empty"}}"""


def left(film, what):
    return not (film.get("turns") or {}).get(what)


def did(film, what, how):
    film.setdefault("turns", {})[what] = 1; film.setdefault("tried", []).append(dict(sits_in="staging", how=how))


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
        if b and (M.record(x, beats).get("said_by") or 0) > 1 and (SPARE.search(W.said(x)) or x.get("spent") == "length") and not b.get("say") and not b.get("written") and b["n"] not in named and 1 < b["n"] < len(beats): return b, x
    return None, None


def wanted(batch, film, way, told, apart):
    """What one of the two cures would do with this version's remarks: {"what", "beat", "rows"}, or nothing. Asks nobody."""
    if not hasattr(way, "lengths") or V.broken(told): return None  # only a played film can run its pictures on other times, and what breaks a film is mended first
    rows = [x for x in [*told, *apart] if not V.broken([x])]
    if batch.build.get("drop_beat") and left(film, "beat"):
        b, x = spare(rows, film)
        if b: return dict(what="beat", beat=b["n"], rows=[x])
    if batch.build.get("new_line") and left(film, "new line"):
        for x in rows:
            b = about(x, film["beats"])
            if b: return dict(what="new line", beat=b["n"], rows=[y for y in rows if (c := about(y, film["beats"])) and c["n"] == b["n"]])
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


def line(batch, film, cut):
    beat = film["beats"][cut["beat"] - 1]; hindi = batch.lang == "hi"; facts = "\n".join("- " + str(f["statement"]) for f in batch.brief["facts"].values())
    ask = LINE.format(story="\n".join(f'{b["n"]}. {b.get("say") or "(nobody speaks: " + b["show"][:80] + ")"}' for b in film["beats"]), n=beat["n"], line=beat["say"], show=beat["show"], fix="\n".join("- " + W.said(x) for x in cut["rows"]), facts=facts,
                      second=' "say" is in Roman letters, as in the lines above; "voice" is the same line in Devanagari, as it is read aloud.' if hindi else "", voice=',"voice":"the same line in Devanagari"' if hindi else "")
    got = batch.jobs.ask("new line", film["slot"], ask, ["say", *(["voice"] if hindi else [])]); new = str(got["say"]).strip()
    if not new or new == beat["say"]: return "the line stayed: no better one was found"
    row = dict({k: v for k, v in beat.items() if k not in ("act", "voice")}, say=new, **({"voice": str(got["voice"]).strip()} if hindi else {})); beats = [dict(b) for b in film["beats"]]; beats[cut["beat"] - 1] = row
    fault = V.wording(beats, batch.brief["brand"], batch.lang)
    if fault: return f'the line stayed: the new one could not be spoken ({fault[:120]})'
    seen = batch.jobs.ask("new line true", film["slot"], TRUE.format(facts=facts, never="; ".join(map(str, batch.brief.get("no_go") or [])) or "nothing", old=beat["say"], new=new, show=beat["show"]), ["fine", "problem"], kind="reader", blind=True)
    if not J.yes(seen["fine"]): return f'the line stayed: the fact checker refused the new one ({str(seen["problem"])[:160]})'
    timed(batch, film, beats); film.pop("key", None); film.pop("post", None)  # its strangers are asked about the words that are said now, and the title is written from them
    return f'beat {beat["n"]}: "{beat["say"]}" became "{new}"'


def timed(batch, film, beats):
    """Spoken again through the spending guard (lines that are there already cost nothing) and timed. Silent beats keep their length."""
    for b in beats: b["seconds"] = round(b["end_s"] - b["start_s"], 3)
    film["beats"] = F.timed(beats, batch.speak(beats, batch.speed(film)))


def drop(batch, film, way, cut):
    beat = film["beats"][cut["beat"] - 1]; path, whole = way.desk / "shots.json", way.desk / "shots-with-every-beat.json"; following = film["beats"][cut["beat"]] if cut["beat"] < len(film["beats"]) else {}
    if not whole.is_file(): core.write_json(whole, core.read(path))  # a stop between here and the saved state starts from the whole list again, never from the cut one
    shots = without(core.read(whole), beat["n"], bool(str(following.get("feel")) == "surprise" and following.get("say")))
    timed(batch, film, [dict(b) for b in film["beats"] if b["n"] != beat["n"]]); core.write_json(path, shots, replace=True); film.pop("key", None)
    move = lambda m: str(int(m[0]) - (int(m[0]) > beat["n"])); film["name_on"] = re.sub(r"(?<=beat )\d+|(?<=beats )\d+", move, str(film.get("name_on") or ""))
    return f'beat {beat["n"]} was taken out ({beat["end_s"] - beat["start_s"]:.1f} s without a voice: {beat["show"][:80]})'


def cure(batch, film, way, cut, others=()):
    """Does it. True when the film has other words or beats now: it is played again on its new times. A cure that fails never costs the film. others: what else was said, which its next viewers judge anew."""
    before = film["beats"]
    try:
        how = line(batch, film, cut) if cut["what"] == "new line" else drop(batch, film, way, cut)
    except (J.Limit, J.Stop): raise
    except Exception as error:
        film["beats"] = before; how = "a cure was started and failed"; batch.note("faults.jsonl", film=film["slot"], fault=f"Could not cure ({cut['what']}): " + str(error)[-300:])
    did(film, cut["what"], how); changed = film["beats"] is not before
    for x in cut["rows"]:
        W.trail(film, x, how)
        if not changed: film.setdefault("why_left", {})[M.text(x)] = "tried: " + how
    if changed:
        for x in others: W.trail(film, x, "not touched yet: the film was changed elsewhere and watched again first")
        batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="finished film", found=M.texts(cut["rows"]), decision="fix", reason=how)
    return changed


def told(batch, film, error):
    """rescue_voice: the film was given up because strangers could not follow it without words. It is written once more with a narrator, the same story. True when it goes on."""
    seen = film.get("seen") or []; silent = str((film.get("idea") or {}).get("words", "")).strip().lower() == "none"
    if not batch.build.get("rescue_voice") or not silent or film.get("voice_by") or not left(film, "voice") or not seen or not any(M.starts(x, V.C.LOST) for x in seen[-1]["found"]) or str(batch.brief.get("language", "")).lower().startswith("no words"): return False
    lost = "\n".join("- " + x for x in M.texts(seen[-1]["found"])[:12]); turns = dict(film.get("turns") or {}); V.fresh(film); film["turns"] = turns  # what was done once stays done
    for k in ("session", "post", "sound"): film.pop(k, None)  # "sound" is the silent script that was just given up: it must not come back
    film.update(idea=dict(film["idea"], words="told"), state="script", fixes=0, redo=0, seen=[], way=None, watched="", note="Strangers watched the finished film without words and could not follow it. Tell the same story with a narrator who says what the pictures could not. What they said:\n" + lost)
    did(film, "voice", "a narrator tells it now"); batch.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="voice", decision="a narrator tells it now", reason="Strangers did not understand the finished film from its pictures alone"); batch.save(); return True
