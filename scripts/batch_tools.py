"""Five small tools for finished films, each a command of scripts/shorts.py:

  again RUN SLOT --out FILE     draws a finished film again from what is stored, with other switches. No AI job, and nothing in the run changes.
  review RUN SLOT [--played]    sends a finished film back into the loop of its batch, with the run's switches: first its viewers, then the mending.
  setting RUN FORMAT --parade   draws the test film of a setting's board, or (--board) makes that board, outside a batch.
  looks RUN SLOT --frames .. --out FOLDER   the same moments of a film in every three.js look, and one sheet of them.
  pair FILE_A FILE_B            readers who do not know which film is which look at both and say which one they would send.

`batch RUN` never uses this file."""
import json, os, re, shutil, subprocess, tempfile, time
from pathlib import Path
import core, batch_setting, batch_film as F, batch_jobs as J, batch_judge as V, batch_landing as L, batch_play as P, batch_versions as VS, shots as S
from ledger import exclusive, running

PLAYER = Path(__file__).resolve().parents[1] / "studio-kit/src/player.tsx"


def knows(word):
    """Whether the player draws this at all: a switch it does not know would change nothing, and nobody would notice."""
    core.check(re.search(rf"\b{word}\b", PLAYER.read_text(encoding="utf-8-sig")), f"The player does not know \"{word}\" yet, so the film would look as it does without it")


def finished(run, slot):
    """The batch of a run without its log of steps, and one finished film of it."""
    import batch
    core.check(slot, "Name the film too, for example ig-01")
    b = batch.Batch(run, only=[slot]); F.STEPS = None; film = b.s["films"][slot]
    core.check(film.get("state") == "done" and film.get("beats"), f"{slot} of {run} is not a finished film")
    return b, film, b.dir / slot / f"t{film['tries']}"


# ---- again
def again(a):
    out = Path(a.out or ""); core.check(a.out and out.is_absolute(), "--out takes an absolute path")
    core.check(not out.exists(), f"{out} is there already. Take another name")
    b, film, att = finished(a.run, a.slot); desk, key, platform = att / "desk", a.slot, film["platform"]; played = film.get("way") == "player"
    core.check(film.get("way") in ("player", "code"), "Only a film drawn here can be drawn again, not one from bought clips")
    core.check(played or a.life is None and a.still is None, "--life and --still belong to films from a shot list. This one is coded")
    core.check(a.look3d in (None, "", *core.LOOKS), f"--look3d is one of {', '.join(core.LOOKS)}, or \"\" for the setting as it was made")
    core.check(not getattr(a, "light", None) or not (a.look3d if a.look3d is not None else (core.read(desk / "play.json") if played else film.get("dress") or {}).get("look3d")), "--light is never laid over a look of the sheet. Add --look3d \"\" to draw this film as its setting was made")
    lit = None if getattr(a, "light", None) is None else bool(a.light)
    name = f"again-{b.root.name}-{key}-{os.getpid()}"; photos = {k: p["row"] for k, p in b.photos[platform].items()}; home = batch_setting.of(b, film)
    room = Path(tempfile.mkdtemp(prefix="again-"))
    try:
        if played:
            play = core.read(desk / "play.json"); frames = play["frames"]
            for word, value in (("life", a.life), ("look3d", a.look3d), ("light", lit)):
                if value not in (None, core.SWITCHES[word]): knows(word)
                if value is not None: play[word] = value
            if play.get("life") and "holds" not in play:  # a list from before life was added does not say where its surprises wait
                play["holds"] = S.holds([dict(x, first_frame=round(x["start_s"] * F.FPS), last_frame=round(x["end_s"] * F.FPS) - 1, voice_starts_frame=round(x["say_at"] * F.FPS) if "say_at" in x else None) for x in film["beats"]])
            if a.still is not None:
                knows("still"); beat = next((x for x in film["beats"] if x["n"] == a.still), None); core.check(beat, f"This film has no beat {a.still}")
                play["still"] = [[round(beat["start_s"] * F.FPS), round(beat["end_s"] * F.FPS)]]
            core.write_json(room / "play.json", play, replace=True); worn = str(play.get("look3d") or "")
            src, more = P.SCENE, {"stage.tsx": home / "stage.tsx", "board.tsx": home / "board.tsx", "play.json": room / "play.json"}
        else:
            frames = V.length(desk, round(film["beats"][-1]["end_s"] * F.FPS), film["beats"], F.FPS)
            src, more = F.source(desk, bool(film.get("first")), b.brief["brand"]), {"stage.tsx": desk / "stage.tsx"}
        voice = held(att, room, film["beats"], b.lang) if a.captions else att / "voice.wav"
        if not played: worn = str(a.look3d if a.look3d is not None else (film.get("dress") or {}).get("look3d", "") or "")  # the look this film is really drawn in, named or its own
        folder = F.stage(b.root / "brief.json", key, name, frames, src, F.cues_of(desk, frames / F.FPS), voice, more, photos, "" if played else worn, not played and bool(lit if lit is not None else (film.get("dress") or {}).get("light")))
        out.parent.mkdir(parents=True, exist_ok=True)
        if a.frames:
            wanted = [int(x) for x in a.frames.split(",")]; core.check(all(0 <= n < frames for n in wanted), f"This film has the frames 0 to {frames - 1}")
            made = F.draw(folder, key, wanted, room, platform, most=len(wanted), plain=False); files = [out if len(made) == 1 else out.with_name(f"{out.stem}-{i}{out.suffix}") for i in range(1, len(made) + 1)]
            for one, to in zip(made, files): shutil.copyfile(room / one, to)
            return dict(state="DRAWN", film=key, frames=wanted, files=[str(x) for x in files], **unready(worn))
        long, real = frames / F.FPS, L.clip_of(b, film) if a.landing in ("today", "lead") and film.get("landed") else None; lead = bool(real) and a.landing == "lead"
        if lead: L.lead_in(folder)
        F.film(folder, key, frames, out)
        if real: long = L.join(b, out, real, key, lead, L.said_until(att))
        return dict(state="DRAWN", film=key, frames=frames, seconds=round(long, 3), landed=bool(real), file=str(out), **unready(worn))
    finally:
        shutil.rmtree(room, ignore_errors=True); away(name)


def unready(look):
    """A film drawn again in a look that is not ready is for looking at, never for posting: the answer says so."""
    return dict(not_for_posting=f"{look} is a look of the three.js sheet that is not ready. This file is for looking at how it moves, never for posting") if look in core.DRAWN and look not in core.READY else {}


def held(att, room, beats, lang):
    """The film's voice with its written lines broken by meaning and shared out over their whole beat. What is spoken stays as it was."""
    data = core.read(att / "voice.json"); quiet = [(b["start_s"] * F.FPS, b["end_s"] * F.FPS) for b in beats if b.get("written") and not b["say"]]
    core.check(quiet, "This film has no written line, so held captions would change nothing")
    new = F.written(beats, lang, True); data["caps"] = sorted([c for c in data["caps"] if not any(x <= c["a"] < y for x, y in quiet)] + [dict(c, who=c.get("who", "N")) for c in new], key=lambda c: c["a"])
    core.write_json(room / "voice.json", data, replace=True); shutil.copyfile(att / "voice.wav", room / "voice.wav")
    return room / "voice.wav"


def away(name):
    """The build folder of a tool goes when the tool is done. Windows holds the last pictures for a moment after they are drawn."""
    for wait in (0, .5, 1, 2):
        time.sleep(wait); F.studio.drop(F.studio.RUNTIME / "v3-local" / name)
        if not (F.studio.RUNTIME / "v3-local" / name).exists(): return


# ---- looks
def looks(a):
    """The same moments of one finished film in every three.js look, each frame clean, and one sheet with a column a look."""
    from PIL import Image
    out = Path(a.out or ""); core.check(a.out and out.is_absolute(), "--out takes an absolute path of a folder"); wanted = [int(x) for x in (a.frames or "").split(",") if x]; core.check(wanted, "Name the moments: --frames 20,620,790")
    names = [x.strip() for x in a.look3d.split(",")] if a.look3d else ["", *core.DRAWN]; core.check(all(x in ("", *core.LOOKS) for x in names), f"--look3d takes looks of {', '.join(core.LOOKS)}")  # "": the setting as it was made
    b, film, att = finished(a.run, a.slot); core.check(film.get("way") == "player", "This one is coded. Take a film from a shot list"); home = batch_setting.of(b, film); photos = {k: p["row"] for k, p in b.photos[film["platform"]].items()}
    out.mkdir(parents=True, exist_ok=True)
    for look in names:
        name = f"look-{b.root.name}-{a.slot}-{look or 'made'}-{os.getpid()}"; room = Path(tempfile.mkdtemp(prefix="look-"))
        try:
            play = dict(core.read(att / "desk/play.json"), look3d=look, light=False); core.write_json(room / "play.json", play, replace=True)
            folder = F.stage(b.root / "brief.json", a.slot, name, play["frames"], P.SCENE, dict(bed="none", cues=[]), att / "voice.wav", {"stage.tsx": home / "stage.tsx", "board.tsx": home / "board.tsx", "play.json": room / "play.json"}, photos)
            F.bare(folder, a.slot, wanted, room)
            for n in wanted: shutil.copyfile(folder / "out/bare" / f"f{n:04d}.jpg", out / f"{look or 'made'}-{n}.jpg")
        finally:
            shutil.rmtree(room, ignore_errors=True); away(name)
    rows = [[Image.open(out / f"{look or 'made'}-{n}.jpg") for look in names] for n in sorted(wanted)]; w, h = (450, 800) if len(names) < 9 else (270, 480); page = Image.new("RGB", (w * len(names), h * len(rows)), "white")
    for y, row in enumerate(rows):
        for x, one in enumerate(row): page.paste(one.convert("RGB").resize((w - 6, h - 6)), (x * w + 3, y * h + 3))
    page.save(out / "sheet.jpg", quality=88)
    return dict(state="LOOKS DRAWN", columns=[x or "as made" for x in names], frames=sorted(wanted), sheet=str(out / "sheet.jpg"), **({"not_ready": [x for x in names if x in core.DRAWN and x not in core.READY]} if any(x in core.DRAWN and x not in core.READY for x in names) else {}))


# ---- review
def review(a):
    with exclusive(P.HOME / "runs" / core.identifier(a.run) / "batch/batch.lock"):
        b, film, att = finished(a.run, a.slot); return reviewed(b, film, att, a.played)


def reviewed(b, film, att, played=False):
    """A finished film goes back to its viewers. What it is now is kept as a version, and it stays the film that is out until another one passed."""
    slot, desk = film["slot"], att / "desk"
    core.check(film.get("way") != "clips", "A film from bought clips would buy them again. It cannot be looked at anew")
    core.check(played or (desk / ("shots.json" if film.get("way") == "player" else "scene.tsx")).is_file(), f"The working files of {slot} are gone, it can only be made new")
    core.check(not played or P.ready(b.home(b.cards[slot])), f"The setting of {slot} has no board, so nothing can be played on it. First: shorts.py setting {b.root.name} {b.cards[slot]['name']} --board")
    n = (VS.used(att, film) or [0])[-1]
    if not VS.whole(att, n)[0]:  # a film from before versions were kept, or one whose last version was never watched
        VS.keep(att, film, n, long=film.get("seconds"))
    kept = att / "versions" / str(n); out = b.root / "films" / f"{slot}.mp4"
    if out.is_file(): shutil.copyfile(out, kept / "film.mp4")
    film.setdefault("was", dict(folder=f"versions/{n}", review=True, had={k: film.get(k) for k in dict.fromkeys(("seconds", "post", "way", "first", "landed", "dress", "plain", "changed", "watched", "remarks", "setting", "landing", "held", *V.WORDS))}))
    film["seen_before"] = [*(film.get("seen_before") or []), *(film.get("seen") or [])]
    for k in ("session", "dress", "tech") + (("changed", "first", "way", "plain") if played else ()):
        film.pop(k, None)
    (desk / "play.json").unlink(missing_ok=True)  # with it the film would keep the life and the look it was drawn with. Its shot list stays, and the version keeps both
    V.fresh(film); batch_setting.newest(b, film); film.update(state="build", redo=0, seen=[], **({} if played else dict(review=True))); b.save()
    return dict(state="REVIEW NOTED", film=slot, way="played from a shot list" if played else film.get("way"), kept=str(kept), next=f"python -B -X utf8 scripts/shorts.py batch {b.root.name} --only {slot}")


# ---- setting
def setting(a):
    import batch
    core.check(a.slot, "Name the format too"); core.check(a.parade + a.board + a.mend == 1, "Say one of --parade, --board and --mend")
    busy = running(); core.check(not busy, f"A batch is running ({', '.join(busy)}). Settings belong to every run, so this waits until it has ended")
    b = batch.Batch(a.run); F.STEPS = None; homes = {b.home(c).name: b.home(c) for c in b.cards.values()} | {c["name"]: b.home(c) for c in b.cards.values()}
    core.check(a.slot in homes, f"{a.run} has no format {a.slot}. It has: {', '.join(sorted({c['name'] for c in b.cards.values()}))}")
    home = homes[a.slot]; core.check((home / "stage.tsx").is_file(), f"{home.name} has no stage yet: its first film makes it")
    if a.mend: return batch_setting.mend(b, home)
    if a.board:
        core.check(not P.ready(home), f"{home.name} has a board already"); core.check(not P.settled(home), f"No board could be made for {home.name}: read board.failed in {home}. Delete that file to try again")
        P.board(b, home); core.check(P.ready(home), f"No board was made. Read runs/{b.root.name}/batch/faults.jsonl")
        return dict(state="BOARD READY", format=home.name, folder=str(home), **({"strangers": batch_setting.seen_parade(b, home)} if a.look or "board_parade" in b.build["readers"] else {}))
    desk, written = b.dir / f"parade-{home.name}", b.dir / f"board-{home.name}" / "board.tsx"; written = home / "board.tsx" if P.ready(home) or not written.is_file() else written  # the board that films are really played on
    core.check(written.is_file(), f"{home.name} has no board to draw. First: setting {a.run} {a.slot} --board"); name = f"parade-{b.root.name}-{home.name}"
    core.clear(desk); P.desk_of(b, home, desk); shutil.copyfile(written, desk / "board.tsx")
    try:
        vocab, names = P.parade(b, home, desk, name)
    finally:
        away(name)
    return dict(state="PARADE DRAWN", format=home.name, board=str(written), kinds=len(vocab["kinds"]), folder=str(desk), pictures=names, **({"strangers": batch_setting.strangers(b, home, desk, names)} if a.look else {}))


# ---- pair
def pair(a):
    """Two film files, always seen with the new eyes (batch_pair.py), also when no run is named."""
    import batch_eyes, batch_facts, batch_pair
    files = [Path(a.run), Path(a.slot or "")]; core.check(all(p.is_file() for p in files), "pair takes two film files"); core.check(a.readers > 0, "At least one reader")
    films = []
    for file, where in zip(files, (a.a, a.b)):
        film = record(where); end = batch_eyes.drawn(batch_facts.whose(P.HOME / "runs" / where.partition("/")[0], film), film, file) if film and film.get("landed") else None
        films.append(dict(video=file, beats=film["beats"] if film else None, end=end))
    log = P.HOME / "state/pairs"; log.mkdir(parents=True, exist_ok=True); jobs = J.Jobs(log / "jobs.jsonl", limit=a.readers * 2)
    got = batch_pair.compare(lambda *x, **how: jobs.ask("two versions", "pair", *x, **how), films, a.readers, "two short videos")
    result = dict(state="COMPARED", a=str(files[0]), b=str(files[1]), **batch_pair.said(got), why=[("same: " if n is None else "AB"[n] + ": ") + why for n, why in got])
    with (log / "pairs.jsonl").open("a", encoding="utf-8", newline="") as f: f.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result


def record(where):
    """The record of a film named as RUN/SLOT."""
    if not where:
        return None
    run, _, slot = where.partition("/"); path = P.HOME / "runs" / core.identifier(run) / "batch/state.json"
    film = (core.read(path).get("films") or {}).get(slot) if path.is_file() else None
    core.check(film and film.get("beats"), f"{where} is not a film of a run here")
    return film


TOOLS = dict(again=again, review=review, setting=setting, looks=looks, pair=pair)
