"""What may stop a film, and nothing else may (the owner, 24 Dec 2026: "nothing unless video or brand breaking should ever be strict", "rules kill creativity").

Broken film: it cannot be built, nobody can follow it, or the story stops in the middle. Broken brand: something untrue, something the brand may never be
seen with, or its name never readable. Everything else a reader or viewer says is a remark: the maker hears it once,
does with it what makes the film better, and the best version goes out with the remark in the report. A good film was thrown away three times in one evening
because one viewer still had a small remark after the mending: that is what this file is for."""
import json, os, re, shutil, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import batch_clear as C
import batch_film as F
import batch_guard
import batch_jobs as J
import batch_remarks as M
import batch_versions as VS
import core

BREAKS = ("Never allowed", "Truth or a banned thing", "The story felt stopped", "The story does not finish", C.LOST)
NOBODY = "Nobody would send it or write under it yet: it is correct and leaves people cold. Find the one moment in it that somebody would show a friend, and build that bigger, funnier or warmer"
UNREAD = "Not clear, no reader gave an answer for this script. Read it yourself"
UNSEEN = "Not clear, nobody could watch this film. Watch it yourself before it goes anywhere"
SCRIPTS_NEXT = ('Too weak: `shorts.py change RUN SLOT --words "..."` sends a script back with a wish, `shorts.py swap RUN SLOT` takes the next idea instead. '
                'Good: take "until" out of batch.json. Then start the same command again')
CARD = "The end card is wrong"  # still, after it was made once more: a person looks at this film first
MISSED = "The viewer remembered neither the place or product nor why one would want it"
MOST = 175.0  # seconds. The platforms take three minutes: the only length that is ever refused


WORDS = ("beats", "title", "name_on", "lands_on", "lands_why", "retell", "facts", "sealed", "idea", "speed", "told_at", "own_waits", "hook", "touches", "draft_voice")  # everything that belongs to one telling of a story


def broken(found):
    return [x for x in found if M.starts(x, BREAKS)]


def heard(found, sent):
    """Everything the maker is told, in one list. Being boring is a remark like any other, and the most important one."""
    return list(found) + ([NOBODY] if sent is False else [])  # None: they were asked and did not say


def fresh(film):
    """A film that goes round again starts its counts anew. How it lands and how long its words stand stays."""
    for k in ("acted", "turns", "tried", "redone", "redone_for", "redone_things", "why_left", "trail", "last_cure", "looked", "stills", "stills_drawn", "cured", "unheard", "unwatched", "rest", "mapped", "meant", "cures", "forbidden", "own"): film.pop(k, None)


def go_on(found, sent, mended, mends, fixes):
    """'keep' (nothing to say, or it was said already), 'mend', or 'replace': only a broken film or brand, after it was mended `fixes` times."""
    if all(M.text(x) in (UNSEEN, UNREAD) for x in heard(found, sent)):  # nothing was said, or nobody answered: that is no reason to rewrite or redraw
        return "keep"
    if broken(found):
        return "mend" if mended < fixes else "replace"
    return "mend" if mended < mends else "keep"


def removable(rows):
    """Whether everything that still breaks a film is a thing shown or said that can be left out or drawn anew (a promise that is not true, a banned thing, a figure who looks under 18), and not a story nobody follows."""
    return bool(rows) and all(M.starts(x, BREAKS[:2]) for x in rows)


def urgent(text, again=False):
    """A remark that breaks the film or the brand, as whoever mends it is told: with the one cure that is sure. On 26 Dec 2026 a film was drawn a third time with the monkeys its second drawing had been refused for."""
    if not M.starts(text, BREAKS[:2]):
        return text
    return ("THIS MUST BE GONE: the film cannot go out with it" + (", and a mending has already left it in" if again else "") + ". Take the thing out of the picture and out of the words altogether, or show in its place what is true. A smaller change does not cure it. " + text)


def best(seen):
    """The version that goes out: the least broken one, then the one strangers understood best, then one that somebody would send, then the one with fewer things
    that look wrong, then the newest: it already answers what was said about the one before. The number of small remarks is chance and decides nothing,
    and several strangers always say more than one: versions that were not watched by equally many are only compared by what is broken."""
    fair = len({v.get("viewers", 1) for v in seen}) == 1
    small = lambda v: (sum(M.starts(x, C.PARTLY) for x in v["found"]) // 2, v["sent"] is False, any(M.starts(x, MISSED) for x in v["found"]), sum(M.starts(x, "Picture fault") for x in v["found"]))
    return min(reversed(seen), key=lambda v: (len(broken(v["found"])), M.has(v["found"], UNSEEN), *(small(v) if fair else ())))


SIDE = """You are 12 years old and look at {what}. Version A is {a}. Version B is {b}. Each picture holds ten frames in order, half a second apart, with the second on each frame. Open every one of them. {words}

Which one would you rather send to a friend? Look at three things: in which one is the story easier to follow, in which one does something look wrong or odd on the screen, and in which one is the moment that matters funnier or warmer. A small slip that is over in half a second counts less than one that stays in the picture.

Shape: {{"opened":"yes when you opened every picture, else no","better":"A or B","why":"one plain sentence","wrong_in_better":"what still looks wrong in the better one, or nothing"}}"""


SAME = dict(what="two versions of the same short video, before and after somebody worked on it", words="The words are the same in both: words.md.")


def votes(ask, room, names, turns, about=SAME):
    """What readers who do not know which film is which say about two of them: (0 or 1, why) from everybody who answered. `turns`: who sees them the other way round,
    because what is shown first is liked a little better."""
    def look(turned):
        try:
            got = ask(SIDE.format(a=names[turned], b=names[not turned], **about), ["opened", "better"], kind="reader", folder=room, tools="Read", blind=True)
        except J.Fault as error:
            if isinstance(error, (J.Limit, J.Stop)): raise
            return None
        pick = str(got["better"]).strip().upper()[:1]
        return ("AB".index(pick) ^ turned, str(got.get("why") or "")) if J.yes(got["opened"]) and pick in ("A", "B") else None
    with ThreadPoolExecutor(len(turns)) as pool:
        return [v for v in pool.map(look, turns) if v]


def side_by_side(batch, film, old, new):
    """Counting remarks of single viewers is chance: on 24 Dec 2026 it sent out three films without their last mending, and said that the mended ones were worse.
    When the count prefers an older version, three readers who do not know which is which look at both, and two of them decide. The newest goes out when nobody could say."""
    import batch_pair
    att = batch.folder(film); room = Path(tempfile.mkdtemp(prefix="pair-"))
    try:
        if batch.build["eyes"]:
            import batch_eyes, zlib
            got = batch_pair.compare(lambda *a, **how: batch.jobs.ask("two versions", film["slot"], *a, **how), [dict(video=att / v["video"], beats=(VS.whole(att, VS.number(v["video"]))[1] or film)["beats"] if film.get("tried") else film["beats"], end=batch_eyes.drawn(batch, film, att / v["video"]) if film.get("landed") else None) for v in (old, new)], first=bool(zlib.crc32(film["slot"].encode()) % 2))
            tell = batch_pair.said(got); good = old if batch_pair.older(batch, film, old, new, tell["for_a"], tell["for_b"]) else new
            batch.note("decisions.jsonl", film=film["slot"], title=film["title"], about="two versions", decision=good["video"], votes=[(old["video"], new["video"], "same")[2 if n is None else n] for n, _ in got], seen=tell["verdict"], reason=" / ".join(w for _, w in got)[:600])
            return good
        names = []
        for mark, one in zip("ab", (old, new)):
            files = F.sheets(att / one["video"], room / mark, ((VS.whole(att, VS.number(one["video"]))[1] or film) if film.get("tried") else film)["beats"], dict(cues=[]), film["platform"])["clip"]; names.append(", ".join(f"{mark}/{x}" for x in files if x.endswith(".jpg")))
            for x in (room / mark).glob("buttons-*"): x.unlink()
        same = (room / "a/words.md").read_bytes() == (room / "b/words.md").read_bytes(); shutil.copyfile(room / "a/words.md", room / "words.md")
        about = SAME if same else dict(SAME, words="Their words are not all the same: read a/words.md for the pictures in folder a, and b/words.md for the pictures in folder b.")
        said = [((old, new)[n], why) for n, why in votes(lambda *a, **how: batch.jobs.ask("two versions", film["slot"], *a, **how), room, names, (False, True, False), about)]
        good = old if batch_pair.older(batch, film, old, new, *(sum(v[0] is x for v in said) for x in (old, new))) else new
        batch.note("decisions.jsonl", film=film["slot"], title=film["title"], about="two versions", decision=good["video"], votes=[v[0]["video"] for v in said], reason=" / ".join(v[1] for v in said)[:600])
        return good
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault="Two versions could not be compared, the newest one goes out: " + str(error)[-300:]); return new
    finally:
        shutil.rmtree(room, ignore_errors=True)


def chosen(batch, film):
    """The version that goes out. A broken, unseen or spoiled one never beats a sound one; between two sound ones somebody looks."""
    import batch_ask; batch_ask.carried(batch, film, broken)
    seen = film["seen"]; good, new = best(seen), seen[-1]; home = batch.folder(film)
    def look(a, z):
        got = side_by_side(batch, film, a, z); film["won"] = f"{home.name}/{got['video']}"; return got
    if good is not new and broken(new["found"]) and not broken(good["found"]) and heard(good["found"], good["sent"]):  # the newest one is out: the choice is between those before it
        fit = [v for v in seen[:-1] if v is not good and not broken(v["found"]) and not M.has(v["found"], UNSEEN) and v.get("viewers", 1) > good.get("viewers", 1) and (batch.folder(film) / v["video"]).is_file()]
        return look(best(fit), good) if fit and (batch.folder(film) / good["video"]).is_file() else good
    if good is new and len(seen) > 1 and heard(new["found"], new["sent"]) and len({v.get("viewers", 1) for v in seen}) > 1:  # not watched by equally many, so counting proves nothing: somebody looks at both
        fit = [v for v in seen[:-1] if not broken(v["found"]) and not M.has(v["found"], UNSEEN) and (batch.folder(film) / v["video"]).is_file()]
        clean = [v for v in fit if not heard(v["found"], v["sent"])]; most = max((v.get("viewers", 1) for v in fit), default=0)
        good = best(clean or [v for v in fit if v.get("viewers", 1) == most]) if fit else new  # the earlier version most people watched, unless one had nothing left to say about it
        good = next((v for v in fit if f"{home.name}/{v['video']}" == film.get("won")), good)  # and always the one that won the last time two were seen side by side: a version that lost there does not come back
    if good is new or broken(new["found"]) and not broken(good["found"]) or M.has(new["found"], UNSEEN) or not (batch.folder(film) / new["video"]).is_file():
        return good
    return look(good, new)


def watched(batch, *what):
    """What the stranger said about a drawn film. A viewer job that fails twice says nothing about the film: it is kept, and the report asks a person to look."""
    for turn in range(2):
        try:
            return batch.view(*what)
        except (J.Limit, J.Stop):
            raise
        except Exception as error:
            batch.note("faults.jsonl", film=what[0]["slot"], fault="The viewer gave no verdict: " + str(error)[-300:])
    before = what[0].get("seen") or []
    if before and broken(before[-1]["found"]):  # it was mended because something in it was broken: nobody may assume that this is gone
        raise J.Limit(f"{what[0]['slot']} was mended ({'; '.join(M.texts(broken(before[-1]['found'])))[:160]}) and two viewers in a row failed to look at the new version. Start the same command again, it is looked at then", "unread")
    return [UNSEEN], "", True


def reasons(film, good):
    """Every remark on the version that goes out, with why it was not mended."""
    why, last = film.get("why_left") or {}, (film.get("seen") or [good])[-1]
    late = "" if good is last else "it was mended in a later version, but seen side by side this one is the better film"
    if film.get("trail"):  # what was really done about each of them
        why = {**{x["text"]: f"tried in a later version: {x['what']}. This version goes out all the same" if good is not last else f"a mending was started ({x['what']}) and no later version could be used" for x in film["trail"] if not x["what"].startswith("left. ")}, **why}; late = "a later version was made and this one goes out" if late else ""
    return [M.more(x, f"{M.STAYED}{why.get(M.text(x)) or late}" if why.get(M.text(x)) or late else "") for x in heard(good["found"], good["sent"])]


def replies(said):
    """What the maker did with each remark, from a list of rows or from plain lines."""
    if isinstance(said, dict):
        said = said.get("answered")
    if isinstance(said, list):
        return [(str(x.get("remark") or "")[:120] + ": " + str(x.get("answer") or "")[:240]) if isinstance(x, dict) else str(x)[:360] for x in said][:20]
    return [x.strip(" -*")[:360] for x in str(said or "").splitlines() if x.strip(" -*")][:20]


def weighty(told):
    """What earns a film one more mending after its usual ones: two strangers said it, it looks wrong at a second they could name, the brand was not noticed, or a question the story lives from did not arrive whole.
    On 24 Dec 2026 three films went out with exactly these and the reason "the film is finished", which is no reason."""
    return any(M.starts(x, ("Said again", "Picture fault at", MISSED, C.VITAL)) for x in told)


def owed(film, att, ready):
    """The last look at a film whose remarks nobody has acted on yet (the run was stopped, or the film may be mended once more): it is not drawn and watched again for them."""
    seen = film.get("seen") or []
    return seen[-1] if ready and seen and film.get("acted", film["redo"]) < len(seen) and (att / seen[-1]["video"]).is_file() else None


WEIGH = """You decide for the owner of these short videos what happens with the last remarks about one film. Nothing in it is broken, so every remark is advice. Advice is there to be followed, not to be filed away: whatever makes the film clearer, warmer or funnier gets done. It stays undone only for a reason you could tell the owner to their face.

WHAT THE OWNER WANTS
{taste}

THE STORY, as it is meant
{story}

WHAT A STRANGER STILL SAID, after seeing the newest version once
{told}

WHAT THE MAKER ANSWERED TO THE REMARKS BEFORE
{answered}

{last}
- A remark that starts with "Said again by another viewer" was made by two strangers who know nothing of each other. That is no matter of taste any more: it is mended, unless mending it would spoil something that matters more. Then name what.
- "Picture fault at" a second is something that looks wrong on the screen: it is mended.
- The viewer remembered neither the place or product nor why one would want it: the film did not do its job for the brand. It is mended in the pictures: it does something in the moments people remember, and it can be recognised there. Never with a sales line or a bigger board.
- One stranger's taste against the owner's wishes: the owner's wishes win.
- Do not ask for a change that the pictures cannot carry out (the spoken lines are recorded and stay).

Shape: {{"mend":["the number of each remark that must still be mended"],"left":{{"number of a remark that stays":"why, in one plain sentence"}}}}"""


ROUTED = WEIGH.replace("- Do not ask for a change that the pictures cannot carry out (the spoken lines are recorded and stay).", """- Behind each remark stands where its cause sits, what its cure costs and what was tried. Lengths of silent beats, written words and the real clip at the end can be changed too, and were, when that was tried. Only the spoken lines are recorded and stay.
- A reason for leaving a remark says what was tried and why another try would not help. "Nothing is broken" is no reason.""")


def weigh(batch, film, told, again):
    """What is still said about a film that is good enough to go out: which of it is mended once more, and why the rest stays. Returns what to mend."""
    told = [x for x in told if M.text(x) not in (UNSEEN, UNREAD)]
    if not told:
        return []
    import batch_cause as W, batch_lean
    form, rows = (ROUTED, W.note(told, film)) if W.on(batch) else (WEIGH, M.texts(told)); form = batch_lean.weighed(batch, form)  # "lean_checks": the answerer weighs by what a viewer of the whole film would feel
    if batch.build.get("new_line") or batch.build.get("pace"): form = form.replace("Only the spoken lines are recorded and stay.", "One spoken line may be written and said anew, once a film, and was, when that was tried. The others are recorded and stay.")
    try:
        got = batch.jobs.ask("answerer", film["slot"], form.format(taste=batch.taste, story=film.get("retell") or film["idea"].get("turn"), told="\n".join(f"{i}. {x}" for i, x in enumerate(rows, 1)), answered="\n".join("- " + x for x in film.get("answered") or []) or "- nothing was sent back before",
                last="There is time for one more mending. Send back what is worth it, all of it in one go; nothing, when nothing is." if again else "It was mended as often as a film may be: leave \"mend\" empty and give the reason for every remark. That the film is finished is no reason: " + ("say what was tried and why it did not help." if W.on(batch) else "say what mending it would have spoiled, or say honestly that it is a weakness that stayed.")), ["mend", "left"])
    except J.Fault as error:
        if isinstance(error, (J.Limit, J.Stop)): raise
        got = dict(mend=[], left={})
    number = lambda x: int(re.search(r"\d+", str(x))[0]) if re.search(r"\d+", str(x)) else 0
    mend = sorted({number(x) for x in (got["mend"] if isinstance(got["mend"], list) else [])} & set(range(1, len(told) + 1))) if again else []
    left = {number(k): str(v).strip() for k, v in (got["left"].items() if isinstance(got["left"], dict) else ())}
    film["why_left"] = {**(film.get("why_left") or {} if W.on(batch) else {}), **{M.text(told[i - 1]): left.get(i) or (f"tried: {done}. The answerer gave no reason for leaving it" if (done := W.tried(film, told[i - 1].get("sits_in"), told[i - 1].get("spent")) if W.on(batch) and isinstance(told[i - 1], dict) else "") else "No reason was given: look at this one yourself") for i in range(1, len(told) + 1) if i not in mend}}
    return [told[i - 1] for i in mend]


def give_a_voice(batch, film, found):
    """A story that strangers still do not understand from its pictures alone gets a narrator: the story decides about the voice, not the format it came from."""
    if film["fixes"] and not film.get("voice_by") and str(film["idea"].get("words", "")).strip().lower() != "told" and any(M.starts(x, C.LOST) for x in found) and not str(batch.brief.get("language", "")).lower().startswith("no words"):
        film["idea"] = dict(film["idea"], words="told")
        batch.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="voice", decision="a narrator tells it now", reason="Two strangers did not understand the story from its pictures alone")


def careful(brief):
    """One more sentence for the truth checker when the brand is of a kind where a loose promise hurts somebody or breaks a law. A note, never a refusal."""
    import policy
    hit = policy.REGULATED.search(" ".join(str(x) for x in (brief.get("product_kind"), brief.get("product_action"), brief.get("change_after"), brief.get("takeaway"), *brief.get("kind_words", []))))
    return hit and (f"This brand is of a careful kind ({hit[0]}): anything said or shown that promises health, safety, money, a cure, a win or a sure result is unsupported unless a true thing says it in "
                    "these words, and alcohol, tobacco or medicine is never shown as fun, as brave or as an answer to a problem. Everything else may be as funny and wild as in any other film.") or ""


def script(film, found):
    """A script with nothing broken in it is remembered: a mending that makes it worse, or fails, never costs it."""
    film["doubts"] = [x for x in found if M.text(x) == UNREAD]
    if not broken(found):  # only a script that can be used has carried out the wish
        film.pop("wish", None)
        film["sound"] = {k: film.get(k) for k in WORDS}


def back(film):
    """The last script without anything broken, when a later one could not be used. False when there never was one."""
    if not film.get("sound"):
        return False
    if film.get("wish"):
        film.pop("rework", None); film["doubts"] = [f"What was wished for this script could not be written, so it is the one from before: {film.pop('wish')[:200]}"]
    old = film.pop("sound"); film.pop("key", None); film.update({k: v for k, v in old.items() if v is not None}, state="build", note="")
    for k in ("speed", "told_at", "own_waits"):
        if not old.get(k): film.pop(k, None)
    return True


WAIT = 2.0  # seconds between two tries to put a film in its place


def place(file, out):
    """A finished film goes where finished films lie, whole or not at all. When the old one is open in a player, or the disk is full, the batch pauses:
    the film is kept with everything that was seen of it, and is never given up for a file that could not be written."""
    if not Path(file).is_file():
        shutil.copyfile(file, out); return  # nothing to keep: said the way it always was
    part = out.with_name(out.stem + ".part")
    try:
        part.write_bytes(Path(file).read_bytes())
        for left in (4, 3, 2, 1, 0):
            try:
                os.replace(part, out); return
            except PermissionError:
                if not left: raise
                time.sleep(WAIT)
    except OSError as error:
        raise J.Limit(f"The film {out.stem} is finished, but {out} could not be written ({type(error).__name__}: {str(error)[:160]}). If it is open in a player, close it; if the disk is full, make room. Then start the same command again: the film goes there and nothing is made anew", "file")
    finally:
        try: part.unlink(missing_ok=True)
        except OSError: pass


def deliver(batch, film):
    """The best version that was seen goes out, with what was still remarked, and with the end card the order may have asked for."""
    import core, endcard
    key, films = film["slot"], batch.root / "films"; films.mkdir(exist_ok=True)
    good = chosen(batch, film); VS.restore(batch.folder(film), film, good["video"])
    if batch_guard.stays(batch, film, good): return  # told anew, and strangers liked the film from before better: that one stays out
    long = good["long"]; film["shown"] = good.get("understood"); film["remarks"] = M.records(reasons(film, good) + F.doubt(batch.folder(film)) + (film.get("doubts") or []), film.get("beats"), good.get("long"))
    place(batch.folder(film) / good["video"], films / (key + ".mp4"))
    for k in ("watched", "join_seen", "said_back", "seats", "card_seen"): film.pop(k, None)
    bare = batch.folder(film) / str(good["video"]).replace("video-", "plain-"); film.pop("plain", None)
    if film.get("landed") and bare.is_file() and bare.name != good["video"]:  # the film as it was before its clip goes along: another clip can be joined on without drawing anything again
        shutil.copyfile(bare, batch.folder(film) / "plain.mp4"); film["plain"] = core.file_id(films / (key + ".mp4"))
    if good.get("of") is not None: film["watched"] = good["of"]  # the very file its last viewer saw. Whatever changes the film after that empties this
    if batch.card:  # a card that cannot be added never costs the film
        try:
            with F.step("end card", key):
                import batch_ask
                long = batch_ask.card(batch, film, films / (key + ".mp4"), batch.folder(film) / good["video"])
                looked(batch, film, films / (key + ".mp4"), long - endcard.SECONDS)
        except Exception as error:
            batch.note("faults.jsonl", film=key, fault="The end card could not be added, the film is delivered without it: " + str(error)[-300:])
    if not batch.card and not film.get("landed") and batch.clips.get(film["platform"]):
        film["remarks"].append(M.record(f"It ends without the real place or thing. If you want it there: shorts.py land {batch.root.name} {key} --words NAME, with one of: {', '.join(batch.clips[film['platform']])}"))
    batch.clean(film)
    with batch.lock:
        film.pop("was", None); film.update(state="done", seconds=long); batch.save()
    landed(batch, film, films / (key + ".mp4"))


def landed(batch, film, file):
    """One line the moment a film lies where finished films lie: whoever runs the batch shows it to the person then, not at the end. Then its facts are measured."""
    batch.note("ready.jsonl", slot=film["slot"], file=str(file), title=film.get("title") or film["idea"].get("title"))
    import batch_facts
    batch_facts.write(batch, film, file)


def looked(batch, film, file, end):
    """Something was joined on after the last viewing: when this run asks for it, somebody looks at the new end."""
    import batch_ask
    if batch_ask.on(batch, "join_viewer"): batch_ask.join_viewer(batch, film, file, end)


def rescue(batch, film, error):
    """A film that failed on its way is not lost when something good is already there: the version without anything broken goes out, or, for a film that a person
    asked to change, the film they already had. True when the film is done."""
    import batch_ask; batch_ask.carried(batch, film, broken)
    if film.get("seen") and not broken(best(film["seen"])["found"]):
        deliver(batch, film)
        if film.get("seen"): film["remarks"] = film["remarks"] + [M.record("A later mending failed, so this is the version before it")]; batch.save()  # else the film from before won, and that is said
        return True
    return before(batch, film, error)


def before(batch, film, error, said=False):
    """The film from before goes out again, whole: its video, its words, its voice and what it was drawn from. `said` is what the report says about it, when it is not that something failed."""
    was = film.get("was")
    if not was:
        return False
    here = batch.folder(film); kept = here / was["folder"]; out = batch.root / "films" / (film["slot"] + ".mp4"); out.parent.mkdir(exist_ok=True)
    if (kept / "desk").is_dir():  # the next change starts from the film the person knows
        core.clear(here / "desk"); shutil.copytree(kept / "desk", here / "desk", ignore=shutil.ignore_patterns("voice.wav"))
        for one in VS.VOICE:  # and its voice: a change may have recorded another one
            if (kept / one).is_file(): (here / one).write_bytes((kept / one).read_bytes())
    videos = sorted(kept.glob("video-*.mp4"), key=lambda p: p.stat().st_mtime) + [p for p in [kept / "film.mp4"] if p.is_file()]  # best the very file that was out
    if not out.is_file() and videos:
        place(videos[-1], out); landed(batch, film, out)
    wish, again = film.pop("change", None) or film.get("changed"), was.get("review")
    if said is False: batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="second look" if again else "change", decision="the film from before stays", reason=str(error)[:400])
    had = [x for x in was["had"].get("remarks") or []]  # what was said about the film from before is true of it again
    with batch.lock:
        film.update({k: v for k, v in was["had"].items() if v is not None}, state="done", seen=[], remarks=[*had, *([said] if said else [])] if said is not False else [*had, M.record("The film was looked at anew and could not be finished that way, so this is the film from before" if again else f"The change you asked for could not be made, so this is the film from before. You asked: {str(wish)[:200]}")])
        film["session"] = was["had"].get("session")  # also when it is empty: whoever drew the failed change remembers another film
        if was["had"].get("watched") is None: film.pop("watched", None)
        for k in ("setting", "landing", "held", "sealed", "speed", "told_at", "own_waits"):  # it stands on the setting it was made on, also when that was the first one
            if k in was["had"] and was["had"][k] is None: film.pop(k, None)
        film.pop("was", None); film.pop("changed", None); film.pop("rework", None); film.pop("review", None); batch.save()
    return True


def retime(film, takes, longer):
    """New lengths for silent beats of a film that is played from a shot list. Spoken beats keep the length of their words, and together they never pass what the platforms take."""
    had = {b["n"]: b["end_s"] - b["start_s"] for b in film["beats"]}; more = {n: v - had[n] for n, v in longer.items() if n in had and v > had[n]}
    over = sum(longer.get(n, v) for n, v in had.items()) - MOST
    if more and over > 0:
        share = max(0, 1 - over / sum(more.values())); longer = {n: round(had[n] + more[n] * share, 2) if n in more else v for n, v in longer.items()}
    for b in film["beats"]:
        b["seconds"] = longer[b["n"]] if b["n"] in longer and not b.get("say") else round(b["end_s"] - b["start_s"], 3)
    film["beats"] = F.timed(film["beats"], takes, **F.breaths(film))


def unspoken(beats):
    """A line of a narrated film that is only written on the picture (the owner, 25 Dec 2026: the narrator says it, like the rest). Sent back once: it never costs a film. A name or a label of up to three words may stand there."""
    mute = next((b for b in beats if not (b.get("say") or "").strip() and len(str(b.get("written") or "").split()) > 3), None)
    return f'This film has a narrator, so the narrator says every line, also the first: "{mute["written"]}" is only written. Move it into "say" (and "voice" where the script has one), or leave it out.' if mute and any(b.get("say") for b in beats) else ""


def wording(beats, brand, lang):
    """What the narrator may never say, and the two writings a Hindi line needs. Empty when the lines can be spoken."""
    words = " ".join(f"{b.get('say') or ''} {b.get('written') or ''}" for b in beats)
    if re.search(r"[\u2013\u2014]|https?://|www\.", words):
        return "No dashes and no web address in a spoken or a written line."
    if lang != "hi":
        for b in beats:
            b.pop("voice", None)  # only a Hindi script has a second writing for the narrator
        return ""
    for b in beats:
        say, said = (b.get("say") or "").strip(), str(b.get("voice") or "").strip()
        if bool(say) != bool(said) or say and (not re.search(r"[\u0900-\u097f]", said) or re.search(r"[A-Za-z0-9]", said)):
            return 'Every spoken beat needs both "say" (Roman letters) and "voice": the same line in Devanagari only, every word, with no Roman letter and no digit. A silent beat has neither.'
    return ""


def length(desk, frames, beats, fps):
    """How long the film really is: the script's length is a proposal. Whoever draws it may take more time or less by writing "frames" into frames.json. Words that
    are spoken keep their place, so a film never ends before its last word."""
    try:
        want = int(json.loads((desk / "frames.json").read_text(encoding="utf-8-sig")).get("frames") or frames)
    except (OSError, ValueError, TypeError, AttributeError):
        return frames
    words = [b["end_s"] for b in beats if b.get("say")]
    return max(round((max(words) if words else 3) * fps), min(want, round(MOST * fps)))


def ending(batch, film, card):
    """What the maker of the pictures must know: the real shot at the end is joined by code. Without this one film showed the real place twice (24 Dec)."""
    import batch_landing as L
    real = L.landing(batch, dict(film, platform=card["platform"]))
    return dict(after_your_last_frame=L.told(real, L.way(batch) == "lead")) if real else {}


CHANGE = """The film in this folder is finished. The person it was made for watched it and wants this changed:

{note}

Show nothing untrue about the place or product. What is known to be true:
{facts}

Read script.json, scene.tsx{stage}, cues.json and frames.json first, and RULES.md for how the parts work. Look at the look-*.jpg files: they are frames of the film as it is. Then change scene.tsx{stage} and cues.json. Do what the note is after, not only its words: when it says a moment is dull, unclear or too long, find out why and make that moment good. Keep what already works. You decide the timing: move, stretch or cut the parts that have no spoken words as the film needs it, and when the whole length changes write it as "frames" into frames.json. Update "look" in frames.json so the changed moments are shown, and answer with one line."""


def change(batch, film, desk, first, tools):
    """The scene of a finished film, changed the way a person asked. The voice and the ready parts beside it are the newest ones."""
    shutil.copyfile(desk.parent / "voice.json", desk / "voice.json")
    for name in ("RULES.md", "FINE.md"):
        if (desk / name).is_file():
            shutil.copyfile(J.HOME / "references" / dict([("RULES.md", "scene-rules.md"), ("FINE.md", "high-fidelity.md")])[name], desk / name)
    _, film["session"] = batch.jobs.run("scene change", film["slot"], CHANGE.format(note=film["change"] + "".join("\n\n" + x + "." for x in ending(batch, film, batch.cards[film["slot"]]).values()), facts="\n".join("- " + str(f["statement"]) for f in batch.brief["facts"].values()), stage=" and stage.tsx" if first else ""), folder=desk, tools=tools)
    film.update(first=first, way="code", changed=film.pop("change"))


NEW_WORDS = """The script was written again for this wish: script.json and voice.json are new. Go through them beat by beat and fit the pictures, their length and every sound to them. Keep the people, the place, the look and every moment that still fits. A beat that is new gets its picture, a beat that is gone leaves the film."""


def rework(film, desk, script):
    """The words of a finished film were written again: its scene is kept and fitted to them. One that was played from a shot list gets a new list."""
    note = film.pop("rework", None)
    if not note:
        return
    if (desk / "play.json").is_file():  # its new list is drawn the way the film was
        import batch_play
        batch_play.dress(film, desk, {})
    if film.get("way") == "code" and (desk / "scene.tsx").is_file():
        (desk / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
        film["change"] = note + "\n\n" + NEW_WORDS
    else:
        core.clear(desk); film.pop("session", None)


def told_so(film, voice, speed):
    """How a person wants this film told. Nobody else changes it afterwards."""
    if voice: film["idea"], film["voice_by"] = dict(film["idea"], words=voice), "the person"
    if speed: film["speed"] = speed


def asked_for(run, slot, note, words=False, voice="", speed=None):
    """`change RUN ig-01 "what should change"`: a finished film goes back to be drawn once more. The next `batch RUN` does it. With `words` its script is written
    again first, the same story: for a narrator, a clearer line, another question or ending. `voice` is how it is told from then on (told, few, none), `speed` how fast this one film is told."""
    import core
    path = J.HOME / "runs" / core.identifier(run) / "batch/state.json"
    core.check(path.is_file(), f"runs/{run} has no batch yet")
    state = core.read(path); film = (state.get("films") or {}).get(slot)
    core.check(film and film.get("beats") and film.get("tries"), f"{slot} is not a film of this run that was made")
    core.check(str(note or "").strip(), "Say what should change, in the person's own words")
    retold = bool(words); old = {k: film.get(k) for k in WORDS}  # the telling as it is now, before anything is changed
    core.check(speed is None or .8 <= speed <= 1.5, "--speed is how fast the narrator is played, between 0.8 and 1.5 (how fast this film is told now stands in films/report.md)")
    film.pop("spared", None)  # what readers of the script before would not have missed is no matter of this wish
    if speed:
        words = True  # other times for every line: the script is timed again, so its pictures are fitted again too
    if film.get("state") in ("script", "read", "build") and not (path.parent / slot / f"t{film['tries']}" / "desk").is_dir():  # only the script exists yet
        told_so(film, voice, speed); wish = "\n".join(x for x in (film.get("wish"), str(note).strip()) if x)
        film.update(state="script", fixes=0, wish=wish, note="The person this film is for read the script and wants: " + wish, sound=film.get("sound") or old)
        core.write_json(path, state, replace=True)
        return dict(state="CHANGE NOTED", script=slot, next=f"python -B -X utf8 scripts/shorts.py batch {run}")
    core.check((path.parent / slot / f"t{film['tries']}" / "desk").is_dir(), f"The working files of {slot} are gone, it can only be made new")
    words = words or bool(voice) or bool(film.get("rework"))  # its script is on the way to being written again: the new wish goes the same way
    here = path.parent / slot / f"t{film['tries']}"; turn = len(list(here.glob("before-*"))) + 1  # what is there now is never lost: the person may like it better
    kept = here / f"before-{turn}"; kept.mkdir(); shutil.copytree(here / "desk", kept / "desk", ignore=shutil.ignore_patterns("node_modules", "look*"))
    for one in VS.VOICE:
        if (here / one).is_file(): (kept / one).write_bytes((here / one).read_bytes())
    for one in [*here.glob("video-*.mp4"), *here.glob("plain-*.mp4")]:
        one.rename(kept / one.name)
    done = path.parents[1] / "films" / f"{slot}.mp4"
    if done.is_file():
        shutil.copyfile(done, kept / "film.mp4")
    waiting = [film[k] for k in ("change", "rework") if film.get(k)][:1]  # said twice before the batch ran: both count
    film.setdefault("was", dict(folder=kept.name, had={**{k: film.get(k) for k in ("seconds", "post", "way", "first", "session", "landed", "watched", "remarks", "setting", "landing", "held")}, **old}))
    film["was"].update({k: True for k, now in dict(retold=retold, heard=voice or speed).items() if now}, asked="\n".join(x for x in (film["was"].get("asked"), str(note).strip()) if x))  # told anew: it has to win against the film from before. Not when another voice or pace was wished for: readers hear nothing
    if words:
        told_so(film, voice, speed); wish = "\n".join(waiting + [str(note).strip()]); film.pop("change", None)
        fresh(film); film.update(state="script", fixes=0, redo=0, seen=[], wish=wish, rework=wish, sound=film.get("sound") or old,
                    note="The person this film was made for watched it and wants this changed. It stays the same story with the same people in the same place; change what the wish needs and nothing that works: " + wish
                         + ("\n\nWhat strangers stumbled over in it, to be mended on the way where it goes with the wish:\n- " + "\n- ".join(x[:300] for x in M.texts(film["remarks"][:12])) if film.get("remarks") else ""))
    else:
        fresh(film); film.update(state="build", change="\n".join(waiting + [str(note).strip()]), redo=0, seen=[])
    film.pop("post", None); film.pop("review", None); film["watched"] = ""
    core.write_json(path, state, replace=True)
    return dict(state="CHANGE NOTED", film=slot, **({"told_so_far_at": old.get("speed") or old["told_at"]} if speed and (old.get("speed") or old.get("told_at")) else {}), next=f"python -B -X utf8 scripts/shorts.py batch {run}")


def stands(batch, film, home):
    """Whether any other film, of this run or another one, was made on this stage. A stage belongs to the brand and the format, not to one run."""
    import batch as B, core
    for path in batch.root.parent.glob("*/batch/state.json"):
        try:
            root = path.parents[1]; mine = root == batch.root; films = batch.s["films"] if mine else core.read(path).get("films") or {}
            if not mine and core.read(root / "brief.json")["brand"] != batch.brief["brand"]: continue
            cards = batch.cards if mine and len(batch.cards) > 1 else B.cards(root); stock = {} if mine else core.read(path).get("stock") or {}  # another run may have played its format on a stage of another name (switch "stage_stock")
            where = lambda c: batch.home(c) if mine else batch.stages / stock[c["group"]] if stock.get(c["group"]) else batch.stage_of(c)
            if any(f.get("beats") and k in cards and not (mine and k == film["slot"]) and where(cards[k]) == home for k, f in films.items()): return True
        except (OSError, KeyError, ValueError): continue
    return False


def retire(batch, film):
    """The people and things of a format's stage were drawn for the film that is given up. When no other film stands on it, the next story gets a stage of its own:
    a duck is not played by the figures nobody understood. The old one stays beside it."""
    home = batch.home(batch.cards[film["slot"]])
    if film.get("first") and (home / "stage.tsx").is_file() and not stands(batch, film, home):
        home.rename(home.with_name(f"{home.name}-before-{len(list(home.parent.glob(home.name + '-before-*'))) + 1}"))


def land(run, slot, clip):
    """`land RUN ig-01 --words NAME`: a finished film gets a real clip of the brand as its last picture, or another one than it has. Nothing is drawn again."""
    import batch, core, batch_landing as L
    b = batch.Batch(run, only=[slot]); film = b.s["films"][slot]; out = b.root / "films" / f"{slot}.mp4"; real = b.clips[film["platform"]].get(clip)
    core.check(film.get("state") == "done" and out.is_file(), f"{slot} is not finished yet")
    core.check(real, f"No real clip is called {clip}. There are: {', '.join(b.clips[film['platform']]) or 'none, cut one with adapters/brand_clip.py'}")
    core.check(not b.card, "This order has an end card, a film ends only once"); L.usable(real, clip)
    plain, had = b.folder(film) / "plain.mp4", film.get("plain"); plain.parent.mkdir(parents=True, exist_ok=True)
    if not (had and plain.is_file() and had == core.file_id(out)):  # the film as it was before any clip was joined on
        core.check(not film.get("landed"), f"{slot} was drawn to end on a clip. Another one: change {run} {slot} --words ...")
        plain.write_bytes(out.read_bytes())
    whole = bool(film.get("watched")) and film["watched"] == core.file_id(out)  # somebody saw this very file, so only its new end is unseen
    lead = film.get("landed") == "lead"  # its music runs on into a clip. A film that came to its own close keeps the join that fits it: `again` mixes it anew
    long = L.join(b, plain, real, slot, lead, L.said_until(b.folder(film)), out)
    film.update(landed="lead" if lead else True, lands_on=clip, plain=core.file_id(out), seconds=long, remarks=[x for x in film.get("remarks") or [] if not M.starts(x, "It ends without the real")], watched="")
    looked(b, film, out, long - float(real.get("seconds", 3)))
    if not whole: film["watched"] = ""
    b.save()
    import batch_facts
    batch_facts.write(b, film, out)
    return dict(state="LANDED", film=slot, clip=clip, seconds=long, file=str(out))


def swap(run, slot, note=""):
    """`swap RUN ig-01`: this film's idea is given up and the next one takes its place. With `note` (what was wrong with it) new ideas are written that know it. What was made stays in its folder, and the film before it in before-swap."""
    import batch, core
    path = J.HOME / "runs" / core.identifier(run) / "batch/state.json"
    core.check(path.is_file() and slot in (core.read(path).get("films") or {}), f"{slot} is not a film of this run")
    b = batch.Batch(run, only=[slot]); film = b.s["films"][slot]; out = b.root / "films" / f"{slot}.mp4"
    had, moved = json.loads(json.dumps(film)), None
    old, desk = film.get("title"), b.dir / slot / f"t{film['tries']}"
    if film["tries"] >= batch.TRIES and desk.is_dir():  # the next one gets the same number: what was made keeps its own folder
        moved = desk.rename(desk.with_name(f"{desk.name}-before-{len(list(desk.parent.iterdir()))}"))
    film["tries"] = min(film["tries"], batch.TRIES - 1)  # a person's wish is not one of the batch's own tries
    def stay():  # nothing to swap it for: the film is exactly what it was
        if moved: moved.rename(desk)
        film.clear(); film.update(had); b.save()
    if note:
        pool = b.s["pool"].setdefault(film["group"], []); older = list(pool); b.lessons[film["group"]] = f"- {old}: the owner watched it as a finished film and says: {note}"
        try:
            b.fill(film["group"], 1)
        except Exception:
            stay(); raise
        pool[:] = [i for i in pool if i not in older] + older  # the ideas that know what was wrong come first
    if not b.next_idea(film):
        stay()
        core.check(False, f"No other idea for {slot} could be found, so it stays as it is: {b.stop or 'the pool is empty'}")
    retire(b, had)
    if out.is_file():
        (b.dir / slot).mkdir(exist_ok=True); shutil.move(out, b.dir / slot / f"before-swap-{len(list((b.dir / slot).glob('before-swap-*'))) + 1}.mp4")
    film.pop("post", None); b.save()
    return dict(state="SWAPPED", film=slot, was=old, now=film["idea"]["title"], next=f"python -B -X utf8 scripts/shorts.py batch {run}")
