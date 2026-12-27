"""Speed without a check left out. The owner's goal of 26 Dec 2026 is ten finished films in 25 minutes; the run of that day took 228 minutes, and half of
all the minutes its ten films stood on the clock were waiting: seven films waited two hours for the first film of their format, scripts waited for the
slowest script of their round, and every step of a film stood in line behind the one before it.

Time is won here by not waiting, by working side by side and by making shared things once. Four switches under "build" in batch.json:

  own_pace     every film goes its own way from its idea to its file: a script is read alone and no round waits for its slowest script, all films of an
               order are worked on at once, a voice is checked while its shot list is written, what a film's pictures promise is read while its
               viewers watch, and its title and caption are written when it is finished
  ideas_wide   the ideas of a format are written by several writers side by side; the same pickers choose
  stage_stock  a format that has no stage is drawn in the stage of this brand that fits it best: nothing is built inside an order when the brand has one
  one_look     a film played from a shot list goes to its viewers as it was first drawn, while two strangers see its still pictures; the writer's own look
               and the first mending are then one turn, with everything known

No reader, viewer or check is left out by any of them. Nothing here knows any brand, format or film."""
import math, threading, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import re
import core, batch_cause as W, batch_film as F, batch_jobs as J, batch_ledger as L, batch_sight, batch_pace, batch_parts, batch_play as P, batch_remarks as M, batch_rooms, batch_round as R, shots as S

WIDE = 12     # films worked on at once, at most
WRITERS = 3   # idea writers of one format at the same time
WORLD = 9000  # letters of one stage's own list that the chooser reads

LEANS = ("",
         "\nTwo other writers are writing ideas for this same order at this very moment. Leave the first thing that comes to mind to them: start from the true things further down the list, and from the people and the moments a first thought skips.\n",
         "\nTwo other writers are writing ideas for this same order at this very moment, and they keep to the kind the way of telling has. More than half of yours are of another kind, wherever the same way of telling can carry them.\n")

STOCK = """Short cartoon videos for {brand} ({kind}) will be told in the way described below. Each is played in a little 3D world that is drawn and tested already: its people, its animals, its places and its things. A new world takes more than an hour to build, so these videos are played in one that exists, when one fits.

THE WAY OF TELLING
{format}

THE WORLDS THIS BRAND HAS, each with what its own list says of it
{worlds}

In which of these worlds can stories told this way live best? Think of four different stories this brand could tell this way, and of who must be in them: how many people, of which ages, which animal or thing as the hero, in which places. A world fits when it has figures for them and its places are the brand's: a shot list places, dresses, turns and moves every figure anew, and a small thing for one story is built from blocks. A world does not fit when the way of telling lives from a kind of figure that it does not have: an animal as the hero where there are only people, a crowd of different people where there are two.

Shape: {{"world":"the name of the one that fits best, or none","why":"one plain sentence","missing":["what stories told this way would want and this world lacks, each in a few words; empty when nothing"]}}"""

FIRST = """Your shot list was drawn, and people who know nothing about this video have already seen it: {who}. {untouched}This is your one look at your own film, with everything they said beside it.

The files {names} in this folder show its frames, each with its frame number and second; the red shade is where the app's own buttons and text cover the picture. Read them all.

WHAT THE VIEWERS OF THE FILM SAID
{fix}

What they saw and told:
{seen}
{anew}{stills}{camera}
Do three things in this one turn.

FIRST, mend what the strangers stumbled over. Something broken is always mended. Everything else is advice, and advice is followed unless you have a better reason: what was not understood gets clearer, what was dull gets livelier, what looked wrong gets right. A remark that starts with "Said again by another viewer" came from two strangers: a patch will not do, that moment goes or is shown in another way.

SECOND, {check}

THIRD, {direct}

The spoken lines are recorded and stay as they are. A beat that is right and strong stays exactly as it is.

Send only what changes, as {{"things": {{...}}, "beats": [...], "answered": [{{"remark": "in a few words", "answer": "what you did about it, or why you left it"}}]}}, with an answer for EVERY remark of the viewers: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is. If nothing must change, send {{"done": true}}."""


def paragraphs():
    """The two paragraphs of the usual look, word for word: what the writer checks and what the director makes better. One wording for both ways."""
    rows = [x for x in P.SHOTS_LOOK.split("\n") if x.startswith(("Check every beat", "Then look again as its film director"))]
    core.check(len(rows) == 2, "batch_play.SHOTS_LOOK no longer holds the two paragraphs the one look is made of")
    return rows[0][0].lower() + rows[0][1:], rows[1].replace("Then look again as its film director", "look as its film director", 1)


class Beside:
    """One piece of work done beside a film's own thread. `result` waits for it and gives what it gave, or raises what it raised."""

    def __init__(self, work):
        self.out = self.error = None
        def run():
            try: self.out = work()
            except BaseException as error: self.error = error
        self.thread = threading.Thread(target=run, daemon=True); self.thread.start()

    def result(self):
        self.thread.join()
        if self.error: raise self.error
        return self.out


def guarded(side, work, *a, **how):
    """`work` done while `side` runs beside it. When `work` fails, the side work is waited for before the fault goes on: a second try of the same film
    never meets the first try's thread at the same file, and nothing is asked and paid twice at the same moment."""
    try:
        return work(*a, **how)
    except BaseException:
        if side: side.thread.join()
        raise


# ---- own_pace
def lanes(batch):
    """How many films are worked on at once when nobody said a number: all of them, up to twelve, when every film goes its own way."""
    return max(6, min(WIDE, len(batch.cards))) if batch.build["own_pace"] else 6


def alone(batch, films, send=None):
    """Write, read, mend or replace: every film by itself, until its script passed or it is out of ideas. `send` takes each film on to its drawing at once.
    On 26 Dec 2026 a script that was ready waited up to five minutes for the slowest script of its round, three rounds long."""
    todo = [f for f in films if f["state"] in ("script", "read")]; seats = threading.BoundedSemaphore(max(1, batch.lanes))  # as many at once as the batch works on films
    def one(film):
        since = None
        try:
            while film["state"] in ("script", "read") and not batch.stop:
                if batch.held(film):  # its format has no stage yet and another film or run is building it
                    since = since or time.time(); time.sleep(.5); continue
                if since: batch_pace.waited(film, "the setting of its format", time.time() - since); since = None
                if film["state"] == "script":
                    with seats: batch.one_script(film)
                    if film.get("waits") or film["state"] != "read":  # its files are not there yet, it is out of ideas, or the script before a failed mending goes on
                        if send: send([film] if film["state"] == "build" and not film.get("waits") else [])
                        return
                with seats: left = batch.reading([film], send)
                if left is None: return  # nobody could read it: the batch pauses
                if not left:  # it passed and was sent on by its reading, or it is out of ideas: from here its own thread decides, nobody here looks at it again
                    if send: send([])
                    return
        except Exception as error:  # the films that wait for this one's stage would wait for ever: the batch stops, as it does in a round
            batch.fault(None, error); raise
    with ThreadPoolExecutor(max(1, len(todo))) as pool:
        list(pool.map(one, todo))


def spoken(batch, film, way, speak):
    """The voice track and its speech check, made beside the shot list of a film that goes its own way: one check runs at a time, and ten films
    arrive at it together. Returns what to wait for before anything is built."""
    if batch.build["own_pace"] and isinstance(way, P.Player) and not film.get("change") and batch.cfg.get("until") != "drawn":
        return Beside(speak)
    speak(); return None


def posted(batch):
    """Titles and captions for the films that are finished so far, beside the films still on their way: the order does not wait for them after its last film.
    One writing at a time; a film that finishes meanwhile is taken by the next one, or by the batch's own last call."""
    if not batch.build["own_pace"] or batch.stop: return
    with batch.lock: gate = batch.__dict__.setdefault("titling", threading.Lock())
    def run():
        if not gate.acquire(blocking=False): return
        try:
            batch.titles()
        except J.Limit as error:  # a pause is a pause for the whole batch, as everywhere
            batch.fault(None, error)
        except Exception as error:  # a title never holds a film back, and never stops the films still on their way: the batch's last call writes it again
            batch.note("faults.jsonl", film=None, fault=f"Titles could not be written beside the films, they are written at the end: {type(error).__name__} {str(error)[-300:]}", trace="")
        finally:
            gate.release()
    side = threading.Thread(target=run, name="titles", daemon=True); batch.side.append(side); side.start()


# ---- ideas_wide
def ideas(batch, count, ask):
    """`count` ideas for one format. ask(n, lean) is one writer's job. With the switch three writers write a third each at the same time, each leaning
    another way so that they do not write the same ideas; a writer that fails costs only its own part."""
    if not batch.build["ideas_wide"] or count < 2 * WRITERS:
        return ask(count, "")
    each = math.ceil(count / WRITERS)
    def one(i):
        try:
            return ask(each, LEANS[i % len(LEANS)])
        except (J.Limit, J.Stop):
            raise
        except J.Fault as error:
            return error
    with ThreadPoolExecutor(WRITERS) as pool:
        got = list(pool.map(one, range(WRITERS)))
    good = [(i, g) for i, g in enumerate(got) if isinstance(g, dict) and isinstance(g.get("ideas"), list)]
    if not good:
        raise next((g for g in got if isinstance(g, Exception)), J.Fault("The idea writers returned nothing"))
    rows, seen = [], set()
    for i, g in good:
        for idea in g["ideas"]:
            if isinstance(idea, dict) and idea.get("id"):
                idea = dict(idea, id=str(idea["id"]) if str(idea["id"]) not in seen else f"{idea['id']}-{'abc'[i % 3]}{len(seen)}")  # two writers may name an idea alike
                seen.add(idea["id"])
            rows.append(idea)
    kinds = Counter(str(g.get("format_kind") or "").strip().lower() for _, g in good if str(g.get("format_kind") or "").strip())
    return dict(format_kind=kinds.most_common(1)[0][0] if kinds else "", ideas=rows)


# ---- stage_stock
def home(batch, card):
    """The stage a format's films are drawn on: its own, or the one of this brand that was chosen for it in this run."""
    name = (batch.s.get("stock") or {}).get(card["group"])  # read always: the switch only decides whether a stage is chosen, never where finished films stand
    return batch.stages / name if name else batch.stage_of(card)


def kept(batch):
    """The stages of this brand that a film can be played on now, in this run's grade: each has its board, none is an older version or still being opened."""
    out = []
    for where in sorted(batch.stages.iterdir()) if batch.stages.is_dir() else []:
        if not where.is_dir() or "@v" in where.name or "-before-" in where.name or where.name.endswith("-fine") != bool(batch.fine): continue
        if (where / "stage.tsx").is_file() and P.ready(where) and not (where / "opening.txt").is_file() and not batch_rooms.foreign(where, batch.brief["brand"]): out.append(where)
    return out


def stock(batch):
    """Before any idea is written: every format of this order that has no stage of its own is given the stage of this brand that fits it best, when one does.
    Its ideas and scripts are then written for that world from the first minute, and its films are played from shot lists like every film on a stage that exists.
    The people and places of a format are never built inside an order when the brand has them (the owner, 26 Dec 2026). A format that no stage fits builds one as before."""
    if not batch.build["stage_stock"] or batch.paint or batch.series or batch.stop:
        return
    have, todo = batch.s.setdefault("stock", {}), {}
    for slot, card in batch.cards.items():
        own, films = batch.stage_of(card), [f for f in batch.s["films"].values() if f["group"] == card["group"]]
        if card["group"] in have or card["group"] in todo or (own / "stage.tsx").is_file() or batch_parts.holder(batch, own) or any(f.get("way") or f.get("seen") or f.get("beats") for f in films) or (batch.s.get("casts") or {}).get(card["group"]):
            continue  # it has its own, another run builds it now, or its stories are written already, for a world of their own
        todo[card["group"]] = card
    mine = kept(batch); rooms = batch_rooms.offered(batch, mine) if todo else []; worlds = mine + rooms  # (rooms: ready ones of the skill, switch "starter")
    if not todo or not worlds:
        return
    listed = "\n\n".join(f"WORLD {w.name}\n{S.words(core.read(w / 'board.json'), story=True)[:WORLD]}" for w in worlds)
    furnishing, broken = threading.Lock(), {}
    def one(row):
        group, card = row
        try:
            import json
            got = batch.jobs.ask("stage stock", group, STOCK.format(brand=batch.brief["brand"], kind=batch.brief.get("product_kind") or "product", format=json.dumps(card["format"], ensure_ascii=False, indent=1), worlds=listed), ["world"])
            name = str(got.get("world") or "").strip(); name = next((w.name for w in worlds if w.name.lower() == name.lower()), "")
            missing = [str(x).strip()[:120] for x in (got.get("missing") if isinstance(got.get("missing"), list) else []) if str(x).strip()][:8]
            room = next((r for r in rooms if r.name == name), None); short = name
            if room:  # copied once, in the brand's name, and from then on a setting of this brand
                with furnishing:
                    if room.name in broken: raise broken[room.name]  # one try for the whole order: what does not build for one format does not build for the next
                    try: name = batch_rooms.furnish(batch, room).name
                    except (J.Limit, J.Stop): raise
                    except Exception as error: broken[room.name] = error; raise
            with batch.lock:
                have[group] = name; batch.save()
            batch.note("decisions.jsonl", film=group, about="the stage of a format", decision=f"played in the skill's ready room {short}, copied as {name}" if room else f"played in the stage {name}" if name else "no stage of this brand fits: its first film builds one",
                       reason=(str(got.get("why") or "").strip()[:400] + (" It lacks: " + "; ".join(missing) if missing and name else "")).strip(), format=card.get("name"))
        except (J.Limit, J.Stop) as error:
            batch.fault(None, error)
        except Exception as error:  # nobody could choose: the format is made as before, and asked again at the next start
            batch.note("faults.jsonl", film=group, fault=f"No stage could be chosen for this format, so its first film builds one as before: {type(error).__name__} {str(error)[-300:]}", trace="")
    with ThreadPoolExecutor(max(1, len(todo))) as pool:
        list(pool.map(one, todo.items()))


# ---- one_look
def one_look(batch, film, way):
    """Whether this film's first drawing goes to its viewers as it is, and its writer looks once afterwards, with everything they said.
    Only a film played from a shot list that nobody asked to change, and only with the short check, which then looks at the changed beats alone."""
    fast = bool(batch.build["one_look"] and batch.build["short_check"] and isinstance(way, P.Player) and not film.get("looked") and (not film.get("seen") or film.get("looked") is False)
                and not (film.get("review") or film.get("change") or film.get("changed")) and batch.cfg.get("until") != "drawn")
    if fast: film.setdefault("looked", False)  # a film that was looked at the usual way and watched (an earlier sitting without the switch) never counts as owing a look
    return fast


def stills(batch, film, way, folder):
    """Two strangers look at the still pictures of the first drawing while the film is rendered and watched. Returns once the pictures are drawn
    (drawing them takes the words out of the build for a moment, so the render waits for that), with the look still going on."""
    ready = threading.Event()
    def look():
        try:
            return R.eyes(batch, film, folder, way.script["frames"], film["beats"], passed=way.passed, drawn=ready.set)
        finally:
            ready.set()
    side = Beside(look); ready.wait(); return side


def cured(film, cut):
    """Something was cured before the writer looked. Returns how many of the watched versions count as dealt with.
    A line written anew is something nobody has heard yet: every remark still goes to the writer's look, with a note on what was said anew and for which
    of them (`said_anew`), and the film is drawn and watched after it in any case (`unheard`). A beat taken out moves every second and number: that film is watched again first, and the
    strangers of the stills look anew."""
    seen = len(film.get("seen") or [])
    if cut["what"] != "new line":
        film.pop("stills", None); film.pop("stills_drawn", None); return seen
    film["cured"] = [*(film.get("cured") or []), *M.texts(cut["rows"])]; film["unheard"] = True
    return seen - 1


def watched_now(film):
    """A version was just watched: nothing that was changed waits to be seen any more, and what the look had answered belongs to the version before."""
    for k in ("unheard", "unwatched", "cured", "rest"): film.pop(k, None)


def must_draw(batch, film, seen):
    """True when a line was said anew or the list was changed since the last viewing: that film is drawn and watched before it may go out, whatever else is decided."""
    if not (film.get("unheard") or film.get("unwatched")): return False
    film["acted"] = len(seen); batch.save(); return True


def left(film, rows, answer):
    """The writer looked at its film with these remarks and changed no beat. That is the reason they stayed, in its own words, for the report."""
    said = {}
    for a in answer if isinstance(answer, list) else []:
        n = re.search(r"\d+", str(a.get("n") or "")) if isinstance(a, dict) else None
        if n: said[int(n[0])] = " ".join(str(a.get("answer") or "").split())[:200]
    for i, x in enumerate(rows, 1):
        why = "its writer looked at the film with this remark beside it and changed no beat for it" + (f": {said[i]}" if said.get(i) else "")
        film.setdefault("why_left", {})[M.text(x)] = why; W.trail(film, x, "left. " + why)


def said_anew(film):
    """What the writer is told when a line was written anew before its look: the remarks it was written for stand in its list all the same, because their
    cause may sit in the picture too (26 Dec 2026: "the tea plants are smooth green balls", said by three viewers, was answered with a new line and came back twice)."""
    if not film.get("cured"): return ""
    how = "; ".join(x["how"] for x in film.get("tried") or [] if x.get("sits_in") == "staging" and "became" in str(x.get("how")))
    return ("\nSINCE THE VIEWERS WATCHED, one spoken line was written and said anew" + (f" ({how})" if how else "") + ", and nobody has seen the film with it yet. It was written because of these remarks (those among them that are a matter of the picture stand in the list above as well):\n"
            + "\n".join("- " + x[:300] for x in film["cured"]) + "\nMend what is still open of them in the PICTURE. The seconds in the remarks are those of the film they watched. Everything after that beat now comes at another second: go by the beats and by your own frames.\n")


def turn(batch, film, way, fix, recap, watched=True):
    """The writer's one look at its own film, together with the first mending. Returns (what it answered to each remark, whether it changed anything).
    watched: False when no viewer could watch the film, which is said and never told as "they had no remark"."""
    folder = way.built()
    if film.get("stills") is None:  # a stop cut the strangers of the still pictures off: they look now, that check is never left out
        film["stills"] = R.eyes(batch, film, folder, way.script["frames"], film["beats"], passed=way.passed); film["stills_drawn"] = list(getattr(way, "world", None) or [])
    names = F.draw(folder, way.key, way.got["look"], way.desk, way.card["platform"]); way.shelf(0, names, None)
    if not getattr(way, "world", None): way.world = list(film.get("stills_drawn") or [])  # what the strangers said of the drawn people, kept over a restart of the film's thread
    look = core.look_of(film) if (core.look_of(film) or {}).get("id") in core.OWN_FRAME else None  # as in the usual mending: the viewers saw the film in its look, these frames are drawn without it
    check, direct = paragraphs(); stood = R.stood_out(film.get("stills") or []) + way.told_too()
    who = f"{film.get('viewers') or R.FIRST} watched the finished film once, and two looked at still pictures of it without its words" if watched else "two looked at still pictures of it without its words. The viewers of the finished film could not be reached, so nobody has watched it yet"
    prompt = FIRST.format(who=who, untouched="" if film.get("cured") else "Nobody has corrected anything yet. ", anew=said_anew(film), names=", ".join(names), fix=(fix.strip() or "- (they had no remark to mend)") + J.unstyled(look), seen=recap[:R.LONG], stills=stood,
                          camera=("\nMEASURED: " + " ".join(way.camera) + "\n") if getattr(way, "camera", None) else "", check=check, direct=direct)
    data = way.ask("shots one look", prompt + (P.ELSEWHERE if batch.build["route"] else "") + batch_sight.reasons(batch, film, fix) + L.asks(way, True), tools="Read")
    film["redone"] = [b.get("n") for b in data.get("beats") or [] if isinstance(b, dict)]; film["redone_things"] = bool(data.get("things"))
    film["redone_for"] = (fix.strip() + "\n" if fix.strip() else "") + "- (your own look at the first drawing: the shots you made better as pictures are changes you wanted)"
    said = data.pop("answered", None); changed = bool({"beats", "things"} & set(data)) and not data.get("done")
    if L.on(batch): said, changed = L.laid(way, "shots one look", data if changed else {}, said, fix)  # "remark_ledger": laid in the same way, with its row in the ledger; a list that was put back is no change
    elif changed:
        way.take(data); film["looked"], film["unwatched"] = True, True; batch.save()  # the changed list lies on the desk: the record says so in the same breath, or a kill makes the writer look twice, at frames nobody watched (review 4)
    if not changed:
        film.pop("redone_for", None); film.pop("redone", None)
    film["looked"] = True
    return said, changed
