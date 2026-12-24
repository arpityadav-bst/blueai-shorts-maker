"""Films on the shot list player. A format whose stage has a board is not coded film by film: a writer sends a short shot list,
shots.py checks it, studio-kit/src/player.tsx draws it and frames it.

Here: the board of a format (made once from its stage, tested with a parade that shows everything on it), and one film from its shot list."""
import json, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
import core, studio, shots as S, batch_film as F, batch_jobs as J, batch_round
from batch_jobs import Fault

HOME = Path(__file__).resolve().parents[1]
TOOLS = "Read,Write,Edit,Glob,Grep"
KEY = "parade"
EXAMPLE = 14000  # bytes: a longer shot list is not used as the example
SCENE = ('import { play } from "./player";\nimport { BOARD } from "./board";\nimport data from "./play.json";\nimport voice from "./voice.json";\n\n'
         "const film = play(BOARD, data as any, voice as any);\nexport default film.Scene;\nexport const camAt = film.camAt, spots = film.spots;\n")
EMPTY = dict(frames=1, window=[0, 0, 1, 1], things={}, tracks={}, cams=[dict(a=0, b=1, see=[dict(p=[0, 1, 0], w=2, h=2)], dir=[0, .25, 1], room=1, move="hold", glide=0)], fx=[])

BOARD = """A stage for short 3D cartoon videos is ready in this folder: stage.tsx. Films on it were coded one by one. From now on they are played from a short shot list by player.tsx, and for that the stage needs a board.

Read in this order: BOARD.md (what a board is and its rules), player.tsx (the types Board, Kind, Who, Move at the top are the contract), stage.tsx, EXAMPLE.tsx (a finished film on this stage: see how its parts are really used), PARTS.md (the brand's other parts; read the .tsx files of the ones you use).

Then write board.tsx in this folder. Change no other file. Answer with one line."""

BOARD_BROKEN = """The board does not work yet. Fix board.tsx (no other file) and answer with one line.

{error}"""

BOARD_LOOK = """A test film was drawn from your board. PARADE.md says what each stretch of frames should show. The files {names} show frames of it, each with its frame number and second.

Check every kind, pose, mood and gait against its own note, as someone who must stage stories with nothing but those notes: is each thing whole and the size its box says, standing on the ground, facing the viewer when it should, and does each pose read as its name at one glance and differ from the others? A pose that looks like standing still, a hand through the body, a thing sunk in the ground or floating, a missing part: fix it in board.tsx. Make notes truer where the picture and the note disagree. Never change stage.tsx.

If nothing must change, answer exactly DONE and change nothing."""

SHOTS = """Stage ONE short vertical video for {platform} as a shot list. A player draws it in bright 3D cartoon. Where a beat has a line, a narrator reads it and its caption is added by itself; a film without lines lives from its pictures, sounds and music alone. You write no code and no captions.

HOW A SHOT LIST WORKS
{rules}

WHAT THIS STAGE HAS (ready and tested)
{stage}

THE SCRIPT. For each beat: "seconds" is its length, "say" the narrator's line (empty = nobody speaks), "show" what must be SEEN, "word_at" the second inside the beat at which the narrator starts.
{script}

The brand name sits on: {name_on}
The thing that carries it must read {brand} together with the word for what it is.
{photos}{example}
Stage every beat so that what its "show" says really happens in the picture: who is where, what they do, what it does to the things around them. Where the script names something this stage does not have, use the nearest thing it has, or build it from blocks. Decide what is open yourself."""

SHOTS_BAD = """The shot list cannot be played as written:

{errors}

Send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""

SHOTS_MEASURED = """The film was drawn and measured. These things are in the picture but not wholly in its free part: cut by the edge of the picture, under the app's buttons, or under the captions, which fill the top quarter:

{faults}

Words on a thing must be whole whenever any of it is in the picture. For each: put the thing in the "see" of the shot that shows it, or move it or the camera so that it is fully in or fully out of the picture.

Send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""

SHOTS_LOOK = """Your shot list was drawn. The files {names} in this folder show its frames, each with its frame number and second; the red shade is where the app's own buttons and text cover the picture. Read them all.

Check every beat of the script against these frames as a good animation supervisor: does each action of "show" really happen in the picture, with its cause and its result? Does anything hide what matters, stand inside another thing, float, face the wrong way, or stay too small to read? Can the brand name be read whole where it is shown? Is the surprise beat still until the word?
{camera}
Then look again as its film director: which three shots are the weakest as PICTURES? Flat from the front, everything at one distance, a face too small to read, a hit without weight, a pose that is only standing, an empty half. Make those three better: another side or height of the camera, closer, another lens, something near in front, a stronger pose, light and music that turn with the story. What was MEASURED is advice: you are the director, follow it where the film gains.

If all of it is right and strong, answer {{"done": true}}.

Send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""

SHOTS_REDO = """A person who knew nothing about this video watched the finished film and said this:

{fix}

What they saw and said:
{seen}

Something broken is always mended. Everything else is advice, and advice is followed unless you have a better reason: what was not understood gets clearer, what was dull gets livelier, what looked wrong gets right. A remark that starts with "Said again by another viewer" came from two strangers or came back after a mending: a patch will not do, that moment goes or is shown in another way. The spoken lines are recorded and stay as they are. Send only beats that stand behind a remark: a beat nobody stumbled over stays exactly as it is.

Send only what changes, as {{"things": {{...}}, "beats": [...], "answered": [{{"remark": "in a few words", "answer": "what you did about it, or why you left it"}}]}}, with an answer for EVERY remark: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""


SHOTS_CHANGE = """The film you staged is finished. The person it was made for watched it and wants this changed:

{note}

This is no stranger's opinion: it is what the film is made for, so do it, and do what the note is after, not only its words. When it says a moment is dull, unclear or too long, find out why and make that moment good. Keep what already works. The spoken lines are recorded and stay as they are.

A beat WITHOUT spoken words may last as long as you want: send "seconds" for it, for example {{"seconds": {{"5": 3.4}}}}. Write the steps of that beat for its new length.
Show nothing about the place or product that is not in this list:
{facts}

Send only what changes, as {{"things": {{...}}, "beats": [...], "seconds": {{...}}}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""


def ready(home):
    return (home / "board.json").is_file()


def settled(home):
    return ready(home) or (home / "board.failed").is_file()


def world(brand, home):
    """What a story of this format can be shot with: the board's own list when the format has one."""
    return S.words(core.read(home / "board.json"), story=True) if ready(home) else F.world(brand, home)


def node(folder, name, text, timeout=300):
    """Run a small script against a build, outside any browser."""
    (folder / "src" / (name + ".ts")).write_text(text, encoding="utf-8")
    code, out = F.run(folder, "node", studio.RUNTIME / "node_modules/esbuild/bin/esbuild", f"src/{name}.ts", "--bundle", "--platform=node", "--format=esm",
                      f"--outfile={name}.mjs", "--jsx=automatic", "--log-level=error", "--banner:js=import{createRequire}from'module';const require=createRequire(import.meta.url);")
    if code:
        raise Fault(f"{name} could not be bundled:\n" + out[-900:])
    code, out = F.run(folder, "node", f"{name}.mjs", timeout=timeout)
    if code:
        raise Fault(f"{name} failed:\n" + out[-900:])
    return out


def sound(vocab):
    """What a board must have before any story can use it."""
    bad = []
    kinds = vocab.get("kinds") or {}
    acting = [q for q in kinds.values() if q["actor"]]  # a film of things only (food, objects, a product) has nobody who acts, and gets its shot list too
    if acting and not any(q["face"] and q["poses"] and q["gaits"] for q in acting):
        bad.append("No kind is a full actor: at least one needs face, poses and gaits")
    if sum(q["brand"] for q in kinds.values()) != 1:
        bad.append("Exactly one kind carries the brand name (brand: true)")
    if len(vocab.get("places") or {}) < 2:
        bad.append("Name at least two places")
    for n, q in kinds.items():
        if len(str(q["note"])) < 12 or not all(isinstance(x, (int, float)) and x > 0 for x in q["box"][:2]):
            bad.append(f"Kind {n}: it needs a note a stranger can stage with, and a box [width, height] above 0")
    return bad


def desk_of(B, home, desk):
    files, _, _ = F.parts_of(B.brief["brand"])
    desk.mkdir(parents=True)
    for name, path in files.items():
        shutil.copyfile(path, desk / name)
    shutil.copyfile(home / "stage.tsx", desk / "stage.tsx"); shutil.copyfile(home / "example.tsx", desk / "EXAMPLE.tsx")
    shutil.copyfile(HOME / "references/board.md", desk / "BOARD.md")
    (desk / "PARTS.md").write_text("\n".join(["# Ready parts. Import them from the file named.", "", *F.listing({**files, "stage.tsx": home / "stage.tsx"})]), encoding="utf-8")


def parade(B, home, desk, name):
    """Build the board, read what it offers, and draw the test film that shows all of it. Returns the vocabulary and the sheets."""
    if not (desk / "board.tsx").is_file() or "BOARD" not in (desk / "board.tsx").read_text(encoding="utf-8-sig"):
        raise Fault("board.tsx was not written, or it has no export named BOARD")
    if (desk / "stage.tsx").read_bytes() != (home / "stage.tsx").read_bytes():
        shutil.copyfile(home / "stage.tsx", desk / "stage.tsx")
        raise Fault("stage.tsx was put back as it was: it may not be changed. Do what you need in board.tsx")
    core.write_json(desk / "play.json", EMPTY, replace=True)
    more = {"stage.tsx": home / "stage.tsx", "board.tsx": desk / "board.tsx", "play.json": desk / "play.json"}
    folder = F.stage(B.root / "brief.json", KEY, name, 1, SCENE, dict(bed="none", cues=[]), None, more)
    vocab = json.loads(node(folder, "describe", 'import { BOARD } from "./board"\nimport { describe } from "./player"\nconsole.log(JSON.stringify(describe(BOARD)))\n').strip().splitlines()[-1])
    if sound(vocab):
        raise Fault("The board is not complete:\n- " + "\n- ".join(sound(vocab)))
    shots, script, legend, look = S.parade(vocab)
    try:
        got = S.build(shots, script, vocab, "instagram", B.brief["brand"], checks=False)
    except S.Bad as error:
        raise Fault("The test film could not be made from this board:\n" + str(error))
    core.write_json(desk / "play.json", got["play"], replace=True)
    folder = F.stage(B.root / "brief.json", KEY, name, script["frames"], SCENE, dict(bed="none", cues=[]), None, more)
    faults = F.measure(folder, KEY, script["frames"], "instagram")
    if faults and "NaN" in faults:
        raise Fault("A pose, a point, a box or a draw of the board gives something that is not a number. The player then cannot place the camera:\n" + faults[:900])
    if faults and "Under the app's buttons" in faults:  # framing is the player's own work, no board can cause or cure it
        raise RuntimeError("The player framed the test film wrongly: " + faults[:600])
    if faults:
        raise Fault("The test film breaks while it is played. A pose, a point or a draw of the board fails or gives no numbers:\n" + faults)
    cut = script["beats"][0]["last_frame"] + 1  # every pose of the first actor is looked at, the rest of the film in even steps, 72 frames in all
    head, rest = [f for f in look if f < cut][:48], [f for f in look if f >= cut]
    room = 72 - len(head)
    if len(rest) > room:
        rest = sorted({rest[round(i * (len(rest) - 1) / (room - 1))] for i in range(room)})
    names = F.draw(folder, KEY, head + rest, desk, "instagram", most=72)
    (desk / "PARADE.md").write_text("# What the test film shows\n\n" + "\n".join("- " + x for x in legend) + "\n", encoding="utf-8")
    return vocab, names


def board(B, home):
    """Once per format: its stage gets a board, tested by a parade. A format whose board cannot be made stays on the coded way."""
    if settled(home) or B.stop:
        return
    desk, name = B.dir / ("board-" + home.name), f"board-{B.root.name}-{home.name}"
    try:
        if (desk / "session.txt").is_file() and (desk / "board.tsx").is_file():  # started again: the board that was written is tested, not written again
            session = (desk / "session.txt").read_text(encoding="utf-8").strip()
        else:
            shutil.rmtree(desk, ignore_errors=True); desk_of(B, home, desk)
            _, session = B.jobs.run("board", home.name, BOARD, folder=desk, tools=TOOLS)
            (desk / "session.txt").write_text(str(session), encoding="utf-8")
        looks, vocab = 0, None
        for last in (False,) * 6 + (True,):
            try:
                vocab, names = parade(B, home, desk, name)
            except Fault as error:
                if last:
                    raise
                vocab = None
                B.jobs.run("board repair", home.name, BOARD_BROKEN.format(error=error), folder=desk, tools=TOOLS, resume=session); continue
            if looks == 2 or last:
                break
            looks += 1
            words, _ = B.jobs.run("board look", home.name, BOARD_LOOK.format(names=", ".join(names)), folder=desk, tools=TOOLS, resume=session)
            if words.strip().upper().startswith("DONE"):
                break
        if not vocab:
            raise Fault("The board did not build")
        if not ready(home):  # another run may have kept one in the meantime
            shutil.copyfile(desk / "board.tsx", home / "board.tsx")
            core.write_json(home / "board.tmp", vocab, replace=True); (home / "board.tmp").replace(home / "board.json")  # last: this file says the board is ready
    except J.Limit:
        raise
    except (J.Killed, subprocess.TimeoutExpired) as error:  # the machine's fault, not the board's: the next film of the format tries again
        B.note("faults.jsonl", film=home.name, fault="The board is tried again with the next film: " + str(error)[:300], trace="")
    except Exception as error:
        (home / "board.failed").write_text(f"{type(error).__name__} {error}"[:2000] + "\n\nDelete this file to let the next batch try again.\n", encoding="utf-8")
        B.note("faults.jsonl", film=home.name, fault=("No board could be made for this format, so its films are coded one by one: " + str(error))[:1500], trace="")
    finally:
        shutil.rmtree(studio.RUNTIME / "v3-local" / name, ignore_errors=True)


def asked(B, role, key, prompt, desk, session=None, tools=""):
    """One JSON object from the shot writer, in its own session so that later notes reach the same writer."""
    words, session = B.jobs.run(role, key, prompt + "\n\nAnswer with one JSON object and nothing else.", folder=desk, tools=tools, resume=session)
    for again in (True, False):
        try:
            return J.parse(words), session
        except ValueError:
            if not again:
                raise Fault(f"{role}: no usable shot list")
            words, session = B.jobs.run(role + " again", key, "That was not one JSON object. Send your whole answer again as one JSON object and nothing else.", folder=desk, tools=tools, resume=session)


class Player:
    """One film from its shot list."""

    def __init__(self, B, film, home, desk, script):
        self.B, self.film, self.home, self.desk, self.script = B, film, home, desk, script
        self.key, self.card, self.vocab, self.got, self.shots, self.good = film["slot"], B.cards[film["slot"]], core.read(home / "board.json"), None, None, None
        self.photos = B.photos[self.card["platform"]]

    def take(self, data):
        """Check the shot list. What cannot be played goes back to its writer with the reasons, three times at most."""
        for last in (False, False, False, True):
            data = S.merged(self.shots, data) if self.shots else data  # a correction holds only what changes
            try:
                self.got = S.build(data, self.script, self.vocab, self.card["platform"], self.B.brief["brand"], photos=self.photos)
                self.shots = data; self.good = (data, self.got)
                break
            except S.Bad as error:
                if last and self.good:  # a correction that cannot be made leaves the list that already played
                    self.shots, self.got = self.good; return
                if last:
                    raise Fault("The shot list could not be played after three corrections:\n" + str(error))
                self.shots = data if isinstance(data.get("things"), dict) and isinstance(data.get("beats"), list) else self.shots
                data, self.film["session"] = asked(self.B, "shots repair", self.key, SHOTS_BAD.format(errors=error), self.desk, self.film["session"])
        core.write_json(self.desk / "shots.json", data, replace=True); core.write_json(self.desk / "play.json", self.got["play"], replace=True)
        core.write_json(self.desk / "cues.json", self.got["cues"], replace=True)
        self.got["cues"] = F.cues_of(self.desk, self.script["frames"] / S.FPS)  # the same cap on sound effects as for a coded film

    def start(self):
        film, desk = self.film, self.desk
        if film.get("way") == "player" and film.get("session") and (desk / "shots.json").is_file():  # started again after a stop
            return self.take(core.read(desk / "shots.json"))
        shutil.rmtree(desk, ignore_errors=True); desk.mkdir(parents=True)
        beats = [dict(n=b["n"], seconds=round((b["last_frame"] - b["first_frame"] + 1) / S.FPS, 2), say=b["say"], show=b["show"], feel=b["feel"],
                      **({"word_at": round((b["voice_starts_frame"] - b["first_frame"]) / S.FPS, 2)} if "voice_starts_frame" in b else {})) for b in self.script["beats"]]
        example = self.home / "shots-example.json"
        shown = ("\nA SHOT LIST THAT PASSED ON THIS STAGE, for another story. Copy how it is staged and framed, never what happens in it:\n" + example.read_text(encoding="utf-8") + "\n") if example.is_file() and example.stat().st_size < EXAMPLE else ""
        prompt = SHOTS.format(platform=self.card["platform"], rules=(HOME / "references/shots.md").read_text(encoding="utf-8"), stage=S.words(self.vocab),
                              script=json.dumps(beats, ensure_ascii=False, indent=1), name_on=self.script.get("brand_name_on") or "a sign in the set", brand=self.script["brand"], example=shown,
                              photos=(("\nREAL PICTURES you may put on a block of a new thing (see \"photo\" in the rules), by id, with what each shows and its width divided by its height:\n"
                                      + "\n".join(f"- {k} ({p['ratio']:g}): {p['shows']}" for k, p in self.photos.items()) + "\n") if self.photos else "")
                                      + (f"\n{self.script['after_your_last_frame']}.\n" if self.script.get("after_your_last_frame") else "")
                                      + ("\nA stranger who was told this script still stumbled here. Solve it in the picture wherever you can (sooner, bigger, longer, plainer):\n- " + "\n- ".join(str(x)[:300] for x in self.script["strangers_stumbled_here"]) + "\n" if self.script.get("strangers_stumbled_here") else "") + batch_round.often(self.B, "film"))
        film["session"] = None
        data, film["session"] = asked(self.B, "shots", self.key, prompt, desk)
        film["way"] = "player"; self.take(data); self.B.save()

    def built(self):
        """Build and measure. What is cut, under the buttons or under the captions goes back to the writer, twice at most."""
        B, film, desk, frames = self.B, self.film, self.desk, self.script["frames"]
        more = {"stage.tsx": self.home / "stage.tsx", "board.tsx": self.home / "board.tsx", "play.json": desk / "play.json"}
        for last in (False, False, True):
            folder = F.stage(B.root / "brief.json", self.key, f"batch-{B.root.name}-{film['slot']}-t{film['tries']}", frames, SCENE, self.got["cues"], desk.parent / "voice.wav", more, {k: p["row"] for k, p in self.photos.items()})
            self.camera = list(self.got.get("tips") or []); faults = F.measure(folder, self.key, frames, self.card["platform"], [S.CAPTIONS], self.camera)
            if faults and "Under the app's buttons" not in faults:
                raise Fault("The player could not play this shot list: " + faults)
            if not faults or last:  # what is still cut after two corrections is for the viewer
                return folder
            data, film["session"] = asked(B, "shots repair", self.key, SHOTS_MEASURED.format(faults=S.measured(faults, self.script)), desk, film["session"])
            if {"beats", "things"} & set(data):
                self.take(data)

    def look(self, rounds):
        """Draw the frames that matter and let the writer correct what it sees. Returns the build that goes to render."""
        for n in range(rounds + 1):
            folder = self.built()
            if n == rounds:
                break
            names = F.draw(folder, self.key, self.got["look"], self.desk, self.card["platform"]); frames = self.script["frames"]
            odd = batch_round.eyes(self.B, self.film, folder, frames, self.film["beats"])
            data, self.film["session"] = asked(self.B, "shots look", self.key, SHOTS_LOOK.format(names=", ".join(names), camera=(("\nMEASURED: " + " ".join(self.camera) + "\n") if self.camera else "") + batch_round.kept(self.B, self.film, folder, self.got["look"], frames) + batch_round.stood_out(odd)), self.desk, self.film["session"], tools="Read")
            if data.get("done") or not ({"beats", "things"} & set(data)):
                break
            self.take(data)
        return folder

    def redo(self, fix, recap):
        data, self.film["session"] = asked(self.B, "shots redo", self.key, SHOTS_REDO.format(fix=fix, seen=recap[:batch_round.LONG]), self.desk, self.film["session"])
        said = data.pop("answered", None)
        if {"beats", "things"} & set(data):
            self.take(data)
        return said

    def change(self, note):
        """What the person who ordered the film asked for. Returns the new lengths of silent beats, {number: seconds}."""
        asked_ = SHOTS_CHANGE.format(note=note, facts="\n".join("- " + str(f["statement"]) for f in self.B.brief["facts"].values()))
        for last in (False, True):
            data, self.film["session"] = asked(self.B, "shots change", self.key, asked_, self.desk, self.film["session"])
            longer = {int(k): float(v) for k, v in (data.get("seconds") or {}).items() if str(k).isdigit() and isinstance(v, (int, float)) and v > 0} if isinstance(data.get("seconds"), dict) else {}
            if {"beats", "things"} & set(data):
                self.take(data)
            if longer or {"beats", "things"} & set(data):
                return longer
            asked_ = "Nothing in your answer changes the film, and the person is waiting for the change. Send the beats that must change, in the same shape."
        raise Fault("The shot writer changed nothing, asked twice")

    def keep(self):
        """The first shot list that made a film a stranger followed becomes the example for the next writers."""
        example = self.home / "shots-example.json"
        if not example.is_file() and (self.desk / "shots.json").stat().st_size < EXAMPLE:  # one short enough to be read by every later writer
            core.write_json(example, core.read(self.desk / "shots.json"), replace=True)
