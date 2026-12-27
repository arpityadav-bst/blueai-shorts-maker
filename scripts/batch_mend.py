"""One film from its script to the finished file: drawn, looked at, rendered, watched by strangers, mended by one list, delivered.
`self` is the batch (scripts/batch.py). The counts of the whole batch stand here, so that the batch and the mending read the same ones."""
import shutil
import core, face, batch_after as A, batch_cast, batch_cause as W, batch_draw, batch_fast, batch_film as F, batch_guard, batch_jobs as J, batch_judge as V, batch_lean, batch_ledger as L, batch_library, batch_paint, batch_play as P, batch_remarks as M, batch_round, batch_setting, batch_sight, batch_upstream, batch_versions as VS
from batch_landing import join, landing, lead_in, said_until, way as how  # how a film arrives at the real thing
from batch_jobs import Fault

TRIES, FIXES, MENDS, LOOKS, CHUNK = 4, 2, 1, 3, 10   # ideas a film may use up, fixes per script and per film, picture rounds, scripts per reader
TOOLS = "Read,Write,Edit,Glob,Grep"


class Replaced(Fault):
    """This idea did not make a film that may ship. The next idea takes its place. Not a fault of the skill."""


HANDED = """The film in this folder was drawn by somebody else and is finished. From here on it is yours. Before you change anything read, in this order: RULES.md, script.json (the timed beats, what is said and what must be SEEN), PARTS.md (every ready-made part you may import), then the film itself: scene.tsx, cues.json, frames.json{stage}. Change only what the remarks below are about.

"""


def handed(film, first):
    """What a writer who never saw this film is told before its first note. Nothing for the one who drew it."""
    return "" if film.get("session") else HANDED.format(stage=" and stage.tsx, which this film brought with it" if first else ". stage.tsx is the ready stage and may not be changed")


def script_of(self, film):
    """All that whoever draws this film is given, with every time in frames."""
    card, beats, key = self.cards[film["slot"]], film["beats"], film["slot"]; frames, photos = round(beats[-1]["end_s"] * F.FPS), self.photos[card["platform"]]
    return dict(**V.ending(self, film, card), **batch_upstream.handed(film), **({"strangers_stumbled_here": M.texts(film["stumbled"])} if film.get("stumbled") else {}), **({"strangers_often_stumble_over": batch_round.habits(self, "film")} if batch_round.habits(self, "film") else {}), photos=[dict(id=k, file=p["file"], path=p["path"], shows=p["shows"], ratio=p["ratio"]) for k, p in photos.items()], platform=card["platform"], frames=frames, seconds=beats[-1]["end_s"], title=film["title"], brand=self.brief["brand"], brand_name_on=film.get("name_on", ""),
                look=self.brief.get("recognition_asset", ""), **face.handed(self.brief), beats=[dict(b, first_frame=round(b["start_s"] * F.FPS), last_frame=round(b["end_s"] * F.FPS) - 1,
                **({"voice_starts_frame": round(b["say_at"] * F.FPS)} if "say_at" in b else {})) for b in beats])


def shoot(self, film, home, first):
    """Voice, scene, frames looked at, render, a blind viewer. Mended by one list, then the best version goes out. Only a broken one makes way for the next idea."""
    card, att, key = self.cards[film["slot"]], self.folder(film), film["slot"]
    self.shots[key] = (home, first)
    self.voiced(film)  # a script that reached the drawing another way than past its readers: the chosen voice speaks it now
    beats = film["beats"]; frames = round(beats[-1]["end_s"] * F.FPS)
    if self.paint:
        batch_paint.sheets(self, home, card)
    takes = F.speak(beats, self.cfg.get("voice"), self.speed(film), self.dir / "voice-cache", self.lang)
    speak = lambda: F.voice(att, beats, takes, self.cfg["voice"] if str(self.cfg.get("voice", "")).startswith("fal:") else "kokoro " + (self.cfg.get("voice") or F.TONGUES[self.lang]["voice"]), self.lang, **({"sense": True} if self.up or film.get("held") else {}), **({"once": True} if self.build["heard_once"] else {}))
    photos = self.photos[card["platform"]]
    desk, drawn = att / "desk", film.get("change") or film.get("changed") or film.get("seen") or film.get("review")  # a person watched this film and asked for something: it stays the film it is
    script = script_of(self, film)
    V.rework(film, desk, script); drawn = drawn or film.get("change")
    way = batch_paint.Painter(self, film, home, desk, script) if self.paint else P.Player(self, film, home, desk, script) if P.ready(home) and not first and not (drawn and film.get("way") == "code") else None  # pictures, a shot list on a stage with a board, or code
    heard = batch_fast.spoken(self, film, way, speak)  # the voice track and its speech check: now, or beside the shot list of a film that goes its own way
    if way:
        batch_fast.guarded(heard, way.start)
        if heard: heard.result()  # before anything is built
        if self.cfg.get("until") == "drawn": return batch_draw.first_drawing(self, film, way)
        if film.get("change"):
            longer = way.change(film["change"]) if isinstance(way, P.Player) else way.redo("The person this film was made for watched it and wants: " + film["change"], ""); film["changed"] = film.pop("change")
            if longer: V.retime(film, takes, longer); self.save(); return self.shoot(film, home, first)  # silent beats got a new length: the same shot list on the new times
            self.save()
    elif film.get("change"):  # a person watched the finished film and asked for something: the scene that exists is changed
        V.change(self, film, desk, first, TOOLS); self.save()
    elif not ((film.get("session") or film.get("way") == "code") and film.get("first") == first and film.get("way") != "player" and (desk / "scene.tsx").is_file()):  # started again after a stop: the scene that exists is kept, if its stage is still the same one
        core.clear(desk)  # nothing of an older story may be left in this folder
        example = F.desk(desk, self.brief["brand"], script, None if first else home, self.fine)
        _, film["session"] = self.jobs.run("scene" if first else "scene on stage", key, J.SCENE.format(frames=frames, platform=card["platform"], example=example, stage=(J.FIRST.replace("{brand}", batch_library.short(self.brief["brand"])) if first else J.NEXT) + (J.FINE if self.fine else "") + (batch_cast.brief(self, film) if first else "")),
                                           folder=desk, tools=TOOLS)
        film["first"] = first; film["way"] = "code"; self.save()
    fast = batch_fast.one_look(self, film, way)  # its first drawing goes to its viewers as it is, and its writer looks once afterwards, with everything they said
    rounds = 0 if film.get("review") or fast else self.cfg.get("looks", 1) if way else LOOKS  # a finished film that is looked at anew goes to its viewers first. a played film is framed by the player and measured: one look is enough
    if film.get("unwatched") and not film.get("redone_for"): rounds = 0  # started again: its changed beats were checked already, so it is only drawn and watched, not looked at whole once more
    once = None
    while True:
        last, once = once or (None if film.get("unwatched") else V.owed(film, att, not first or (home / "stage.tsx").is_file())), None; beside = None  # a list the look changed and nobody watched yet is drawn and watched first, also after a stop
        if last:
            found, recap, sent = M.records(last["found"], beats, last.get("long")), last.get("recap") or "", last["sent"]; found = batch_sight.gone(self, film, way, found, beats, att)
        else:
            folder = way.look(rounds) if way else self.look(film, desk, key, frames, rounds)
            if first and not way and not (home / "stage.tsx").is_file() and not self.stop: batch_cast.missing(self, film, desk)
            if fast and not film.get("seen") and not self.stop: beside = batch_fast.stills(self, film, way, folder)  # two strangers see its still pictures while it is rendered and watched
            frames = frames if way else V.length(desk, frames, beats, F.FPS)
            ends = frames / F.FPS
            real = landing(self, film); lead = bool(real) and how(self, film) == "lead"
            if lead: lead_in(folder)
            n = VS.following(att, film); video = batch_fast.guarded(beside, batch_lean.keyed, self, film, lambda: F.film(folder, key, frames, att / f"video-{n}.mp4"))  # one file for each version that was seen: nothing is drawn over
            try:
                if real:  # the film lands on a real clip of the brand: joined before the viewer sees it, so the viewer judges the whole film. What it was without the clip is kept
                    shutil.copyfile(video, att / f"plain-{n}.mp4"); ends = join(self, video, real, key, lead, said_until(att))
            except Exception as error:  # a clip that cannot be joined never costs the film
                real = None; self.note("faults.jsonl", film=key, fault="The real clip could not be joined, the film is delivered without it: " + str(error)[-300:])
            film["landed"] = "lead" if real and lead else bool(real)
        seen = film.setdefault("seen", [])
        if not last:
            found, recap, sent = batch_fast.guarded(beside, V.watched, self, film, video, F.cues_of(desk, frames / F.FPS), att / "view", first)
            found = M.records(found, beats, ends)
            seen.append(dict(video=video.name, of="" if M.has(found, V.UNSEEN) else core.file_id(video) if video.is_file() else None, found=[*found, *M.records(batch_sight.unasked(film, found), beats)], **({"open": o} if (o := batch_sight.unasked(film, found)) else {}), sent=sent, long=ends, frames=frames, recap=recap[:batch_round.LONG], understood=film.get("understood"), viewers=film.get("viewers", 1), tried=len(film.get("tried") or []), looks=film.get("looks", 0)))
            VS.keep(att, film, n, frames=frames, long=ends); film.pop("review", None); film["past"] = [*(film.get("past") or []), *(x for x in found if M.text(x) != V.UNSEEN)]; batch_fast.watched_now(film); self.save()  # what the strangers said is never lost to a stop, and the marks of the drawing before go in the same write: a kill between the two let an old `rest` hide a child (review 4)
            if beside: film["stills"] = beside.result(); film["stills_drawn"] = list(getattr(way, "world", None) or []); self.save()
            found = batch_sight.gone(self, film, way, found, beats, att)  # what is never allowed and was seen before is surely gone, or it still stands. After the save: a stop in there asks again, and loses nothing
            if first and not way and self.build["stage_first"] and not (home / "stage.tsx").is_file() and not self.stop and not M.has(found, V.UNSEEN) and not any(M.starts(x, ("Never allowed", V.C.LOST)) for x in found):
                batch_setting.early(self, home, folder, key)  # strangers saw this film and nothing in it is forbidden or lost: its stage is opened beside it, and the format's other films need not wait for its last mending
        told = V.heard(found, sent); apart = []; route = W.on(self) and not self.paint
        if route:  # each remark to where its cause sits. What breaks the film or the brand always goes to whoever draws it
            told = W.label(self, film, W.sort(told, film["beats"], frames / F.FPS if film.get("landed") else None, (last.get("long_now") or last.get("long")) if last else ends, drawer="" if way else "stage" if first else "scene", film=film, pace=bool(self.build.get("pace"))))
            seen[-1]["found"] = [x for x in told if M.text(x) != V.NOBODY]
            apart = [x for x in told if x["sits_in"] != "staging" and not V.broken([x])]; told = [x for x in told if x not in apart]
        owes = fast and not film.get("looked")  # the writer has not looked at its own film yet: its look and this mending are one turn (batch_fast.py)
        if last and film.get("rest") is not None: told, apart = [x for x in told if M.text(x) in film["rest"] or V.broken([x])], [x for x in apart if M.text(x) in film["rest"]]  # the look answered the others already. The record of what was said stays whole
        listed = lambda rows: "\n".join((f"{i}. " if route else "- ") + V.urgent(x, bool(film.get("last_cure"))) for i, x in enumerate(M.texts(rows), 1))
        cut = A.wanted(self, film, way, told, apart) if route else None
        if cut and A.cure(self, film, way, cut, [x for x in [*told, *apart] if x not in cut["rows"]]):  # one line said anew, or one beat less: the same film on its new times
            film["acted"] = batch_fast.cured(film, cut) if owes else len(seen); self.save(); return self.shoot(film, home, first)
        go = V.go_on(told if route else found, None if route else sent, film["redo"], MENDS, FIXES)
        if go == "replace" and not film.get("last_cure") and not self.paint and V.removable(V.broken(told if route else found)):
            film["last_cure"], go = True, "mend"  # one more mending that only takes the thing out: a finished film is not thrown away for something that can be left out
            told = [x for x in (told if route else found) if V.broken([x])]
        if go == "keep":  # advice is not skipped: what is still said is mended once more or stays for a reason that is written down
            more = batch_lean.advice(self, film, told, V.weigh(self, film, told, film["redo"] < (FIXES if batch_lean.weighty(self, told) else MENDS) and not self.paint))
            if route: W.leave(film, [x for x in told if M.text(x) not in M.texts(more)])
            go, told = ("mend", more) if more else (go, told)
        if owes and go == "keep": go, told = "mend", [x for x in told if M.text(x) not in (V.UNSEEN, V.UNREAD)]  # nothing to mend, and the writer's own look is still owed
        if told:
            self.note("decisions.jsonl", film=key, title=film["idea"]["title"], about="finished film", found=M.texts(told), decision=dict(mend="fix").get(go, go),
                      reason=dict(mend="Mended by one list", keep="Nothing in it breaks the film or the brand: the best version goes out, and the report says why each remark stayed", replace="The film or the brand is still broken after its mending").get(go))
        if go == "keep" and not apart:
            if batch_fast.must_draw(self, film, seen): rounds = int(bool(film.get("redone_for"))); continue
            break
        if go == "replace":
            import batch_ask; batch_ask.carried(self, film, V.broken)  # an earlier drawing may go out in its place only when it does not hold what broke this one
        if go == "replace" and not V.broken(V.best(seen)["found"]):
            break  # a mending that broke something never costs the version before it
        if go == "replace":
            if first and not last and not film.get("dirty") and not any(M.starts(x, ("Never allowed", V.C.LOST)) for x in found):
                batch_setting.kept_now(self, home, folder, key)  # only the story failed, the picture was clean: the stage it built is kept, so the format's other films need not wait for a second one
            raise Replaced("Film replaced by the next idea: " + "; ".join(M.texts(V.broken(found)))[:300])
        if go == "mend":
            told = sorted(told, key=lambda x: not V.broken([x]))  # what breaks the film stands first
            found = told
            fix = listed(found)
            if route and any(x["sits_in"] == "figures" for x in apart): fix += "\n\nAlso said, about how the people or the place are drawn. You cannot redraw them, but you may turn, cover or leave out of the picture what is not needed:\n" + "\n".join("- " + M.text(x) for x in apart if x["sits_in"] == "figures")
            fix += batch_guard.keep(self, film)
        if go == "mend" and way:
            nobody = M.has(seen[-1]["found"], V.UNSEEN); weighed = False
            answer, moved = batch_fast.turn(self, film, way, fix if told else ("- (nobody could watch the film)" if nobody else "- (they had no remark to mend)") + fix, recap, not nobody) if owes else (way.redo(fix, recap), True)
            if not moved and V.broken(told):  # what breaks the film or the brand is never left by a look: the usual mending follows at once, for that alone, and counts
                told = V.broken(told); answer, moved = way.redo(listed(told) + batch_guard.keep(self, film), recap), True
            elif not moved and batch_lean.weighty(self, told) and not self.paint:  # what two strangers said, or a fault at a second they could name, is not left on the writer's word alone: the answerer weighs it, as for every film
                batch_fast.left(film, told, answer); weighed = True; more = V.weigh(self, film, told, True)
                if more: told = more; answer, moved = way.redo(listed(told) + batch_guard.keep(self, film), recap), True
            if L.thrown(self, film, way, told): film["acted"], once = len(seen) - 1, seen[-1]; self.save(); continue  # "remark_ledger": a mending that could not be played was not made. Nothing is drawn or watched for it, its remarks are taken up again
            film["answered"] = V.replies(answer); batch_sight.answers(self, film, answer)
            if route: apart += W.handed_on(told, answer)
            if route and moved: W.redrawn(film, [(i, x) for i, x in enumerate(told, 1) if M.text(x) not in M.texts(apart)], answer or [])
            if moved and "looked" in film: film["unwatched"] = True  # every changed list of a film that goes this way, not only the look's: a limit inside the cheap cures lost a paid mending (review 4)
            if owes and moved: film["acted"] = len(seen)
            if not moved:  # the writer looked and left every beat as it is: nothing new to draw or to watch. Its answers are the reasons in the report, and the same remarks are not sent a second time
                go = "keep"; film["rest"] = M.texts(apart) if route else []
                if not weighed: batch_fast.left(film, told, answer)
                if not (route and apart) and not batch_fast.must_draw(self, film, seen): film["acted"] = len(seen); self.save(); break
        elif go == "mend":
            words, session = self.jobs.run("scene redo", key, handed(film, first) + J.REDO.format(fix=fix + J.unstyled(core.look_of(film) if (core.look_of(film) or {}).get("id") in core.OWN_FRAME else None), seen=recap[:batch_round.LONG]), folder=desk, tools=TOOLS, resume=film.get("session"))
            film["answered"], film["session"] = V.replies(words), film.get("session") or session
            if route: W.redrawn(film, list(enumerate(told, 1)))
        if route: film["acted"] = len(seen) - 1  # a stop before the cheap cures are done: the same remarks are taken up again
        film["redo"] += go == "mend" and not (owes and not told) and not L.counted(way); rounds = int(go == "mend")  # counted once the fix was really made. A look that had no remark to mend is no mending
        if route:
            cured, longer, back = W.mend(self, film, way, home, apart, speak) if apart else (False, {}, [])
            if go == "keep" and not cured and not longer and not (film.get("unheard") or film.get("unwatched")):  # a line that was written anew is always drawn and watched
                if not back: break
                if owes: film["rest"] = M.texts(back)  # after the one look only what it has not answered yet goes to the shot writer
                film["acted"], once = len(seen) - 1, seen[-1]; self.save(); continue  # its cheap cure is used up: the same remarks once more, now for the shot writer
            film["acted"] = len(seen)
            if longer: V.retime(film, takes, longer); self.save(); return self.shoot(film, home, first)  # the same film with its new times: whoever drew it sees those beats once more
        elif go == "mend" and film.get("acted") is not None: film["acted"] = len(seen)  # without the route nothing else moves on what the look set, and every later mending would never be drawn (review 4)
        self.save()
    if first and not (home / "stage.tsx").is_file() and not M.has(found, V.UNSEEN):  # a stage nobody looked at is no model for other films
        batch_setting.kept_now(self, home, folder, key)
    if way:
        way.keep()
    V.deliver(self, film)
    batch_fast.posted(self)  # its title and caption are written now, not after the order's last film
