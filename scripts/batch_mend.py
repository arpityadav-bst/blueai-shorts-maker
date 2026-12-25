"""One film from its script to the finished file: drawn, looked at, rendered, watched by strangers, mended by one list, delivered.
`self` is the batch (scripts/batch.py). The counts of the whole batch stand here, so that the batch and the mending read the same ones."""
import shutil
import core, face, batch_after as A, batch_cause as W, batch_draw, batch_film as F, batch_guard, batch_jobs as J, batch_judge as V, batch_library, batch_paint, batch_play as P, batch_remarks as M, batch_round, batch_upstream, batch_versions as VS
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
    beats = film["beats"]; frames = round(beats[-1]["end_s"] * F.FPS)
    if self.paint:
        batch_paint.sheets(self, home, card)
    takes = F.speak(beats, self.cfg.get("voice"), self.speed(film), self.dir / "voice-cache", self.lang)
    speak = lambda: F.voice(att, beats, takes, self.cfg["voice"] if str(self.cfg.get("voice", "")).startswith("fal:") else "kokoro " + (self.cfg.get("voice") or F.TONGUES[self.lang]["voice"]), self.lang, **({"sense": True} if self.up or film.get("held") else {}))
    speak()
    photos = self.photos[card["platform"]]
    desk, drawn = att / "desk", film.get("change") or film.get("changed") or film.get("seen") or film.get("review")  # a person watched this film and asked for something: it stays the film it is
    script = script_of(self, film)
    V.rework(film, desk, script); drawn = drawn or film.get("change")
    way = batch_paint.Painter(self, film, home, desk, script) if self.paint else P.Player(self, film, home, desk, script) if P.ready(home) and not first and not (drawn and film.get("way") == "code") else None  # pictures, a shot list on a stage with a board, or code
    if way:
        way.start()
        if self.cfg.get("until") == "drawn": return batch_draw.first_drawing(self, film, way)
        if film.get("change"):
            longer = way.change(film["change"]) if isinstance(way, P.Player) else way.redo("The person this film was made for watched it and wants: " + film["change"], ""); film["changed"] = film.pop("change")
            if longer: V.retime(film, takes, longer); self.save(); return self.shoot(film, home, first)  # silent beats got a new length: the same shot list on the new times
            self.save()
    elif film.get("change"):  # a person watched the finished film and asked for something: the scene that exists is changed
        V.change(self, film, desk, first, TOOLS); self.save()
    elif not ((film.get("session") or film.get("way") == "code") and film.get("first") == first and film.get("way") != "player" and (desk / "scene.tsx").is_file()):  # started again after a stop: the scene that exists is kept, if its stage is still the same one
        shutil.rmtree(desk, ignore_errors=True)  # nothing of an older story may be left in this folder
        example = F.desk(desk, self.brief["brand"], script, None if first else home, self.fine)
        _, film["session"] = self.jobs.run("scene" if first else "scene on stage", key, J.SCENE.format(frames=frames, platform=card["platform"], example=example, stage=(J.FIRST.replace("{brand}", batch_library.short(self.brief["brand"])) if first else J.NEXT) + (J.FINE if self.fine else "")),
                                           folder=desk, tools=TOOLS)
        film["first"] = first; film["way"] = "code"; self.save()
    rounds = 0 if film.get("review") else self.cfg.get("looks", 1) if way else LOOKS  # a finished film that is looked at anew goes to its viewers first. a played film is framed by the player and measured: one look is enough
    once = None
    while True:
        last, once = once or V.owed(film, att, not first or (home / "stage.tsx").is_file()), None
        if last:
            found, recap, sent = M.records(last["found"], beats, last.get("long")), last.get("recap") or "", last["sent"]
        else:
            folder = way.look(rounds) if way else self.look(film, desk, key, frames, rounds)
            frames = frames if way else V.length(desk, frames, beats, F.FPS)
            ends = frames / F.FPS
            real = landing(self, film); lead = bool(real) and how(self, film) == "lead"
            if lead: lead_in(folder)
            n = VS.following(att, film); video = F.film(folder, key, frames, att / f"video-{n}.mp4")  # one file for each version that was seen: nothing is drawn over
            try:
                if real:  # the film lands on a real clip of the brand: joined before the viewer sees it, so the viewer judges the whole film. What it was without the clip is kept
                    shutil.copyfile(video, att / f"plain-{n}.mp4"); ends = join(self, video, real, key, lead, said_until(att))
            except Exception as error:  # a clip that cannot be joined never costs the film
                real = None; self.note("faults.jsonl", film=key, fault="The real clip could not be joined, the film is delivered without it: " + str(error)[-300:])
            film["landed"] = "lead" if real and lead else bool(real)
        seen = film.setdefault("seen", [])
        if not last:
            found, recap, sent = V.watched(self, film, video, F.cues_of(desk, frames / F.FPS), att / "view", first)
            found = M.records(found, beats, ends)
            seen.append(dict(video=video.name, of="" if M.has(found, V.UNSEEN) else core.file_id(video) if video.is_file() else None, found=found, sent=sent, long=ends, frames=frames, recap=recap[:batch_round.LONG], understood=film.get("understood"), viewers=film.get("viewers", 1)))
            VS.keep(att, film, n, frames=frames, long=ends); film.pop("review", None); film["past"] = [*(film.get("past") or []), *(x for x in found if M.text(x) != V.UNSEEN)]; self.save()  # what the strangers said is never lost to a stop
        told = V.heard(found, sent); apart = []; route = W.on(self) and not self.paint
        if route:  # each remark to where its cause sits. What breaks the film or the brand always goes to whoever draws it
            told = W.label(self, film, W.sort(told, film["beats"], frames / F.FPS if film.get("landed") else None, last.get("long") if last else ends, drawer="" if way else "stage" if first else "scene", film=film))
            seen[-1]["found"] = [x for x in told if M.text(x) != V.NOBODY]
            apart = [x for x in told if x["sits_in"] != "staging" and not V.broken([x])]; told = [x for x in told if x not in apart]
        cut = A.wanted(self, film, way, told, apart) if route else None
        if cut and A.cure(self, film, way, cut, [x for x in [*told, *apart] if x not in cut["rows"]]):  # one line said anew, or one beat less: the same film on its new times
            film["acted"] = len(seen); self.save(); return self.shoot(film, home, first)
        go = V.go_on(told if route else found, None if route else sent, film["redo"], MENDS, FIXES)
        if go == "keep":  # advice is not skipped: what is still said is mended once more or stays for a reason that is written down
            more = V.weigh(self, film, told, film["redo"] < (FIXES if V.weighty(told) else MENDS) and not self.paint)
            if route: W.leave(film, [x for x in told if M.text(x) not in M.texts(more)])
            go, told = ("mend", more) if more else (go, told)
        if told:
            self.note("decisions.jsonl", film=key, title=film["idea"]["title"], about="finished film", found=M.texts(told), decision=dict(mend="fix").get(go, go),
                      reason=dict(mend="Mended by one list", keep="Nothing in it breaks the film or the brand: the best version goes out, and the report says why each remark stayed", replace="The film or the brand is still broken after its mending").get(go))
        if go == "keep" and not apart:
            break
        if go == "replace" and not V.broken(V.best(seen)["found"]):
            break  # a mending that broke something never costs the version before it
        if go == "replace":
            if first and not last and not film.get("dirty") and not any(M.starts(x, ("Never allowed", V.C.LOST)) for x in found):
                F.keep(home, folder, key); batch_library.keep(self, folder)  # only the story failed, the picture was clean: the stage it built is kept, so the format's other films need not wait for a second one
            raise Replaced("Film replaced by the next idea: " + "; ".join(M.texts(V.broken(found)))[:300])
        if go == "mend":
            found = told
            fix = "\n".join((f"{i}. " if route else "- ") + x for i, x in enumerate(M.texts(found), 1))
            if route and any(x["sits_in"] == "figures" for x in apart): fix += "\n\nAlso said, about how the people or the place are drawn. You cannot redraw them, but you may turn, cover or leave out of the picture what is not needed:\n" + "\n".join("- " + M.text(x) for x in apart if x["sits_in"] == "figures")
            fix += batch_guard.keep(self, film)
        if go == "mend" and way:
            answer = way.redo(fix, recap); film["answered"] = V.replies(answer)
            if route: apart += W.handed_on(told, answer)
            if route: W.redrawn(film, [(i, x) for i, x in enumerate(told, 1) if M.text(x) not in M.texts(apart)], answer or [])
        elif go == "mend":
            words, session = self.jobs.run("scene redo", key, handed(film, first) + J.REDO.format(fix=fix, seen=recap[:batch_round.LONG]), folder=desk, tools=TOOLS, resume=film.get("session"))
            film["answered"], film["session"] = V.replies(words), film.get("session") or session
            if route: W.redrawn(film, list(enumerate(told, 1)))
        if route: film["acted"] = len(seen) - 1  # a stop before the cheap cures are done: the same remarks are taken up again
        film["redo"] += go == "mend"; rounds = int(go == "mend")  # counted once the fix was really made
        if route:
            cured, longer, back = W.mend(self, film, way, home, apart, speak) if apart else (False, {}, [])
            if go == "keep" and not cured and not longer:
                if not back: break
                film["acted"], once = len(seen) - 1, seen[-1]; self.save(); continue  # its cheap cure is used up: the same remarks once more, now for the shot writer
            film["acted"] = len(seen)
            if longer: V.retime(film, takes, longer); self.save(); return self.shoot(film, home, first)  # the same film with its new times: whoever drew it sees those beats once more
        self.save()
    if first and not (home / "stage.tsx").is_file() and not M.has(found, V.UNSEEN):  # a stage nobody looked at is no model for other films
        F.keep(home, folder, key); batch_library.keep(self, folder)
    if way:
        way.keep()
    V.deliver(self, film)
