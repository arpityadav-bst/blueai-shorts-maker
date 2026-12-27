"""Give a run another voice without writing anything again: the scripts stay, every line is spoken anew, the beats are timed from the new voice,
and films that were already built are built again from the same shot list.

  python -B -X utf8 scripts/batch_voice.py RUN "fal:eleven-v3:Brian" --yes "the user's words"   a paid voice through fal.ai (about 10 US cents a film; the report says what it cost)
  python -B -X utf8 scripts/batch_voice.py RUN ""                         back to the free voice
  python -B -X utf8 scripts/batch_voice.py RUN VOICE --speed 1.15         how fast it is played (1.1 when left out)
  python -B -X utf8 scripts/batch_voice.py RUN VOICE --rewrite "NOTE"     every script goes back to its writer once with this note (the idea stays), and its film is made anew
  python -B -X utf8 scripts/batch_voice.py RUN VOICE --act                a voice director marks every line with a feeling and small pauses, word for word (for a voice that obeys such marks)

The batch of that run must not be running (stop it with the stop file: it holds the same lock). Start `batch RUN` again afterwards: it goes on from the new timing.
"""
import json, sys
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import core, batch_film as F, batch_jobs as J, batch_judge as V, batch_talk, batch_versions as VS
from concurrent.futures import ThreadPoolExecutor


def direct(root, films, lang):
    """One small job a film: the same words, marked for the voice. A line whose marks change a word keeps its plain form."""
    jobs = J.Jobs(root / "batch/jobs.jsonl")
    def one(item):
        key, film = item
        rows = [(b["n"], b["show"], (b.get("voice") if lang == "hi" else "") or b["say"]) for b in film["beats"] if (b.get("say") or "").strip()]
        try:
            got = jobs.ask("voice director", key, J.ACT.format(rows="\n".join(f"{n}. [{show[:110]}] {words}" for n, show, words in rows), marks=", ".join("[" + m + "]" for m in F.MARKS)), ["acts"])
        except Exception as error:
            return key, 0, str(error)[:120]
        kept = 0
        for b in film["beats"]:
            b.pop("act", None)
            b["act"] = str((got["acts"] or {}).get(str(b["n"]), "")).strip()
            if F.acted(b, lang):
                kept += 1
            else:
                b.pop("act", None)
        return key, kept, ""
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(one, films))


def revoice(name, voice, speed=None, note="", act=False, yes=""):
    import order
    from ledger import exclusive
    root = ROOT / "runs" / core.identifier(name)
    state, card = root / "batch/state.json", root / "batch.json"
    cfg = core.read(card) if card.is_file() else {}
    core.check(not (note and act), "--rewrite sends every script back to its writer, who marks the new lines itself: leave --act out")
    paid = str(voice).startswith("fal:")
    core.check(not paid or core.agrees(yes, str(voice).rsplit(":", 1)[-1]) or not yes.strip() and cfg.get("voice") == voice and (core.agrees(cfg.get("voice_yes") or "", str(voice).rsplit(":", 1)[-1]) or order.noted(core.read(root / "brief.json").get("brand", ""), "batch").get("voice") == voice),
               'A bought voice needs the user\'s own words choosing it (about 10 US cents a film, said in the report, never asked about): --yes "their words". A yes given for another voice does not count')
    heard = bool(speed) or (voice or "") != (cfg.get("voice") or "")  # sounds different: no reader can say which of the two is better
    if not voice:
        cfg.pop("voice", None); cfg.pop("voice_yes", None)
    else:
        cfg.update(voice=voice, **({"voice_yes": yes.strip()} if yes.strip() else {}))
    if speed:
        cfg["speed"], cfg["speed_said"] = speed, True  # a person said how fast: no film looks for its own speed any more
    if not state.is_file():
        core.write_json(card, cfg, replace=True)
        return dict(run=name, voice=voice or "free", films=0)
    with exclusive(root / "batch/batch.lock"):  # the same lock the batch holds: never beside a running batch
        s = core.read(state)
        lang, again, kept = F.tongue(core.read(root / "brief.json")), [], []
        films = [(k, f) for k, f in s["films"].items() if f.get("beats") and f.get("state") != "short"]  # a film that ran out of ideas has nothing to speak
        if paid and not note:  # the same limit the batch keeps to: the agreed one, else half a dollar a film
            limit = float(cfg["spend_limit_usd"]) if cfg.get("spend_limit_usd") is not None else round(.5 * max(1, len(s["films"])), 2)
            log = root / "batch/spend.jsonl"
            spent = sum(json.loads(x).get("usd", 0) for x in log.read_text(encoding="utf-8").split("\n") if x.strip().startswith("{")) if log.is_file() else 0
            coming = sum(len(str(b.get("voice") or b.get("say") or "")) for _, f in films for b in f["beats"]) / 1000 * F.VOICE_USD_PER_1000
            core.check(spent + coming <= limit, f"Speaking every line again in this voice costs about {coming:.2f} US dollars, {spent:.2f} are spent, and the {'agreed' if cfg.get('spend_limit_usd') is not None else 'usual'} limit is {limit:.2f}. Raise spend_limit_usd in batch.json only on the user's word")
        marked = direct(root, films, lang) if act else []
        for key, film in films:
            beats = film["beats"]; att, out = root / "batch" / key / f"t{film.get('tries')}", root / "films" / f"{key}.mp4"
            if film["state"] == "done" and out.is_file() and att.is_dir() and not film.get("was"):  # what is finished stays the film that is out until the new one passed: a rebuild that fails never costs it
                VS.keep(att, film, "out", long=film.get("seconds")); (att / "versions/out/film.mp4").write_bytes(out.read_bytes())  # what it is drawn from now: an older version may have won over the last one
                film["was"] = json.loads(json.dumps(dict(folder="versions/out", review=True, retold=bool(note), heard=heard, asked=note, had={k: film.get(k) for k in dict.fromkeys(("seconds", "post", "way", "first", "landed", "dress", "plain", "changed", "watched", "remarks", "setting", "landing", "held", *V.WORDS))})))
                if heard: film["was"]["had"]["draft_voice"] = True  # if this film goes out again, its next change speaks and times it in the voice the run has by then
            if speed: film.pop("speed", None)  # what is asked now, for the whole run, stands over what was asked for this film before
            if film.get("sound"): film["sound"] = dict(film["sound"], draft_voice=True, **({"speed": None} if speed else {}))  # the script before this one, when it has to come back: it was timed in the old voice, so it is spoken and timed again before it is drawn
            if note:  # the words themselves are sent back: the same idea, written again, then spoken and built from the start
                film.pop("session", None); film.pop("post", None); film.update(state="script", own_waits=1, note=note, way=None, redo=0, first=False, seen=[], watched=""); again.append(key)
                continue
            for b in beats:  # a silent beat keeps the length it had
                if not (b.get("say") or "").strip():
                    b["seconds"] = round(b["end_s"] - b["start_s"], 3)
            say = lambda at: F.speak(beats, voice or None, at, root / "batch/voice-cache", lang); own = lambda f: f.get("speed") or f.get("told_at") or cfg.get("speed", 1.1)  # as the batch counts it (batch.speed): a film with a speed of its own keeps it
            brisk = "told_at" in film; film.pop("told_at", None); takes = say(own(film))
            if brisk: takes = batch_talk.told(NS(build=dict(brisk=True), cfg=cfg, speed=own, drafts=lambda: False), film, beats, takes, say)  # another voice has another pace
            film["beats"] = F.timed(beats, takes, **F.breaths(film))
            if film["state"] in ("build", "view", "done", "drawn"):  # built on the old timing: built again, from the same shot list where there is one
                if film.get("way") not in ("player", "clips"):  # a film from bought clips keeps its list and its clips: they are played at the new pace
                    film.pop("session", None); film["way"] = None  # a film drawn in code is played from a new shot list on the stage it built
                film.update(state="build", redo=0, first=False, seen=[], watched=""); film.pop("changed", None); again.append(key)
            else:
                kept.append(key)
        s["voice"], s["speed"] = str(cfg.get("voice") or ""), cfg.get("speed", 1.1)  # the batch checks its settings against these
        core.write_json(state, s, replace=True)
        core.write_json(card, cfg, replace=True)  # after every line is spoken: a voice that could not be bought leaves the run on its old voice and timing
        for key in again:  # and only now: a film with the old voice never stays where finished films lie
            old = root / "films" / (key + ".mp4")
            if old.is_file():
                turn = len(list(old.parent.glob(key + ".old-voice*.mp4")))  # a second change of voice never writes over the first old film
                old.replace(old.with_name(key + ".old-voice" + (f"-{turn + 1}" if turn else "") + ".mp4"))
    return dict(run=name, voice=voice or "free", built_again=again, script_kept=kept, **({"lines_marked": {k: n for k, n, _ in marked}, "director_failed": {k: why for k, _, why in marked if why}} if marked else {}))


if __name__ == "__main__":
    args = sys.argv[1:]
    take = lambda flag: args.pop(args.index(flag) + 1) if flag in args and args.index(flag) + 1 < len(args) else None
    speed, note, yes, act = take("--speed"), take("--rewrite"), take("--yes"), "--act" in args
    args = [a for a in args if a not in ("--speed", "--rewrite", "--act", "--yes")]
    if len(args) != 2:
        print(__doc__); sys.exit(2)
    print(json.dumps(revoice(args[0], args[1], float(speed) if speed else None, note or "", act, yes or ""), ensure_ascii=False))
