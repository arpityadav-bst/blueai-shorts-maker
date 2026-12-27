"""The people and the place of a format, over time. A setting is mended by a person's command, never by a batch that draws on it, and a film stays on the setting it was made on.
The one exception is a new setting before any film but its first was drawn on it (switch "stage_first"): two strangers see it by itself and it is mended once, where it stands.

  version.json in a setting's folder says which one it is (none: 1). Before a mending the whole folder is copied beside it as FORMAT@v1, @v2 ... and the
  mended one gets the next number. A film's record holds the number it was made on ("setting"); a film without one was made on version 1.
  `shorts.py setting RUN FORMAT --mend` mends it by its list (remarks.md, and the list of this run); `--board --look` lets two strangers see a new board's test film.
  `shorts.py review` moves a film to the newest version."""
import re, shutil, tempfile, threading, time
from datetime import datetime
from pathlib import Path
import core, batch_cause as W, batch_film as F, batch_jobs as J, batch_parts, batch_play as P, batch_round as R

MENDED = 3  # tries of the one who mends a setting
OPENING = "opening.txt"  # stands in a setting's folder while its board is made and it is mended for the first time
MARKS = shutil.ignore_patterns(batch_parts.LOCK, OPENING)  # never copied with a setting: the batch that mends a new stage holds its lock file, and Windows refuses to copy a locked file (26 Dec 2026: the first mending of a new stage failed for it)
STRANGERS = """You see {n} sheets of still pictures from a cartoon test film without sound or words: {files}. It shows the people, animals and things of one little cartoon world, in one pose after another. There is no story to follow. Open every sheet once, open nothing else.

You are 12 and see this for the first time. For each sheet tell what you see. Then list everything that looks WRONG, broken, rude or like something it surely should not be: a shape that reads as a hole, a hand that ends in a knob, a bush that looks like dung, a face nobody would like, two people one cannot tell apart, somebody much older or younger than the rest who should not be, anybody who looks like a child or a teenager (everybody in this world is a grown-up), a parent who looks no older than their grown child. Part of the test and no fault: the red shade over the edges, a plain ball that shows where somebody holds or wears a thing, a written word that shows where words will stand, a stiff pose. And a simple toy-like style is not a fault.

Shape: {{"opened":"yes when you opened every sheet, else no","seen":"who and what lives in this world, two sentences","wrong":[{{"frame":"the number on the picture","what":"what it looks like, in plain words"}}]}}"""

MEND = """This folder holds the setting of short 3D cartoon films: stage.tsx draws its people and its place, board.tsx names their poses and moves for a player. Films on it are finished and liked. Viewers who saw them said that these things look wrong:

{remarks}

Read stage.tsx, board.tsx, BOARD.md and PARTS.md, look at the pictures {names} (PARADE.md says what each stretch of frames shows), find in the code what draws each of these, and mend the drawing itself for good: a plainer or a joined shape, another silhouette, a colour that belongs there. Change stage.tsx and board.tsx only.

What may not change: the names, places, sizes and exports others use (every kind, pose, gait, place and point of the board stays, films call them by name), who the people are, their colours and clothes, the look of the place. Nothing new is added. What nobody complained about stays as it is.
A remark that is no matter of drawing (who stands where, what a story did) is left.

When you are done answer with one line for each remark: what you changed, or why it was left."""

AGAIN = """Your changes were drawn. The files {names} show the test film of the setting again (PARADE.md says what each stretch shows). For each of these, does it look right now, seen by a stranger? And did anything else change that nobody asked for?

{remarks}

Mend what is still wrong in stage.tsx or board.tsx. If nothing must change, answer exactly DONE and change nothing."""


# ---- versions
def version(home):
    """The number of this setting. A folder without version.json is the first one."""
    path = home / "version.json"
    return int(core.read(path).get("version") or 1) if path.is_file() else 1


def of(batch, film, newest=None):
    """The folder of the setting a film is drawn on: the one it was made on, also after the setting was mended."""
    home = newest or batch.home(batch.cards[film["slot"]]); whole(home); return made_on(home, film)


def made_on(home, film):
    """The version of this setting a film record belongs to."""
    made = film.get("setting") or (1 if film.get("way") in ("player", "code") and film.get("beats") else None)
    old = home.with_name(f"{home.name}@v{made}") if made else None
    return old if made and made != version(home) and old.is_dir() else home


def mark(film, home):
    """Written when a film's drawing begins, and never changed by a mending of the setting."""
    film.setdefault("setting", version(home))


def newest(batch, film):
    film["setting"] = version(batch.home(batch.cards[film["slot"]]))


# ---- strangers look at a board
def strangers(batch, home, desk, names, count=2):
    """What two blind strangers find wrong in a board's test film. Goes on the setting's list. By itself a report that stops nothing; a new setting is mended by it once (open_stage)."""
    room = Path(tempfile.mkdtemp(prefix="world-"))
    try:
        for x in names: shutil.copyfile(desk / x, room / x)
        def one():
            got = batch.jobs.ask("board parade", home.name, STRANGERS.format(n=len(names), files=", ".join(names)), ["opened", "wrong"], kind="reader", folder=room, tools="Read", blind=True)
            return got if J.yes(got["opened"]) else None
        seen = R.many(one, count)
    except (J.Limit, J.Stop): raise
    except Exception as error:
        batch.note("faults.jsonl", film=home.name, fault="No stranger could look at the board: " + str(error)[-300:]); return []
    finally:
        shutil.rmtree(room, ignore_errors=True)
    lines = [f"a stranger at frame {w.get('frame')} of the test film: {str(w.get('what')).strip()[:300]}" for g in seen for w in g["wrong"] or [] if isinstance(w, dict) and str(w.get("what") or "").strip()]
    W.to_setting(batch, dict(slot="its test film"), home, lines); return lines


def seen_parade(batch, home):
    """The board of a setting is drawn and shown to strangers. Never a reason to lose a film."""
    desk, name = batch.dir / f"parade-{home.name}", f"parade-{batch.root.name}-{home.name}"
    try:
        core.clear(desk); P.desk_of(batch, home, desk); shutil.copyfile(home / "board.tsx", desk / "board.tsx"); _, names = P.parade(batch, home, desk, name)
    except (J.Fault, OSError) as error:
        batch.note("faults.jsonl", film=home.name, fault="The board could not be drawn for strangers: " + str(error)[-300:]); return []
    finally:
        F.studio.drop(F.studio.RUNTIME / "v3-local" / name)
    return strangers(batch, home, desk, names)


# ---- a new stage opens for the other films of its format
def opened(batch, home):
    """Whether other films may be drawn on this stage now: it has its board (or none can be made) and nobody is mending it at this moment."""
    return P.settled(home) and home.name not in batch.opening and not ((home / OPENING).is_file() and batch_parts.holder(batch, home))  # the mark of another run counts while that run still holds the setting: a mark left by a crash holds nobody up


def open_stage(batch, home):
    """A format's kept stage gets its board. With the switch "stage_first" two strangers then see its people and its place by themselves, and what they find
    wrong is mended once, before any other film is drawn on it: a fault in a shared figure is cured once instead of being copied into every film.
    Never a reason to lose a film: what fails here is written down and the stage is used as it is."""
    with batch.lock: lock = batch.opens.setdefault(home.name, threading.Lock())
    with lock:  # the first film's own thread and the early opening never do this twice
        if P.settled(home) and (home / OPENING).is_file() and not batch_parts.holder(batch, home) and home.name not in batch.opening:  # a stop cut its first mending off
            (home / OPENING).unlink(missing_ok=True)
            batch.note("faults.jsonl", film=home.name, fault="The first mending of this new stage was cut off by a stop, so it is used as it is. `shorts.py setting RUN FORMAT --mend` mends it by its list when no batch runs", trace="")
        if not (home / "stage.tsx").is_file() or P.settled(home) or batch.stop:
            return
        early = bool(batch.build["stage_first"]) and home.name in batch.fresh  # mended where it stands only when this sitting made it: a stage an earlier batch left without a board may already carry films
        with batch.lock: batch.opening.add(home.name)
        (home / OPENING).write_text(batch.root.name, encoding="utf-8")  # for another run that would draw on it meanwhile
        try:
            P.board(batch, home)
            if P.ready(home) and (early or "board_parade" in batch.build["readers"]):
                found = seen_parade(batch, home)
                if found and early and not batch.stop: mend(batch, home, first=True)
        except (J.Limit, J.Stop):
            raise
        except Exception as error:
            batch.note("faults.jsonl", film=home.name, fault=f"The new stage could not be mended before its other films began, so it is used as it is: {type(error).__name__} {str(error)[-400:]}", trace="")
        finally:
            (home / OPENING).unlink(missing_ok=True)
            with batch.lock: batch.opening.discard(home.name)


def kept_now(batch, home, folder, key):
    """A format's stage is kept from the drawing of its first film, and this sitting remembers that it made it."""
    import batch_library
    new = not (home / "stage.tsx").is_file()
    F.keep(home, folder, key); batch_library.keep(batch, folder)
    if new: batch.fresh.add(home.name)


def early(batch, home, folder, key):
    """A format's first film was watched for the first time and nothing in it is forbidden or lost: its stage is kept now and opened beside the film, which goes on
    to its mendings. The format's other films begin when the stage is open, not when this film had its last mending (26 Dec 2026: seven of ten films waited two hours)."""
    kept_now(batch, home, folder, key)
    def run():
        try:
            open_stage(batch, home)  # without a seat: the films that could take one are the ones waiting for this
        except Exception as error:  # a limit or a stop: said like any other, the films that wait see the stop
            batch.fault(None, error)
    side = threading.Thread(target=run, name="stage-" + home.name, daemon=True); batch.side.append(side); side.start()


def turn(batch, film, home, gate):
    """A film stands in line for the stage of its format. True: it holds the gate, so it builds the stage, or its board, itself. False: another film built it and it is open."""
    t, mine = time.time(), False
    while not batch.stop:
        if gate.acquire(timeout=.5):
            mine = True; break
        if opened(batch, home): break
    from batch_pace import waited
    waited(film, "the setting of its format", time.time() - t); return mine


# ---- mending
def remarks(batch, home):
    """What stands on the setting's list and on this run's, in full lines, without what was mended already."""
    rows = []
    for path in dict.fromkeys((home / "remarks.md", batch.dir / f"remarks-{home.name}.md")):
        if path.is_file(): rows += [x[2:].strip() for x in path.read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
    return list(dict.fromkeys(rows))


def names_of(vocab):
    """Everything a stored shot list may call by name: a mended board may have more, never less."""
    return {f"{kind}.{part}.{x}" for kind, q in (vocab.get("kinds") or {}).items() for part in ("poses", "gaits", "moods", "faces", "set", "points") for x in (q.get(part) or []) if isinstance(x, str)} | {f"kind {k}" for k in vocab.get("kinds") or {}} | {f"place {k}" for k in vocab.get("places") or {}}


def whole(home):
    """A mending that was cut off while it changed places left the old setting beside this one and no new number: the old files come back first."""
    old = home.with_name(f"{home.name}@v{version(home)}")
    for x in ("stage.tsx", "board.tsx", "board.json"):
        if (old / x).is_file() and (not (home / x).is_file() or (home / x).read_bytes() != (old / x).read_bytes()): shutil.copyfile(old / x, home / x)


def mend(batch, home, first=False):
    """A writer mends how this setting is drawn, by its list. The old one stays beside it for the films that were made on it.
    first: nobody draws on it yet (its format's other films still wait): it is mended where it stands, and keeps its number."""
    whole(home); rows = remarks(batch, home); core.check(rows, f"Nothing stands on the list of {home.name}"); core.check(P.ready(home), f"{home.name} has no board. First: --board")
    had = core.read(home / "board.json"); desk, name = batch.dir / f"mend-{home.name}", f"mend-{batch.root.name}-{home.name}"; trial = desk / "setting"
    look, memo = desk / "desk", desk / "mended.json"; before = core.read(memo) if memo.is_file() else {}
    if before.get("remarks") != rows:  # one that stopped on its way goes on from the writer's work
        before = {}; core.clear(desk); shutil.copytree(home, trial, ignore=MARKS)  # the mending happens on a copy: nothing a film uses is touched before it passed
        P.desk_of(batch, trial, look); shutil.copyfile(trial / "board.tsx", look / "board.tsx")
    listed = "\n".join(f"- {x}" for x in rows)
    try:
        if not before:
            _, names = P.parade(batch, trial, look, name)
            words, session = batch.jobs.run("setting mend", home.name, MEND.format(remarks=listed, names=", ".join(names)), folder=look, tools=P.TOOLS)
            before = dict(remarks=rows, session=session, answer=words); core.write_json(memo, before, replace=True)
        session, answer = before["session"], before["answer"]
        for turn in range(MENDED):
            try:
                for x in ("stage.tsx", "board.tsx"): shutil.copyfile(look / x, trial / x)
                vocab, names = P.parade(batch, trial, look, name); gone = names_of(had) - names_of(vocab)
                core.check(not gone, "These are gone from the board, and finished films call them by name: " + ", ".join(sorted(gone)[:12]))
                example(batch, trial, name)
            except (J.Fault, ValueError) as error:
                if isinstance(error, (J.Limit, J.Stop)) or turn == MENDED - 1: raise
                batch.jobs.run("setting repair", home.name, f"It does not work yet. Mend stage.tsx or board.tsx (no other file) and answer with one line.\n\n{error}", folder=look, tools=P.TOOLS, resume=session); continue
            if turn == MENDED - 1: break
            words, _ = batch.jobs.run("setting look", home.name, AGAIN.format(names=", ".join(names), remarks=listed), folder=look, tools=P.TOOLS, resume=session)
            if words.strip().upper().startswith("DONE"): break
    finally:
        F.studio.drop(F.studio.RUNTIME / "v3-local" / name)
    core.write_json(trial / "board.json", vocab, replace=True); return kept(batch, home, trial, rows, answer, look, names, first)


def example(batch, home, name):
    """The finished film this setting came from must still be built with it."""
    build = name + "-example"
    try:
        cues = core.read(home / "cues.json") if (home / "cues.json").is_file() else dict(bed="none", cues=[])
        folder = F.stage(batch.root / "brief.json", P.KEY, build, 90, (home / "example.tsx").read_text(encoding="utf-8-sig"), cues, None, {"stage.tsx": home / "stage.tsx"})  # its first three seconds are enough: they use the stage's people and place
        F.draw(folder, P.KEY, [0, 45, 89], home.parent, "instagram", most=3)
    finally:
        F.studio.drop(F.studio.RUNTIME / "v3-local" / build)


def kept(batch, home, trial, rows, answer, look, names, first=False):
    """The mended setting takes the place, the old one stands beside it under its number. Its list starts anew, and says what was done."""
    from ledger import running
    if first:  # no film was drawn on it yet, and this batch holds every other film of the format back until this is done
        later = [x for x in remarks(batch, home) if x not in rows]  # what the first film's own viewers said while this was being mended is not lost
        for x in ("stage.tsx", "board.tsx", "board.json"): shutil.copyfile(trial / x, home / x)
        W.list_of(batch, home).write_text(f"# What viewers said about how these people and this place are drawn\n\nMended once before any other film was drawn on it, on {datetime.now():%d %b %Y}, from what two strangers saw:\n" + "".join(f"\n  * {x}" for x in rows) + f"\n\nWhat the one who mended it answered:\n\n{answer.strip()}\n\nSaid since then:\n\n" + "".join(f"- {x}\n" for x in later), encoding="utf-8", newline="")  # a test run keeps its list in the run
        if W.list_of(batch, home) != batch.dir / f"remarks-{home.name}.md": (batch.dir / f"remarks-{home.name}.md").unlink(missing_ok=True)
        return dict(state="SETTING MENDED", format=home.name, version=version(home), remarks=len(rows), pictures=[str(look / x) for x in names])
    busy = running(); core.check(not busy, f"A batch was started in the meantime ({', '.join(busy)}). The mended setting is ready and waits: start the same command again when the batch has ended, nothing is written anew")
    n = version(home); old = home.with_name(f"{home.name}@v{n}")
    if not old.exists():  # whole or not there: a copy that was cut off never counts as the old setting
        part = old.with_name(old.name + ".part"); core.clear(part); shutil.copytree(home, part, ignore=MARKS); part.rename(old)
    for x in ("stage.tsx", "board.tsx", "board.json"): shutil.copyfile(trial / x, home / x)
    core.write_json(home / "version.json", dict(version=n + 1, mended=datetime.now().isoformat(timespec="minutes"), by=batch.root.name), replace=True)
    (home / "remarks.md").write_text(f"# What viewers said about how these people and this place are drawn\n\nVersion {n + 1} was made from these, on {datetime.now():%d %b %Y}:\n" + "".join(f"\n  * {x}" for x in rows) + f"\n\nWhat the one who mended it answered:\n\n{answer.strip()}\n\nSaid since then:\n\n", encoding="utf-8", newline="")
    (batch.dir / f"remarks-{home.name}.md").unlink(missing_ok=True)
    return dict(state="SETTING MENDED", format=home.name, version=n + 1, old=str(old), remarks=len(rows), pictures=[str(look / x) for x in names])
