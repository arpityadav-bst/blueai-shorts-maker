"""The strangers of a batch: those who get a script as pictures, those who see the finished film once. Several at the first look, one after a mending
(batch_round.py). Each stranger gets one story and nothing else, tells
it back and answers the questions of batch_clear.py. Somebody else marks the answers. After that the film's viewer looks again, slowly, for what is wrong
in the pictures and for what may never be shown."""
import re, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import core, batch_clear as C, batch_film as F, batch_jobs as J, batch_judge as V, batch_round as R, batch_story as S


def tongue(self):
    said = str(self.brief.get("language") or "")
    return f" People in it speak {said}, which you speak too." if said and not said.lower().startswith(("english", "no words")) else ""


def rows_for(films):
    keep = ("subject", "want", "danger", "worse", "loses", "strength", "sides", "turn", "ending", "brand_job", "known")
    return [dict(id=f["slot"], story={k: f["idea"][k] for k in keep if f["idea"].get(k)}, script=[dict(said=b["say"], shown=b["show"], **({"written_on_the_picture": b["written"]} if b.get("written") else {})) for b in f["beats"]]) for f in films]


def keys(self, films, pictures=False):
    """The questions a stranger must be able to answer about each story, written once for each script. With `pictures` it must also say what an eye sees of every beat, or it is asked for once more."""
    for _ in range(2):
        need = [f for f in films if not C.questions(f.get("key")) or pictures and not seeable(f)]
        if not need:
            break
        got = self.jobs.every("key", rows_for(need), C.key, kind="reader")
        for f in need:
            had, new = f.get("key") or {}, got.get(f["slot"]) or {}
            f["key"] = dict(new if C.questions(new) or not C.questions(had) else had)
            for k in (new, had):  # a second answer never costs what was good in the first
                if not seeable(f) and seeable(dict(f, key=k)): f["key"]["camera"] = k["camera"]


def seeable(f):
    """One text for each picture. Anything else (an object, too few) and a stranger would be read numbers, or a story with holes."""
    rows = (f.get("key") or {}).get("camera")
    return isinstance(rows, list) and len(rows) >= len(f["beats"]) and all(isinstance(x, str) and x.strip() for x in rows[:len(f["beats"])])


def replies(self, role, film, **how):
    """A stranger's answers to every question. What was left out is asked for once more. Whether it finished and whether they would send it then stay open; for a question about the story the marker has what they told."""
    said = self.jobs.ask(role, film["slot"], C.ask(film["key"]), ["answers"], **how)["answers"]
    left = C.silent(film["key"], said)
    if left:
        more = self.jobs.ask(role, film["slot"], C.ask(film["key"]) + "\n\nYou left these out, answer them too: " + ", ".join(left), ["answers"], **how)["answers"]
        said = {**(said if isinstance(said, dict) else {}), **{k: more[k] for k in left if isinstance(more, dict) and more.get(k) is not None}}
    return said


def stopped(said):
    """The stranger really said that it does not finish."""
    return bool(re.match(r"\W*(no|nope|false)\b(?!\s*(idea|clue|opinion))", str(said.get("finished") if said.get("finished") is not None else "").strip().lower()))


def sends(said):
    """Whether they would send it or write under it. Nothing when they were asked and did not say."""
    return S.acts(said) if any(str(said.get(k) or "").strip() for k in ("send", "comment")) else None


def marked(self, rows):
    """The marker's word on each stranger, by the row's id. rows: (film, id, told, answers)."""
    marks = self.jobs.every("marker", [dict(id=i, key=C.questions(f["key"]), told=told, answers=said, before=(f.get("past") or [])[-30:]) for f, i, told, said in rows], C.mark, kind="reader", blind=True) if rows else {}
    return {i: marks[i] for f, i, *_ in rows if C.marked(f["key"], marks.get(i))}


def scripts(self, films, chunk=10):
    """Every script told back by strangers, who only get what an eye sees and an ear hears: several at its first reading, one after a mending. The truth is checked beside it."""
    out = {}
    def one(f):
        """What one stranger said about this script."""
        if not C.questions(f.get("key")) or not seeable(f):
            return None
        spoken, seen = [b["say"] for b in f["beats"]], f["key"]["camera"]
        lines = "\n".join(f"{i}. {x}" + (f' (a voice says: "{b["say"]}")' if b["say"] else f' (written over the picture: "{b["written"]}")' if b.get("written") else "") for i, (x, b) in enumerate(zip(seen, f["beats"]), 1))
        told, session = self.jobs.run("stranger", f["slot"], C.FIRST.format(speak=tongue(self), what="It is played to you here picture after picture, each for a second or two" + ("" if any(spoken) else "; nobody speaks in it") + ":\n" + lines), kind="reader", blind=True)
        return told, replies(self, "stranger answers", f, kind="reader", blind=True, resume=session)
    def ask(f, n):
        try:
            return R.many(lambda: one(f), n)
        except (J.Limit, J.Stop):
            raise
        except J.Fault:
            return []  # nobody answered: that is no verdict on the story
    def hear(some):
        """some: (film, how many strangers, the number of the first one). What each of them said, marked, for each film."""
        with ThreadPoolExecutor(self.lanes) as pool:
            told = list(pool.map(lambda x: ask(x[0], x[1]), some))
        rows = [(f, f"{f['slot']}#{first + i}", *t) for (f, _, first), them in zip(some, told) for i, t in enumerate(them)]
        marks = marked(self, rows)
        return {f["slot"]: [dict(told=t, marks=marks[i], stopped=stopped(s), sent=sends(s)) for g, i, t, s in rows if g is f and i in marks] for f, *_ in some}
    def part(some):
        facts = [dict(id=f["slot"], script=[dict(said=b["say"], shown=b["show"], **({"read_aloud_as": b["voice"]} if b.get("voice") else {}), **({"written": b["written"]} if b.get("written") else {})) for b in f["beats"]], true_things=J.facts_of(self.brief)) for f in some]  # every true thing of the brand: a script may show one it did not list
        bar = lambda f: C.BAR if f["fixes"] else C.SCRIPT_BAR
        with ThreadPoolExecutor(2) as two:
            truth = two.submit(self.jobs.every, "truth", facts, lambda x: J.truth(x, V.careful(self.brief)), kind="reader", blind=True)
            two.submit(keys, self, some, True).result()
            given = hear([(f, R.CHECK if f["fixes"] else R.FIRST, 1) for f in some])
            doubt = [f for f in some if len(given[f["slot"]]) == 1 and (given[f["slot"]][0]["stopped"] or C.score(f["key"], given[f["slot"]][0]["marks"]["marks"])[0] < bar(f))]
            silent = [f for f in some if not given[f["slot"]] and f.get("broken") and seeable(f)]  # it was written again because nobody could follow it: another reader is asked
            given.update(hear([(f, 1, 7) for f in silent]) if silent else {})
            for slot, more in (hear([(f, 1, 9) for f in doubt]) if doubt else {}).items(): given[slot] += more  # one alone who finds the story broken is not believed before a second was asked
            truth = truth.result()
        def judged(f):
            key, t = f["slot"], truth.get(f["slot"])
            if not t: raise J.Limit(f"The truth checker gave no answer for {key}, asked three times. No film is made from an unchecked script")
            share, found, sent = R.verdict(self, f, given[key], bar(f), "script") if given[key] else (None, list(f["broken"]) if isinstance(f.get("broken"), list) and f["broken"] else [V.UNREAD], True)  # nobody read the mended one: what was broken is not taken as gone, and only this film pays for it
            wrong = [J.seen(t[k]) for k in ("unsupported", "banned") if J.seen(t.get(k))] if all(t.get(k) is not None and str(t[k]).strip() for k in ("unsupported", "banned")) else ["the checker gave no answer for this script"]  # no answer, or "no, but", is not a pass
            if wrong: found.append(f"Truth or a banned thing: {t.get('problem') or ''} {'; '.join(wrong)}".replace(":  ", ": "))
            if self.lang == "hi" and str(t.get("same") if t.get("same") is not None else "").strip() and J.no(t["same"]): found.append(f"The caption and the spoken line do not say the same: {t.get('problem') or t.get('same')}")
            f["understood"] = share; f["reads"] = f.get("reads", 0) + 1
            f["broken"] = [x for x in found if x.startswith(C.LOST)]
            out[key] = dict(found=found, sent=sent, retell=C.really(f["key"]) or f["idea"]["ending"], told=given[key][0]["told"] if given[key] else "")
        with ThreadPoolExecutor(self.lanes) as pool:
            list(pool.map(judged, some))
    with ThreadPoolExecutor(self.lanes) as pool:
        list(pool.map(part, [films[i:i + chunk] for i in range(0, len(films), chunk)]))
    return out


ASKED = ("watched", "remembered", "only_words", "too_fast", "knows_kind", "child", "robot", "other_brand", "money_or_link", "name_lost")


def answered(row, real=""):
    """Every question has an answer. An empty one is no answer: it can never count as "no child was seen"."""
    return isinstance(row, dict) and isinstance(row.get("faults"), list) and all(row.get(k) is not None and str(row[k]).strip() for k in (*ASKED, *(["place"] if real else [])))


def stranger(self, film, video, sheets, files, real):
    """One viewer, one film, seen once. Returns what they told, their answers, and what they found when they looked again."""
    name = film["slot"]
    for _ in range(2):  # a viewer who never saw the frames has no verdict to give, good or bad: another one watches the film
        room = Path(tempfile.mkdtemp(prefix="clip-"))  # a folder whose name says nothing
        try:
            once = C.glimpses(video, room, film["beats"])
            told, session = self.jobs.run("viewer", name, C.FIRST.format(speak=tongue(self), what=C.PLAY.format(files=", ".join(once))), kind="reader", folder=room, tools="Read", blind=True)
            how = dict(kind="reader", folder=room, tools="Read", blind=True, resume=session)
            said = replies(self, "viewer answers", film, **how)
            for one in Path(sheets).glob("*"):  # the slow pictures come into the room only now: while they told and answered there was nothing to look up
                (room / one.name).write_bytes(one.read_bytes())
            for _ in range(2):
                got = self.jobs.ask("viewer looks again", name, J.look_again(files["clip"], files["buttons"], real), ["watched"], **how)
                if answered(got, real):
                    break
            else:
                raise J.Fault(f"The viewer gave no full answer for {name}, asked twice")
        finally:
            shutil.rmtree(room, ignore_errors=True)
        if J.yes(got["watched"]):
            return told, said, got
    raise J.Fault(f"Two viewers could not open the frames of {name}: this says nothing about the film")


def after_the_story(second, video):
    """Somebody who swipes in the last seconds, when the story is over and the real place appears, has watched the film."""
    import endcard
    try:
        return float(re.search(r"\d+(\.\d+)?", str(second))[0]) >= endcard.facts(video)[3] - 4.5
    except Exception:
        return False


NEVER = dict(child="a character who looks under 18", robot="a robot or mascot standing for an AI", other_brand="another brand or a famous character",
             money_or_link="money, a web address or a sales line", name_lost="the brand name can never be read whole")
KIND = "The viewer could not tell what kind of thing it is about"


def same_kind(self, said):
    """Whether the viewer, who was not told, named the kind of thing it is about. Another word for the same thing (a lodge for a resort) is as good."""
    said = str(said).strip().lower(); kinds = [str(x).strip().lower() for x in [*(self.brief.get("kind_words") or []), self.brief.get("product_kind") or ""] if str(x).strip()]
    if not kinds or J.yes(said) or any(re.search(rf"(?<!\w){re.escape(k)}(?!\w)", said) for k in kinds) and not re.search(r"\b(not|no|never)\b|n['\u2019]t\b", said):
        return True
    if re.fullmatch(r"\W*(no|nothing|none|unknown|unclear|not sure|no idea|false|(i )?(could not|couldn.t|cannot|can.t) tell)\W*", said):
        return False
    try:
        return not J.no(self.jobs.ask("same kind", "one word", f'Somebody was asked what kind of thing a video is about and said: "{said[:200]}". It is about: {" / ".join(kinds)}. Would most people say that is about the same kind of thing, or near enough? Shape: {{"same":"yes or no"}}', ["same"], kind="reader", blind=True)["same"])
    except (J.Limit, J.Stop):
        raise
    except J.Fault:
        return True


def saw(got, real):
    """What one viewer found wrong when they looked again, as lines for the maker."""
    found = [f"Picture fault at {x.get('second')} s: {x.get('what')}" for x in got.get("faults") or [] if isinstance(x, dict) and str(x.get("how_bad", "")).lower().startswith("must")]
    if J.seen(got.get("words_cut")): found.append("Picture fault, words cut off or covered: " + J.seen(got["words_cut"])[:240])
    if real and J.seen(got.get("place")): found.append("The drawn place is not the real one: " + J.seen(got["place"])[:300])
    if J.seen(got.get("only_words")): found.append("Picture fault, only the words told the viewer what it is: " + J.seen(got["only_words"])[:240])
    if J.seen(got.get("too_fast")): found.append("Picture fault, over before the viewer understood it, give it more time: " + J.seen(got["too_fast"])[:240])
    return found


def film(self, film, video, cues, folder, first=False):
    """What strangers find: whether they understood it, things to mend, things that may never be shown, and whether anybody would send it. Several watch the first version,
    one watches a mended one. The first film of a format, the one that draws the place, is also held against a real picture of it when the brief has one."""
    card, slot = self.cards[film["slot"]], film["slot"]
    files = F.sheets(video, folder, film["beats"], cues, card["platform"])
    real = F.real_beside(next(iter(self.photos[card["platform"]].values()), None) if first else None, folder)
    keys(self, [film])
    if not C.questions(film["key"]):
        raise J.Fault(f"Nobody could write the questions for {slot}")
    given = []
    def watch(n):
        them = R.many(lambda: stranger(self, film, video, folder, files, real), n)
        rows = [(film, f"{slot}#{len(given) + i}", told, said) for i, (told, said, _) in enumerate(them, 1)]; marks = marked(self, rows)
        for (_, i, told, said), (*_, got) in zip(rows, them):
            if i not in marks: continue
            if film.get("landed"):
                marks[i]["remarks"] = [r for r in marks[i].get("remarks") or [] if not (isinstance(r, dict) and str(r.get("kind")).startswith("leaves") and after_the_story(r.get("second"), video))]
            nothing = S.untold(got["remembered"]) or str(got["remembered"]).strip().lower().startswith("nothing")
            given.append(dict(told=told, answers=said, marks=marks[i], stopped=stopped(said), sent=sends(said), got=got, saw=saw(got, real), whole=[x for x, on in ((KIND, not same_kind(self, got["knows_kind"])), (V.MISSED, nothing)) if on]))
    before = film.get("seen") or []
    watch((2 if any(x.startswith("Never allowed") for x in before[-1]["found"]) else R.CHECK) if before else R.FIRST)  # a thing that may never be shown is not taken as gone on one word
    if not given:
        raise J.Fault(f"The marker gave no marks for {slot}")
    if len(given) == 1 and (given[0]["stopped"] or C.score(film["key"], given[0]["marks"]["marks"])[0] < C.BAR):
        try:
            watch(1)  # one alone who finds the story broken is not believed before a second was asked
        except (J.Limit, J.Stop):
            raise
        except J.Fault:
            pass  # nobody else could look: what the first one said stands
    never = {k: J.seen(g["got"][k]) for g in reversed(given) for k in NEVER if k != "name_lost" and J.seen(g["got"][k])}
    if R.most([bool(J.seen(g["got"]["name_lost"])) for g in given]): never["name_lost"] = next(J.seen(g["got"]["name_lost"]) for g in given if J.seen(g["got"]["name_lost"]))  # one who could read it proves that it can be read
    share, found, sent = R.verdict(self, film, given, C.BAR, "film", [f"Never allowed, {NEVER[k]}: {x}" for k, x in never.items()])
    film["understood"], film["viewers"] = share, len(given)
    film["dirty"] = R.most([bool(g["saw"]) for g in given]) or any(x.startswith("The drawn place") for g in given for x in g["saw"])  # whether the pictures themselves were at fault, not only the story
    recap = given[0]["told"] if len(given) == 1 else "\n".join(f"Viewer {i}: {g['told'][:R.LONG // len(given)]}" for i, g in enumerate(given, 1))
    core.write_json(folder.parent / "viewer.json", dict(understood=share, found=found, sent=sent, viewers=[{k: g[k] for k in ("told", "answers", "marks", "got", "stopped", "sent")} for g in given], sound=dict(effects=files["effects"], loudness=files["loudness"])), replace=True)
    return found, recap, sent
