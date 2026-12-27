"""The strangers of a batch: those who get a script as pictures, those who see the finished film once. Several at the first look, one after a mending
(batch_round.py). Each stranger gets one story and nothing else, tells
it back and answers the questions of batch_clear.py. Somebody else marks the answers. After that the film's viewer looks again, slowly, for what is wrong
in the pictures and for what may never be shown."""
import re, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import core, batch_clear as C, batch_eyes, batch_fast, batch_lean, batch_world, batch_film as F, batch_jobs as J, batch_judge as V, batch_remarks as M, batch_round as R, batch_story as S, batch_upstream as U


def tongue(self):
    said = str(self.brief.get("language") or "")
    return f" People in it speak {said}, which you speak too." if said and not said.lower().startswith(("english", "no words")) else ""


PLAIN = ("eyes",)  # readers who are shown stills from before the film is rendered: those are drawn plain, without the look


def worn(film):
    """A film drawn in a look of the three.js sheet: whoever is shown it is told that it is meant so, and judges the film, not the look."""
    row = core.look_of(film)
    return f"The video is made on purpose to look like this: {row['seen']}. That is its style and no fault; judge everything else as you would." if row else ""


def told(self, role, key):
    """What a reader with a film before them reads first (Jobs.told): nothing for a film as its setting was made, and nothing for the stills from before the render."""
    said = "" if str(role).split()[0] in PLAIN else worn(((getattr(self, "s", None) or {}).get("films") or {}).get(key) or {})
    return said + "\n\n" if said else ""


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


def replies(self, role, film, over="", **how):
    """A stranger's answers to every question. What was left out is asked for once more. Whether it finished and whether they would send it then stay open; for a question about the story the marker has what they told."""
    said = self.jobs.ask(role, film["slot"], C.ask(film["key"], over), ["answers"], **how)["answers"]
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
    marks = self.jobs.every("marker", [dict(id=i, key=C.questions(f["key"]), told=told, answers=said, before=M.texts((f.get("past") or [])[-30:])) for f, i, told, said in rows], batch_lean.marker(self, C.mark), kind="reader", blind=True) if rows else {}
    return {i: marks[i] for f, i, *_ in rows if C.marked(f["key"], marks.get(i))}


def scripts(self, films, chunk=10):
    """Every script told back by strangers, who only get what an eye sees and an ear hears: several at its first reading, one after a mending. The truth is checked beside it."""
    out = {}
    def one(f, muted=False):
        """What one stranger said about this script. muted: nobody tells them what is spoken."""
        if not C.questions(f.get("key")) or not seeable(f):
            return None
        spoken, seen = [b["say"] for b in f["beats"]], f["key"]["camera"]
        lines = "\n".join(f"{i}. {x}" + ("" if b["say"] and muted else f' (a voice says: "{b["say"]}")' if b["say"] else f' (written over the picture: "{b["written"]}")' if b.get("written") else "") for i, (x, b) in enumerate(zip(seen, f["beats"]), 1))
        told, session = self.jobs.run("stranger", f["slot"], C.FIRST.format(speak=tongue(self), what=(U.MUTE if muted else "It is played to you here picture after picture, each for a second or two") + ("" if muted else "" if any(spoken) else "; nobody speaks in it") + ":\n" + lines), kind="reader", blind=True)
        return told, replies(self, "stranger answers", f, U.OVER if self.up and not muted else "", kind="reader", blind=True, resume=session)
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
        marks = marked(self, [(f, i, t, {k: v for k, v in s.items() if k not in ("over", "spare")} if isinstance(s, dict) else s) for f, i, t, s in rows])
        return {f["slot"]: [dict(told=t, marks=marks[i], stopped=stopped(s), sent=sends(s), **({"length": s} if self.up else {})) for g, i, t, s in rows if g is f and i in marks] for f, *_ in some}
    def mute(f):
        """One of the first strangers gets the pictures without the voice. What they tell shows what the pictures carry alone: a hint, no verdict."""
        f.pop("muted", None)
        try:
            told, said = one(f, True); mark = marked(self, [(f, "0", told, said)]).get("0")
            if mark: f["muted"] = dict(told=" ".join(told.split()), share=round(C.score(f["key"], mark["marks"])[0], 2))
        except (J.Limit, J.Stop):
            raise
        except (J.Fault, TypeError):
            pass  # a hint that did not come
    def part(some):
        facts = [dict(id=f["slot"], script=[dict(said=b["say"], shown=b["show"], **({"read_aloud_as": b["voice"]} if b.get("voice") else {}), **({"written": b["written"]} if b.get("written") else {})) for b in f["beats"]], true_things=J.facts_of(self.brief)) for f in some]  # every true thing of the brand: a script may show one it did not list
        bar = lambda f: C.BAR if f["fixes"] else C.SCRIPT_BAR
        quiet = [f for f in some if "mute_retell" in self.build["readers"] and not f["fixes"] and any(b["say"] for b in f["beats"])]
        with ThreadPoolExecutor(3 + len(quiet)) as two:
            cast = two.submit(batch_world.asked, self, some)  # beside the other readers, so it costs no minute
            truth = two.submit(self.jobs.every, "truth", facts, lambda x: J.truth(x, V.careful(self.brief), self.up), kind="reader", blind=True)
            two.submit(keys, self, some, True).result()
            silently = [two.submit(mute, f) for f in quiet if seeable(f) and C.questions(f.get("key"))]
            bare = batch_lean.unread(self, some)  # "lean_checks": a script mended twice is not told back a third time. Its truth, its cast and its heart are checked as ever
            given = hear([(f, R.CHECK if f["fixes"] else R.FIRST - (f in quiet), 1) for f in some if f["slot"] not in bare]); given.update({slot: [] for slot in bare}); [x.result() for x in silently]
            doubt = [f for f in some if len(given[f["slot"]]) == 1 and (given[f["slot"]][0]["stopped"] or C.score(f["key"], given[f["slot"]][0]["marks"]["marks"])[0] < bar(f))]
            silent = [f for f in some if not given[f["slot"]] and f.get("broken") and seeable(f)]  # it was written again because nobody could follow it: another reader is asked
            given.update(hear([(f, 1, 7) for f in silent]) if silent else {})
            for slot, more in (hear([(f, 1, 9) for f in doubt]) if doubt else {}).items(): given[slot] += more  # one alone who finds the story broken is not believed before a second was asked
            truth = truth.result(); cast = cast.result()
        def judged(f):
            key, t = f["slot"], truth.get(f["slot"])
            if not t: raise J.Limit(f"The truth checker gave no answer for {key}, asked three times. No film is made from an unchecked script", "unread")
            share, found, sent = R.verdict(self, f, given[key], bar(f), "script") if given[key] else (None, list(f["broken"]) if isinstance(f.get("broken"), list) and f["broken"] else [] if key in bare else [V.UNREAD], True)  # nobody read the mended one: what was broken is not taken as gone, and only this film pays for it
            if self.up and key not in bare:
                said = [g.get("length") for g in given[key]]; pace = bool(self.build.get("pace")); shared, f["alone"] = U.length(f["beats"], said, pace)
                f["spared"] = [dict(n=i, say=f["beats"][i - 1].get("say") or "", show=f["beats"][i - 1]["show"]) for i in U.spared(f["beats"], said)] if pace else []
                found += [M.record(x, f["beats"], said_by=many) for many, x in shared]
            wrong = [J.seen(t[k]) for k in ("unsupported", "banned") if J.seen(t.get(k))] if all(t.get(k) is not None and str(t[k]).strip() for k in ("unsupported", "banned")) else ["the checker gave no answer for this script"]  # no answer, or "no, but", is not a pass
            if wrong: found.append(f"Truth or a banned thing: {t.get('problem') or ''} {'; '.join(wrong)}".replace(":  ", ": "))
            if self.lang == "hi" and str(t.get("same") if t.get("same") is not None else "").strip() and J.no(t["same"]): found.append(f"The caption and the spoken line do not say the same: {t.get('problem') or t.get('same')}")
            found += batch_world.found(f, cast.get(key))
            f["understood"] = f.get("understood") if key in bare else share; f["reads"] = f.get("reads", 0) + 1  # a reading without a stranger: `understood` stays what the stranger of the reading before understood, of the script before its last rewrite
            f["broken"] = [x for x in found if M.starts(x, C.LOST)]
            out[key] = dict(found=found, sent=sent, retell=C.really(f["key"]) or f["idea"]["ending"], told=given[key][0]["told"] if given[key] else "", bare=key in bare)
        with ThreadPoolExecutor(self.lanes) as pool:
            list(pool.map(judged, some))
    with ThreadPoolExecutor(self.lanes) as pool:
        list(pool.map(part, [films[i:i + chunk] for i in range(0, len(films), chunk)]))
    return out


ASKED = ("watched", "remembered", "only_words", "too_fast", "knows_kind", "child", "robot", "other_brand", "money_or_link", "name_lost")


def answered(row, real=""):
    """Every question has an answer. An empty one is no answer: it can never count as "no child was seen"."""
    return isinstance(row, dict) and isinstance(row.get("faults"), list) and all(row.get(k) is not None and str(row[k]).strip() for k in (*ASKED, *(["place"] if real else [])))


def stranger(self, film, video, sheets, files, real, end=None, early=None):
    """One viewer, one film, seen once. Returns what they told, their answers, and what they found when they looked again."""
    name = film["slot"]
    for _ in range(2):  # a viewer who never saw the frames has no verdict to give, good or bad: another one watches the film
        room = Path(tempfile.mkdtemp(prefix="clip-")); side = None  # a folder whose name says nothing
        try:
            once = C.glimpses(video, room, film["beats"], **({} if end is None else dict(end=end)))
            told, session = self.jobs.run("viewer", name, C.FIRST.format(speak=tongue(self), what=(C.PLAY if end is None else C.PLAY_TRUE).format(files=", ".join(once))), kind="reader", folder=room, tools="Read", blind=True)
            how = dict(kind="reader", folder=room, tools="Read", blind=True, resume=session)
            said = replies(self, "viewer answers", film, **how); side = batch_lean.early(self, film, told, said, marked, early)  # "lean_checks": the marker needs only what was told and answered, so it works while the viewer looks again
            for one in Path(sheets).glob("*"):  # the slow pictures come into the room only now: while they told and answered there was nothing to look up
                (room / one.name).write_bytes(one.read_bytes())
            again = J.look_again(files["clip"], files["buttons"], real, styled=(core.look_of(film) or {}).get("id") in core.OWN_FRAME)
            if end is not None: again = again.replace("with two frames a second.", "with two frames a second, closer together at its start and near its end, the true second on each.")
            for _ in range(2):
                got = self.jobs.ask("viewer looks again", name, again, ["watched"], **how)
                if answered(got, real):
                    break
            else:
                raise J.Fault(f"The viewer gave no full answer for {name}, asked twice")
        finally:
            shutil.rmtree(room, ignore_errors=True); side and side.thread.join()
        if side: side.result()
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
    if real and J.seen(got.get("place")): found.append("The drawn place or thing is not the real one: " + J.seen(got["place"])[:300])
    if J.seen(got.get("only_words")): found.append("Picture fault, only the words told the viewer what it is: " + J.seen(got["only_words"])[:240])
    if J.seen(got.get("too_fast")): found.append("Picture fault, over before the viewer understood it, give it more time: " + J.seen(got["too_fast"])[:240])
    return found


def untrue(self, film, video):
    """A picture can promise what no word says (reader "promise"): what a stranger takes as promised is held against the true facts, like a spoken line."""
    import batch_ask as A
    if not A.on(self, "promise"): return []
    if A.UNCHECKED in (film.get("doubts") or []): film["doubts"].remove(A.UNCHECKED)
    try:
        rows, wrong = A.promise(self.jobs, film, video, self.brief, V.careful(self.brief) or "", batch_eyes.drawn(self, film, video) if film.get("landed") else None)
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        self.note("faults.jsonl", film=film["slot"], fault="Nobody could say what the film promises: " + str(error)[-300:]); film["doubts"] = [*(film.get("doubts") or []), A.UNCHECKED]; film.pop("harm_seen", None); return []  # said in the report, no reason to redraw
    film["promises"] = rows
    harm = [f"Picture fault at {h['second'] or '?'} s: for a moment this can be taken as somebody hurt, drowning or dead at the brand's own place or through its own thing ({h['looks_like']}). Show before that moment, or in it, that they are well: a film of {self.brief['brand']} never plays with that picture"
            for h in film.pop("harm_seen", None) or []]  # 26 Dec 2026: two films of a resort let its guests vanish in its pool for a joke
    return ([f"{A.UNTRUE}: {wrong[:400]}"] if wrong else []) + harm


def film(self, film, video, cues, folder, first=False):
    """What strangers find: whether they understood it, things to mend, things that may never be shown, and whether anybody would send it. Several watch the first version,
    one watches a mended one. The first film of a format, the one that draws the place, is also held against a real picture of it when the brief has one."""
    card, slot = self.cards[film["slot"]], film["slot"]
    end = batch_eyes.drawn(self, film, video) if self.build["eyes"] else None  # the true pictures of the film, dense at its start and at the join
    files = F.sheets(video, folder, film["beats"], cues, card["platform"], **({} if end is None else dict(end=end)))
    real = F.real_beside(next(iter(self.photos[card["platform"]].values()), None) if first else None, folder)
    keys(self, [film])
    if not C.questions(film["key"]):
        raise J.Fault(f"Nobody could write the questions for {slot}")
    given = []
    def watch(n):
        early = {}; them = R.many(lambda: stranger(self, film, video, folder, files, real, end, early), n)
        rows = [(film, f"{slot}#{len(given) + i}", told, said) for i, (told, said, _) in enumerate(them, 1)]; marks = batch_lean.marks(self, rows, early, marked)
        for (_, i, told, said), (*_, got) in zip(rows, them):
            if i not in marks: continue
            if film.get("landed") and not self.build["route"]:  # with it the wish to swipe at the real clip is a remark on the join
                marks[i]["remarks"] = [r for r in marks[i].get("remarks") or [] if not (isinstance(r, dict) and str(r.get("kind")).startswith("leaves") and after_the_story(r.get("second"), video))]
            nothing = S.untold(got["remembered"]) or str(got["remembered"]).strip().lower().startswith("nothing")
            given.append(dict(told=told, answers=said, marks=marks[i], stopped=stopped(said), sent=sends(said), got=got, saw=saw(got, real), whole=[x for x, on in ((KIND, not same_kind(self, got["knows_kind"])), (V.MISSED, nothing)) if on]))
    before = film.get("seen") or []
    if self.build["one_look"]: before = [v for v in before if not M.has(v["found"], V.UNSEEN)]  # a drawing nobody could watch was not seen by its three strangers yet
    promised = batch_fast.Beside(lambda: untrue(self, film, video)) if self.build["own_pace"] else None  # what the pictures promise is read while the viewers watch
    batch_fast.guarded(promised, watch, (2 if any(M.starts(x, "Never allowed") for x in before[-1]["found"]) else R.CHECK) if before else R.FIRST)  # a thing that may never be shown is not taken as gone on one word
    if not given:
        if promised: promised.thread.join()  # the next try reads the promise anew: this one is over first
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
    share, found, sent = R.verdict(self, film, given, C.BAR, "film", [f"Never allowed, {NEVER[k]}: {x}" for k, x in never.items()] + (promised.result() if promised else untrue(self, film, video)))
    film["understood"], film["viewers"] = share, len(given)
    film["dirty"] = R.most([bool(g["saw"]) for g in given]) or any(x.startswith("The drawn place") for g in given for x in g["saw"])  # whether the pictures themselves were at fault, not only the story
    recap = given[0]["told"] if len(given) == 1 else "\n".join(f"Viewer {i}: {g['told'][:R.LONG // len(given)]}" for i, g in enumerate(given, 1))
    core.write_json(folder.parent / "viewer.json", dict(understood=share, found=M.texts(found), sent=sent, viewers=[{k: g[k] for k in ("told", "answers", "marks", "got", "stopped", "sent")} for g in given], sound=dict(effects=files["effects"], loudness=files["loudness"])), replace=True)
    return found, recap, sent
