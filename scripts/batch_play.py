"""Films on the shot list player. A format whose stage has a board is not coded film by film: a writer sends a short shot list,
shots.py checks it, studio-kit/src/player.tsx draws it and frames it.

Here: the board of a format (made once from its stage, tested with a parade that shows everything on it), and one film from its shot list."""
import json, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
import core, studio, shots as S, batch_film as F, batch_jobs as J, batch_ledger as L, batch_sight, batch_remarks as M, batch_round, batch_upstream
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

SHOTS = """Stage ONE short vertical video for {platform} as a shot list. A player draws it in bright 3D cartoon{look}. Where a beat has a line, a narrator reads it and its caption is added by itself; a film without lines lives from its pictures, sounds and music alone. You write no code and no captions.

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

HANDED = """A short video was staged by somebody else and is finished. From here on it is yours. First comes everything that its writer was given, then the shot list as it stands now. That work is done: do not stage it anew. THE JOB at the end is yours, and it changes only what it names.

----- WHAT ITS WRITER WAS GIVEN
{whole}

----- THE SHOT LIST AS IT STANDS
{shots}

----- THE JOB
"""

SHOTS_BAD = """The shot list cannot be played as written:

{errors}

Send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""

SHOTS_MEASURED = """The film was drawn and measured. These things are in the picture but not wholly in its free part: cut by the edge of the picture, under the app's buttons, or under the captions, which fill the top quarter:

{faults}

Words on a thing should be whole whenever any of it is in the picture, and the brand's name must be. For each: put the thing in the "see" of the shot that shows it, or move it or the camera so that it is fully in or fully out of the picture.

Send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""

SHOTS_BROKEN = """The player could not play your shot list. It is a fault in the list, not in the story: a thing or a person named but never given, a number where a name belongs, a shot that asks for something the stage does not have. This is what the player said:

{error}

Correct the list so that it plays. The story, the words and the times stay as they are.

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
Show nothing untrue about the place or product. What is known to be true:
{facts}

Send only what changes, as {{"things": {{...}}, "beats": [...], "seconds": {{...}}}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""


SHOTS_LENGTH = """Strangers watched the film you staged, and they stumbled over the length of beats without spoken words:

{fix}

Such a beat may last as long as its picture needs. What was dull or slow gets clearly shorter, often by a third, or something worth watching happens in it; what was over too fast gets more time. When the same beat is called dull and something in it is called too fast, the beat gets shorter and that one thing gets more of it. Send "seconds" for beat {beats} and for no other, for example {{"seconds": {{"5": 3.4}}}}, and write the steps of that beat for its new length. The beats with a voice keep theirs.

Send only what changes, as {{"things": {{...}}, "beats": [...], "seconds": {{...}}}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is. When the length is right and the cause is another one, send {{"seconds": {{}}}}."""
SHOTS_NARROW = """Your changes were drawn. The files {names} in this folder show only the beats that changed, each frame with its number and second; the red shade is where the app's own buttons and text cover the picture. Read them all.

You changed beat {beats}, because viewers said this:
{fix}
{other}
Check three things and nothing else: does each change really do what its remark asked, seen with the eyes of somebody who does not know the story? Did anything break on the way: something hidden, cut, floating, facing the wrong way, too small? Did something that had worked change by accident? This is no time for new ideas.

If all of it is right, answer {{"done": true}}.

Else send only what changes, as {{"things": {{...}}, "beats": [...]}}: each beat you change in full (it replaces the beat of that number), and only the things you add or change (null removes one). What you leave out stays as it is."""
ELSEWHERE = """
The remarks are numbered. Give each answer its number as "n". When a remark cannot be mended in the pictures because its cause sits elsewhere, leave the pictures alone and name it in that answer as "cause": "caption" (words that are only written), "length" (a silent beat is too long or too short), "join" (the real clip at the end) or "figures" (how a person or the place or product itself is drawn)."""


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


def listed(B, home, name):
    """What the board of a finished folder offers, read from its code: the build proves on the way that the folder works."""
    play = home / "play.json"; core.write_json(play, EMPTY, replace=True)
    try:
        folder = F.stage(B.root / "brief.json", KEY, name, 1, SCENE, dict(bed="none", cues=[]), None, {"stage.tsx": home / "stage.tsx", "board.tsx": home / "board.tsx", "play.json": play})
    finally:
        play.unlink(missing_ok=True)
    return described(folder)


def described(folder):
    vocab = json.loads(node(folder, "describe", 'import { BOARD } from "./board"\nimport { describe } from "./player"\nconsole.log(JSON.stringify(describe(BOARD)))\n').strip().splitlines()[-1])
    if sound(vocab):
        raise Fault("The board is not complete:\n- " + "\n- ".join(sound(vocab)))
    return vocab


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
    vocab = described(folder)
    shots, script, legend, look = S.parade(vocab)
    try:
        got = S.build(shots, script, vocab, "instagram", B.brief["brand"], checks=False)
    except S.Bad as error:
        raise Fault("The test film could not be made from this board:\n" + str(error))
    core.write_json(desk / "play.json", dict(got["play"], **({"life": 1} if vocab.get("life") else {})), replace=True)  # a board with life shows it
    folder = F.stage(B.root / "brief.json", KEY, name, script["frames"], SCENE, dict(bed="none", cues=[]), None, more)
    faults = F.measure(folder, KEY, script["frames"], "instagram")
    if faults and "NaN" in faults:
        raise Fault("A pose, a point, a box or a draw of the board gives something that is not a number. The player then cannot place the camera:\n" + faults[:900])
    if faults and "Under the app's buttons" in faults:  # framing is the player's own work, no board can cause or cure it
        raise Framing("The player framed the test film wrongly: " + faults[:600])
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
    if settled(home) or B.stop or home.name in B.unframed:
        return
    desk, name = B.dir / ("board-" + home.name), f"board-{B.root.name}-{home.name}"
    try:
        if (desk / "session.txt").is_file() and (desk / "board.tsx").is_file():  # started again: the board that was written is tested, not written again
            session = (desk / "session.txt").read_text(encoding="utf-8").strip()
        else:
            core.clear(desk); desk_of(B, home, desk)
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
    except Framing as error:
        B.unframed.add(home.name)  # tried once in a batch, not once for every film. The next batch tries the board that lies in its folder again
        B.note("faults.jsonl", film=home.name, fault=("This batch codes the films of this format one by one, the format keeps its chance of a board: " + str(error))[:1500], trace="")
    except Exception as error:
        (home / "board.failed").write_text(f"{type(error).__name__} {error}"[:2000] + "\n\nDelete this file to let the next batch try again.\n", encoding="utf-8")
        B.note("faults.jsonl", film=home.name, fault=("No board could be made for this format, so its films are coded one by one: " + str(error))[:1500], trace="")
    finally:
        studio.drop(studio.RUNTIME / "v3-local" / name)


def asked(B, role, key, prompt, desk, session=None, tools="", fixed=None, form=True):
    """One JSON object from the shot writer, in its own session so that later notes reach the same writer."""
    words, session = B.jobs.run(role, key, prompt + ("\n\nAnswer with one JSON object and nothing else." if form else ""), folder=desk, tools=tools, resume=session, **({"fixed": fixed} if fixed else {}))
    for again in (True, False):
        try:
            return J.parse(words), session
        except ValueError:
            if not again:
                raise Fault(f"{role}: no usable shot list")
            words, session = B.jobs.run(role + " again", key, "That was not one JSON object. Send your whole answer again as one JSON object and nothing else.", folder=desk, tools=tools, resume=session, **({"fixed": fixed} if fixed else {}))


class Framing(RuntimeError):
    """The player itself framed the test film wrongly. No board causes or cures it, so it never costs a format its board."""


def dress(film, desk, build):
    """How alive and in which light a film is drawn: as it was made, whatever changed since. Only a film nobody has drawn yet takes what its run switches on.
    A play.json from before these two were written holds neither: that film was drawn without life and in the look of its stage."""
    if not isinstance(film.get("dress"), dict):
        old = desk / "play.json"
        film["dress"] = {k: core.read(old).get(k, core.SWITCHES[k]) if old.is_file() else build[k] for k in ("life", "look3d")}
        if (core.read(old) if old.is_file() else build).get("light") and not film["dress"]["look3d"]: film["dress"]["light"] = True  # shade and shine laid over the picture (studio-kit/src/light.tsx), never over a look
    return film["dress"]


def examples(home):
    return [home / f"shots-example{n}.json" for n in ("", "-2", "-3", "-4")]


def newer(shots):
    """Whether a list uses a word of references/shots-life.md."""
    return any("still" in x or x.get("move") == "pull" for b in shots["beats"] for x in [*(b.get("cam") or []), *(b.get("do") or [])] if isinstance(x, dict))


def opening(shots):
    """How a film begins: what its first shot sees and from where, and who is there in which pose. Two lists with the same opening teach the same."""
    first = min(shots["beats"], key=lambda b: b["n"]); cam = (first.get("cam") or [{}])[0]; is_ = lambda n: (shots["things"].get(str(n).partition(".")[0]) or {}).get("is", "new")
    sees = sorted({is_(x) + ("." + x.partition(".")[2] if "." in x else "") if isinstance(x, str) else "place" for x in cam.get("see") or []}); people = sorted({(is_(s["who"]), s["pose"]) for s in first.get("do") or [] if s.get("who") and s.get("pose") and s.get("t", 0) == 0})
    return json.dumps([sees, cam.get("from", "front"), people])


class Player:
    """One film from its shot list."""

    def __init__(self, B, film, home, desk, script):
        self.B, self.film, self.home, self.desk, self.script = B, film, home, desk, script
        self.key, self.card, self.vocab, self.got, self.shots, self.good = film["slot"], B.cards[film["slot"]], core.read(home / "board.json"), None, None, None
        self.photos = B.photos[self.card["platform"]]
        self.dress = dress(film, desk, B.build)

    def take(self, data):
        """Check the shot list. What cannot be played goes back to its writer with the reasons, three times at most."""
        for last in (False, False, False, True):
            data = S.merged(self.shots, data) if self.shots else data  # a correction holds only what changes
            try:
                self.got = S.build(data, self.script, self.vocab, self.card["platform"], self.B.brief["brand"], photos=self.photos, life=self.dress["life"])
                self.shots = data; self.good = (data, self.got)
                break
            except S.Bad as error:
                if last and self.good:  # a correction that cannot be made leaves the list that already played
                    self.shots, self.got = self.good; self.put_back = str(error); return  # put_back: read by the ledger of remarks alone (batch_ledger.py)
                if last:
                    raise Fault("The shot list could not be played after three corrections:\n" + str(error))
                self.shots = data if isinstance(data.get("things"), dict) and isinstance(data.get("beats"), list) else self.shots
                data = self.ask("shots repair", SHOTS_BAD.format(errors=error))
        core.write_json(self.desk / "shots.json", data, replace=True); core.write_json(self.desk / "play.json", dict(self.got["play"], **self.dress), replace=True)
        core.write_json(self.desk / "cues.json", self.got["cues"], replace=True)
        self.got["cues"] = F.cues_of(self.desk, self.script["frames"] / S.FPS)  # the same cap on sound effects as for a coded film

    def start(self):
        film, desk = self.film, self.desk
        if film.get("way") == "player" and (desk / "shots.json").is_file():  # started again after a stop, or finished and looked at anew: the list that exists is kept
            return L.resumed(self, self.take(core.read(desk / "shots.json")))  # "remark_ledger": a mending the batch died in the middle of is written down now. Nothing without it
        core.clear(desk); desk.mkdir(parents=True); film["session"] = None
        data = self.ask("shots", self.whole())
        film["way"] = "player"; self.take(data); self.B.save()

    def ask(self, role, prompt, tools=""):
        """One turn of this film's writer. One who has not seen the film yet is first given all that the writer who staged it was given, and the list as it stands."""
        if not self.film.get("session") and role != "shots":
            prompt = HANDED.format(whole=self.whole(), shots=json.dumps(self.shots or core.read(self.desk / "shots.json"), ensure_ascii=False)) + prompt
        data, self.film["session"] = asked(self.B, role, self.key, prompt, self.desk, self.film.get("session"), tools, self.fixed())
        return data

    def rules(self):
        return (HOME / "references/shots.md").read_text(encoding="utf-8") + ("\n" + (HOME / "references/shots-life.md").read_text(encoding="utf-8") if self.dress["life"] else "")

    def fixed(self):
        """What is the same for every film on this stage. Given on every turn: it is not in the talk itself."""
        return {"HOW A SHOT LIST WORKS": self.rules(), "WHAT THIS STAGE HAS": S.words(self.vocab, life=self.dress["life"])}

    def beats(self):
        return [dict(n=b["n"], seconds=round((b["last_frame"] - b["first_frame"] + 1) / S.FPS, 2), say=b["say"], show=b["show"], feel=b["feel"],
                      **({"word_at": round((b["voice_starts_frame"] - b["first_frame"]) / S.FPS, 2)} if "voice_starts_frame" in b else {})) for b in self.script["beats"]]

    def own(self):
        """What is this film's alone, for a writer who stages several."""
        return ("Its script, beat by beat:\n" + json.dumps(self.beats(), ensure_ascii=False, indent=1) + f"\nThe brand name sits on: {self.script.get('brand_name_on') or 'a sign in the set'}\n" + self.told_before())

    def told_before(self):
        return ((f"\n{self.script['after_your_last_frame']}.\n" if self.script.get("after_your_last_frame") else "")
                + ("\nA stranger who was told this script still stumbled here. Solve it in the picture wherever you can (sooner, bigger, longer, plainer):\n- " + "\n- ".join(x[:300] for x in M.texts(self.script["strangers_stumbled_here"])) + "\n" if self.script.get("strangers_stumbled_here") else "") + batch_upstream.opening(self.script))

    def whole(self):
        """The first prompt: the rules, what the stage has, the script and one shot list that passed."""
        beats = self.beats(); life = self.dress["life"]; example = self.example() if life else self.home / "shots-example.json"
        shown = ("\nA SHOT LIST THAT PASSED ON THIS STAGE, for another story. Copy how it is staged and framed, never what happens in it:\n" + example.read_text(encoding="utf-8") + "\n") if example.is_file() and example.stat().st_size < EXAMPLE else ""
        return SHOTS.format(platform=self.card["platform"], rules=self.rules(), stage=S.words(self.vocab, life=life), look=J.styled(core.DRAWN.get(str(self.dress.get("look3d") or "")), ", and the finished film is shown in a look of its own: "),
                              script=json.dumps(beats, ensure_ascii=False, indent=1), name_on=self.script.get("brand_name_on") or "a sign in the set", brand=self.script["brand"], example=shown,
                              photos=(("\nREAL PICTURES you may put on a block of a new thing (see \"photo\" in the rules), by id, with what each shows and its width divided by its height:\n"
                                      + "\n".join(f"- {k} ({p['ratio']:g}): {p['shows']}" for k, p in self.photos.items()) + "\n") if self.photos else "")
                                      + self.told_before() + batch_round.often(self.B, "film"))

    def built(self):
        """Build and measure. What is cut, under the buttons or under the captions goes back to the writer, twice at most."""
        B, film, desk, frames = self.B, self.film, self.desk, self.script["frames"]
        more = {"stage.tsx": self.home / "stage.tsx", "board.tsx": self.home / "board.tsx", "play.json": desk / "play.json"}
        safe = None  # the list as it played before "view_gate" asked for anything
        stage = lambda: F.stage(B.root / "brief.json", self.key, f"batch-{B.root.name}-{film['slot']}-t{film['tries']}", frames, SCENE, self.got["cues"], desk.parent / "voice.wav", more, {k: p["row"] for k, p in self.photos.items()})
        for last in (False, False, True):
            folder = stage(); self.camera = list(self.got.get("tips") or []); faults = F.measure(folder, self.key, frames, self.card["platform"], [S.CAPTIONS], self.camera)
            if faults and "Under the app's buttons" not in faults:  # the player broke on this list. Back to its writer with what the player said, twice, like any other fault: one crash never costs a story that passed its readers
                if last and safe: batch_sight.back(self, safe); batch_sight.known(self); return stage()
                if last:
                    raise Fault("The player could not play this shot list: " + faults)
                data = self.ask("shots repair", SHOTS_BROKEN.format(error=faults))
                if {"beats", "things"} & set(data):
                    self.take(data)
                continue
            if self.dress["life"] and (last or not faults):  # the measure puts its own lines in the place of the checker's: a writer of a film with life gets both, and what the list alone shows
                self.camera = [*(self.got.get("tips") or []), *self.camera, *self.hints(folder)]
            sight = [] if last else batch_sight.gate(self)  # "view_gate": what a viewer could not see, measured on the drawn scene. Nothing without the switch
            if not faults and not sight or last:  # what is still cut after two corrections is for the viewer
                batch_sight.known(self); return folder
            if sight and not faults and not safe: safe = json.loads(json.dumps(self.shots))
            data = self.ask("shots repair", "\n\n".join(x for x in (SHOTS_MEASURED.format(faults=S.measured(faults, self.script)) if faults else "", batch_sight.asked(sight) if sight else "") if x)); batch_sight.meant(self, sight, data)
            if {"beats", "things"} & set(data):
                batch_sight.also(self, data); self.take(data)

    def hints(self, folder):
        import batch_facts
        try:
            got = batch_facts.hints(batch_facts.play_facts(folder))
            return ["Hints, never rules, a stillness you want stays:", *got] if got else []
        except Exception as error:  # a hint is never worth a film
            self.B.note("faults.jsonl", film=self.key, fault=f"The hints for the shot writer could not be measured: {type(error).__name__} {str(error)[-300:]}"); return []

    def look(self, rounds):
        """Draw the frames that matter and let the writer correct what it sees. Returns the build that goes to render."""
        for n in range(rounds + 1):
            folder = self.built()
            if n == rounds:
                break
            frames = self.script["frames"]; short = self.B.build["short_check"]
            if short and self.film.get("redone_for") and self.film.get("seen"):
                folder = self.narrow(folder); self.film.pop("redone_for", None); self.film.pop("redone", None)
                break
            names = F.draw(folder, self.key, self.got["look"], self.desk, self.card["platform"])
            if short: self.shelf(n, names, None)
            odd = batch_round.eyes(self.B, self.film, folder, frames, self.film["beats"], **(dict(passed=self.passed) if short else {}))
            data = self.ask("shots look", SHOTS_LOOK.format(names=", ".join(names), camera=(("\nMEASURED: " + " ".join(self.camera) + "\n") if self.camera else "") + batch_round.kept(self.B, self.film, folder, self.got["look"], frames) + batch_round.stood_out(odd) + self.told_too()), tools="Read")
            if data.get("done") or not ({"beats", "things"} & set(data)):
                break
            self.take(data); self.film["looks"] = self.film.get("looks", 0) + 1  # its pictures are no longer those of the version before (batch_pair.only_pace)
        return folder

    def passed(self, lines):
        """What strangers said of the drawn people and the place: for the setting's list, no shot list can change it."""
        import batch_cause
        self.world = [str(x) for x in lines]
        if lines: batch_cause.to_setting(self.B, self.film, self.home, lines)

    def told_too(self):
        """The same faults for the shot writer, who cannot redraw a person but can keep the fault out of the picture."""
        world, self.world = getattr(self, "world", []), []
        return "\nSTRANGERS ALSO SAW THESE, in how somebody or something is drawn. You cannot redraw it, but you can turn it, move it, bring it nearer or further, or leave it out:\n" + "\n".join("- " + x for x in world) + "\n" if world else ""

    def shelf(self, n, names, beats):
        """The sheets of each look stay, with the beats they were sent for: the next look would draw over them."""
        home = self.desk.parent / "looks" / f"v{len(self.film.get('seen') or [])}-{n}"; home.mkdir(parents=True, exist_ok=True)
        for x in names: shutil.copyfile(self.desk / x, home / x)
        core.write_json(home / "look.json", dict(beats=beats, sheets=len(names), whole=beats is None), replace=True)

    def narrow(self, folder):
        """After a mending: only the beats that were changed, and those that changed without being asked. Whether each change does what its remark wanted, and nothing broke."""
        film, spans = self.film, {b["n"]: (b["first_frame"], b["last_frame"]) for b in self.script["beats"]}; at = lambda f: next((n for n, (a, z) in spans.items() if a <= f <= z), None)
        F.draw(folder, self.key, self.got["look"], self.desk, self.card["platform"]); asked_, other = {n for n in film.get("redone") or [] if n in spans}, set()
        for s in batch_round.changed(self.B, film, folder, self.got["look"]):
            if at(round(s * S.FPS)) not in asked_: other.add(at(round(s * S.FPS)))
        beats = sorted((asked_ | other) - {None}) or sorted(spans)
        reach, reached = L.also(self, spans, asked_); beats = sorted({*beats, *reach})  # "touched_beats": the beats code finds touched by the mending are looked at too. Nothing without the switch
        frames = sorted({f for f in self.got["look"] if at(f) in beats} | {round(a + (z - a) * k) for n in beats for a, z in [spans[n]] for k in (.1, .5, .95)})
        frames, most = L.pictures(self, frames, spans, beats, asked_); names = F.draw(folder, self.key, frames, self.desk, self.card["platform"], most=most); self.shelf("narrow", names, beats)  # for every film, whatever its switches: no beat the check names is left without a picture (batch_ledger.pictures)
        odd = batch_round.eyes(self.B, film, folder, self.script["frames"], film["beats"], only=beats, passed=self.passed)
        data = self.ask("shots check", SHOTS_NARROW.format(names=", ".join(names), beats=", ".join(map(str, sorted(asked_))) or "none by number", fix=film["redone_for"],
                        other=(f"\nMEASURED: beat {', '.join(map(str, sorted(other - {None})))} looks different too, and no remark was about it. What changed by accident goes back to how it was.\n" if other - {None} else "") + batch_sight.lost(self, spans) + reached + batch_round.stood_out(odd) + self.told_too()), tools="Read")
        if not data.get("done") and {"beats", "things"} & set(data):
            self.take(data); self.film["looks"] = self.film.get("looks", 0) + 1; return self.built()
        return folder

    def redo(self, fix, recap):
        data = self.ask("shots redo", SHOTS_REDO.format(fix=fix + J.unstyled(core.look_of(self.film) if (core.look_of(self.film) or {}).get("id") in core.OWN_FRAME else None), seen=recap[:batch_round.LONG]) + (ELSEWHERE if self.B.build["route"] else "") + L.asks(self, fix=fix))
        self.film["redone"] = [b.get("n") for b in data.get("beats") or [] if isinstance(b, dict)]; self.film["redone_for"] = fix; self.film["redone_things"] = bool(data.get("things"))
        said = data.pop("answered", None)
        if L.on(self.B): return L.laid(self, "shots redo", data, said, fix)[0]  # "remark_ledger": laid in the same way, with its row in the ledger and the record saved in the same breath
        if {"beats", "things"} & set(data):
            self.take(data)
        return said

    def lengths(self, fix, beats):
        """New lengths of silent beats that strangers asked for. The steps are kept unplayed: they fit only once the beats have their new times."""
        data = self.ask("shots length", SHOTS_LENGTH.format(fix=fix, beats=" and ".join(map(str, beats)))); new = data.pop("seconds", None)
        new = {int(k): float(v) for k, v in new.items() if str(k).isdigit() and int(k) in beats and isinstance(v, (int, float)) and .5 <= v <= 60} if isinstance(new, dict) else {}
        if new:
            core.write_json(self.desk / "shots.json", S.merged(self.shots, data), replace=True); self.film["redone"] = sorted({*(self.film.get("redone") or []), *new}); self.film["redone_for"] = "\n".join(x for x in (self.film.get("redone_for"), fix) if x)  # added to what a mending of the same round changed, never in its place: the check looks at all of it
        return new

    def change(self, note):
        """What the person who ordered the film asked for. Returns the new lengths of silent beats, {number: seconds}."""
        asked_ = SHOTS_CHANGE.format(note=note, facts="\n".join("- " + str(f["statement"]) for f in self.B.brief["facts"].values()))
        for last in (False, True):
            data = self.ask("shots change", asked_)
            longer = {int(k): float(v) for k, v in (data.get("seconds") or {}).items() if str(k).isdigit() and isinstance(v, (int, float)) and v > 0} if isinstance(data.get("seconds"), dict) else {}
            if {"beats", "things"} & set(data):
                self.take(data)
            if longer or {"beats", "things"} & set(data):
                return longer
            asked_ = "Nothing in your answer changes the film, and the person is waiting for the change. Send the beats that must change, in the same shape."
        raise Fault("The shot writer changed nothing, asked twice")

    def example(self):
        """Films with life take turns: each writer is shown another list that passed on this stage, always the one fewest films of this run have seen, and a film keeps its own."""
        have = [p for p in examples(self.home) if p.is_file()]
        if not have:
            return self.home / "shots-example.json"
        with self.B.lock:
            if self.film.get("example") not in [p.name for p in have]:
                shown = [f.get("example") for f in self.B.s["films"].values()]; self.film["example"] = min(have, key=lambda p: shown.count(p.name)).name
        return self.home / self.film["example"]

    def keep(self):
        """The first shot list that made a film a stranger followed becomes the example for the next writers. With life up to four stay, each with another opening.
        Never from a test of the skill: the stage is shared, and with "stage_stock" it may be the stage of another format."""
        if core.is_test(self.B.cfg): return
        if self.dress["life"]:
            mine, size = core.read(self.desk / "shots.json"), (self.desk / "shots.json").stat().st_size
            with self.B.lock:
                there = [p for p in examples(self.home) if p.is_file()]; free = [p for p in examples(self.home) if not p.is_file()]
                if newer(mine): free = [p for p in free if p.name != "shots-example.json"]  # that one is also shown to writers of films without life, who may not use the new words
                if free and size < EXAMPLE and opening(mine) not in [opening(core.read(p)) for p in there]: core.write_json(free[0], mine, replace=True)
            return
        example = self.home / "shots-example.json"
        if not example.is_file() and (self.desk / "shots.json").stat().st_size < EXAMPLE:  # one short enough to be read by every later writer
            core.write_json(example, core.read(self.desk / "shots.json"), replace=True)
