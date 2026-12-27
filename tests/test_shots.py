"""The shot list: what the checker accepts, what it sends back, and the batch making films from shot lists instead of code. No AI, no render."""
import copy, json, sys, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests"), str(ROOT / "adapters")]
import batch, shots as S, test_batch as TB
from test_batch import Stand, machine

ACTOR = dict(note="the hero, a small yellow worker, 1.8 tall", box=[1.1, 1.82], set={"axe": "true gives him the axe"}, brand=False, actor=True, face=True,
             poses={"rest": "standing", "hold": "both hands in front", "startle": "a fright"}, moods={"calm": "", "shock": "wide eyes"}, gaits={"walk": "a walk"}, points={"hands": "between both hands"})
PROP = dict(brand=False, actor=False, face=False, poses={}, moods={}, gaits={}, points={})
VOCAB = dict(places={"grove": dict(p=[0, 0, 0], note="the clearing"), "home": dict(p=[0, 0, 90], note="home")}, fx={"puff": "dust"},
             kinds={"worker": ACTOR, "log": dict(PROP, note="one log lying on the ground", box=[1.3, .25, 0], set={}),
                    "name_sign": dict(PROP, note="the brand's sign on two posts", box=[3, 3.6], set={"lines": "its lines of words"}, brand=True),
                    "notice": dict(PROP, note="a red board with words", box=[2.5, .75, 0], set={"text": "its words"}),
                    "cart": dict(PROP, note="a handcart with the name painted on its side", box=[2, 1.2], set={}, words=True)})
SCRIPT = dict(frames=150, brand="Neuphoria", beats=[dict(n=1, say="Who left this?", show="He finds a log", feel="plain", first_frame=0, last_frame=59, voice_starts_frame=2),
                                                 dict(n=2, say="Oh. A log!", show="He jumps", feel="surprise", first_frame=60, last_frame=149, voice_starts_frame=78)])
SHOTS = dict(bed="warm", things={"bob": {"is": "worker"}, "log": {"is": "log"}, "sign": {"is": "name_sign", "set": {"lines": ["NEUPHORIA,", "THE GAME"]}},
                                 "crate": {"blocks": [{"shape": "box", "color": "#B87442", "size": [1.2, .8, .9], "at": [0, .4, 0]}, {"text": "LOGS", "size": [1, .4], "at": [0, .4, .46]}]}},
             beats=[dict(n=1, cam=[dict(t=0, see=["bob", "crate", "sign"])],
                         do=[dict(t=0, who="sign", at=[0, 0, -3]), dict(t=0, who="crate", at=[1.5, 0, 0]), dict(t=0, who="bob", at=[-2, 0, 0], face="crate", pose="rest"),
                             dict(t=0, who="log", ride={"on": "bob", "at": "hands"}), dict(t=.3, who="bob", go={"by": "crate", "off": [-1, 0, 0]}, gait="walk", len=1)]),
                    dict(n=2, cam=[dict(t=0, see=["bob.face"])], do=[dict(t="word", who="bob", pose="startle", mood="shock", sound="boing"), dict(t="word+0.2", who="log", release="fall")])])


def build(change=None, **how):
    shots = copy.deepcopy(SHOTS)
    if change: change(shots)
    return S.build(shots, copy.deepcopy(SCRIPT), VOCAB, "instagram", "Neuphoria", **how)


def bad(change):
    try:
        build(change)
    except S.Bad as error:
        return " | ".join(error.errors)
    raise AssertionError("it was accepted")


class ShotListTest(unittest.TestCase):
    def test_a_shot_list_becomes_frames_tracks_shots_and_sounds(self):
        got = build(); play = got["play"]
        bob = play["tracks"]["bob"]
        self.assertEqual([(s["a"], s["b"]) for s in bob["pos"]], [(0, 0), (9, 39)], "seconds inside the beat became frames of the film")
        self.assertEqual(bob["pos"][1]["to"], dict(by="crate", off=[-1, 0, 0]))
        self.assertEqual(bob["ry"][1], dict(a=9, heading=1), "an actor turns to where it walks")
        self.assertEqual(bob["pose"][1], dict(a=78, name="startle", args={}), '"word" is the frame the narrator starts')
        self.assertEqual([(c["a"], c["b"]) for c in play["cams"]], [(0, 60), (60, 150)])
        self.assertEqual(play["cams"][1]["see"], [dict(id="bob", part="face")])
        self.assertEqual(got["cues"], dict(bed="warm", cues=[["boing", 2.6, .6]]))
        self.assertEqual(play["things"]["crate"]["box"], [1.2, .8, .4], "a new thing is measured for the camera")
        self.assertEqual(play["tracks"]["log"]["pos"][-1]["to"], dict(floor=.125), "a log that is let go lands lying on the ground")
        l, t, r, b = play["window"]
        self.assertTrue(0 < l < r < 1 and .25 < t < b < .85, "the camera fits into what the buttons and captions leave free")
        self.assertTrue(len(got["look"]) <= 36 and all(0 <= f < 150 for f in got["look"]))

    def test_everything_wrong_comes_back_at_once_in_plain_words(self):
        def change(s):
            s["things"]["ghost"] = {"is": "dragon"}
            s["beats"][0]["do"] += [dict(t=0, who="bob", pose="fly"), dict(t=9, who="bob", mood="calm"), dict(t=.5, who="crate", go="nowhere"), dict(t=1, who="nobody", at=[0, 0, 0]), dict(t=1, who="bob", jump=1)]
            s["beats"][0]["cam"] = [dict(t=0, see=["bob", "zed"], **{"from": "below"})]
        said = bad(change)
        for part in ('"is" must be one of worker, log, name_sign, notice, cart', 'no pose "fly". It has: rest, hold, startle', '"nowhere" is not a place or a thing',
                     '"nobody" is not in "things"', "unknown jump", "Not 'zed'", '"from" is one of front'):
            self.assertIn(part, said)

    def test_a_thing_must_be_placed_before_it_acts_and_an_actor_does_not_slide(self):
        self.assertIn('"bob" is not in the picture yet', bad(lambda s: s["beats"][0]["do"].insert(0, dict(t=0, who="bob", pose="rest"))))
        self.assertIn('"bob" slides', " ".join(build(lambda s: s["beats"][0]["do"].append(dict(t=1.2, who="bob", go=[0, 0, 0], len=.5)))["tips"]), "advice: a slide can be wanted")
        self.assertIn("does not ride on it", bad(lambda s: s["beats"][0]["do"].append(dict(t=1.5, who="bob", ride={"on": "log"}))))
        self.assertIn('"bob" has no point "hat"', bad(lambda s: s["beats"][0]["do"].append(dict(t=1.5, who="crate", ride={"on": "bob", "at": "hat"}))))

    def test_the_surprise_holds_still_until_the_word(self):
        early = build(lambda s: s["beats"][1]["do"].append(dict(t=.2, who="bob", pose="hold")))  # a step before the word is moved onto the word by the checker itself
        self.assertNotIn(66, [x["a"] for x in early["play"]["tracks"]["bob"]["pose"]]); self.assertIn(78, [x["a"] for x in early["play"]["tracks"]["bob"]["pose"]])
        self.assertIn("something happen on the word", " ".join(build(lambda s: s["beats"][1].update(do=[]))["tips"]), "advice, never a refusal")
        self.assertIn('"bob" is still moving when the surprise beat 2 begins', " ".join(build(lambda s: s["beats"][0]["do"].append(dict(t=1.8, who="bob", go=[0, 0, 0], gait="walk", len=1)))["tips"]))

    def test_the_brand_name_is_on_one_thing_and_seen_for_a_second(self):
        self.assertIn("The brand name is on nothing", bad(lambda s: (s["things"].pop("sign"), s["beats"][0]["do"].pop(0), s["beats"][0]["cam"][0].update(see=["bob"]))))
        self.assertIn("The brand name is never seen", bad(lambda s: s["beats"][0]["cam"][0].update(see=["bob"])))
        self.assertIn("must show the brand name Neuphoria", bad(lambda s: s["things"]["sign"].update(set={"lines": ["WELCOME"]})))

    def test_a_beat_in_which_nothing_happens_is_pointed_out(self):
        self.assertIn("Nothing happens in beat 2", " ".join(build(lambda s: s["beats"].pop())["tips"]))
        flash = build(lambda s: s["beats"][1]["cam"].append(dict(t="end-0.1", see=["bob"])))  # a shot under 0.3 s is left out, never sent back
        self.assertEqual([(c["a"], c["b"]) for c in flash["play"]["cams"]][-1][0], 60)
        late = build(lambda s: s["beats"][0]["do"].append(dict(t=9, who="bob", mood="calm")))  # a time past the end of its beat happens at the end
        self.assertEqual(late["play"]["tracks"]["bob"]["mood"][0], dict(a=59, name="calm"))
        far = build(lambda s: s["beats"][0]["do"].__setitem__(0, dict(t=0, who="sign", at=[800, 0, -3])))  # a stage may set places far apart
        self.assertEqual(far["play"]["tracks"]["sign"]["pos"][0]["to"]["p"][0], 800)
        self.assertIn('The first beat needs a camera at "t": 0', bad(lambda s: s["beats"][0]["cam"][0].update(t=.5)))

    def test_a_film_that_never_changes_its_view_is_pointed_out(self):
        long = dict(SCRIPT, frames=300, beats=SCRIPT["beats"] + [dict(n=3, say="", show="z", feel="plain", first_frame=150, last_frame=224), dict(n=4, say="", show="z", feel="plain", first_frame=225, last_frame=299)])
        def shots(cams):
            s = copy.deepcopy(SHOTS); s["beats"] += [dict(n=3, cam=cams[0], do=[dict(t=0, who="bob", pose="hold")]), dict(n=4, cam=cams[1], do=[dict(t=0, who="bob", pose="rest")])]
            return S.build(s, copy.deepcopy(long), VOCAB, "instagram", "Neuphoria")
        self.assertIn("at least 3", " ".join(shots(([], []))["tips"]))
        self.assertEqual(len(shots(([dict(t=0, see=["bob", "crate"], **{"from": "left"})], []))["play"]["cams"]), 3)

    def test_falling_words_land_with_a_thud_dust_and_a_shake(self):
        got = build(lambda s: (s["things"].update(words={"blocks": [{"text": "TOO HEAVY", "size": [4, 1], "at": [0, 1.5, 0]}]}), s["beats"][1]["do"].append(dict(t="word", who="words", at=[0, 0, -1], fall=12))))
        self.assertEqual([x["fx"] for x in got["play"]["fx"]], ["shake", "puff"])
        self.assertEqual([(s["a"], s["b"]) for s in got["play"]["tracks"]["words"]["pos"]], [(78, 78), (78, 86)])
        self.assertIn(["thud", round(86 / 30, 3), .8], got["cues"]["cues"])

    def test_the_parade_shows_everything_a_board_has(self):
        shots, script, legend, look = S.parade(VOCAB)
        got = S.build(shots, script, VOCAB, "instagram", "Neuphoria", checks=False)
        poses = [p["name"] for p in got["play"]["tracks"]["worker"]["pose"]]
        self.assertEqual(poses[:3], ["rest", "hold", "startle"])
        self.assertEqual(sorted(got["play"]["things"]), ["cart", "dot", "log", "name_sign", "notice", "worker"])
        self.assertTrue(any("the face of worker" in x for x in legend) and any("points of worker" in x for x in legend) and any("effects" in x for x in legend))
        self.assertTrue(any("gait walk" in line for line in legend) and len(look) >= 3 and max(look) < script["frames"])

    def test_a_list_of_the_wrong_shape_goes_back_to_its_writer_not_to_the_batch(self):
        for change in (lambda s: s["beats"][0].update(cam={"t": 0, "see": ["bob"]}), lambda s: s["things"]["sign"].update(set=["NEUPHORIA"]), lambda s: s["beats"][0]["do"].append(dict(t=0, who=["bob"], pose="rest")),
                       lambda s: s["beats"][0]["cam"][0].update(see=[dict(at=[0, 0, 0], w="wide")]), lambda s: s["things"]["crate"].update(blocks=["box"])):
            self.assertTrue(bad(change))

    def test_what_would_send_the_player_in_circles_is_refused(self):
        self.assertIn("which is itself or rides on it", bad(lambda s: s["beats"][0]["do"].append(dict(t=1.5, who="bob", go={"by": "bob", "off": [1, 0, 0]}, gait="walk", len=.3))))
        self.assertIn("which is itself or rides on it", bad(lambda s: s["beats"][0]["do"].append(dict(t=1.5, who="bob", face="log"))))
        self.assertIn("go to each other", bad(lambda s: s["beats"][0]["do"] .extend([dict(t=1.5, who="crate", go="bob", len=.3), dict(t=1.5, who="bob", go="crate", gait="walk", len=.3)])))

    def test_an_actor_always_has_a_pose_and_a_jump_is_at_once(self):
        got = build(lambda s: (s["beats"][0]["do"][2].pop("pose"), s["beats"][0]["do"].append(dict(t=1.6, who="bob", at=[3, 0, 0], face=1.5, pose="hold"))))
        poses = got["play"]["tracks"]["bob"]["pose"]
        self.assertEqual((poses[0]["name"], poses[0]["a"]), ("rest", 0), "the first pose of its kind")
        self.assertTrue(poses[1]["cut"] and got["play"]["tracks"]["bob"]["ry"][-1] == dict(a=48, v=1.5, cut=True), "placed again: turn and pose are there at once")

    def test_the_brand_sign_may_keep_its_own_words(self):
        got = build(lambda s: s["things"].update(sign={"is": "name_sign"}))
        self.assertTrue(got["play"]["things"]["sign"]["words"])
        two = build(lambda s: (s["things"].update(two={"is": "name_sign"}), s["beats"][0]["do"].append(dict(t=0, who="two", at=[4, 0, 0]))))
        self.assertTrue(any("carry the brand name" in t for t in two["tips"]), "two signs are a tip, not a refusal")

    def test_a_real_picture_is_a_thing_in_the_world_and_may_be_the_end(self):
        photos = {"veranda": dict(file="veranda.jpg", ratio=1.6, shows="the misty veranda")}
        frame = {"blocks": [{"shape": "box", "color": "#6B4022", "size": [2.3, 1.6, .1], "at": [0, 1.6, 0]}, {"photo": "veranda", "size": 2.0, "at": [0, 1.6, .06]}]}
        def with_frame(s, last=("frame", "bob")):
            s["things"]["frame"] = frame; s["beats"][0]["do"].append(dict(t=0, who="frame", at=[4, 0, 0])); s["beats"][1]["cam"] = [dict(t=0, see=list(last))]
        make = lambda change: S.build((lambda s: (change(s), s)[1])(copy.deepcopy(SHOTS)), copy.deepcopy(SCRIPT), VOCAB, "instagram", "Neuphoria", photos=photos)
        def seen_before(s):
            with_frame(s, ("bob",)); s["beats"][0]["cam"][0]["see"].append("frame")
        got = make(seen_before)["play"]["things"]["frame"]
        self.assertEqual(got["blocks"][1], dict(photo="veranda.jpg", size=[2.0, 1.25], at=[0, 1.6, .06], turn=[0, 0, 0]), "one number is its width, the picture keeps its shape")
        self.assertTrue(got["words"], "it is never shown cut")
        make(lambda s: with_frame(s, ("frame", "bob")))  # the story may land on the real place
        for change, said in ((lambda s: with_frame(s, ("bob",)), "is never looked at"),
                             (lambda s: (with_frame(s), frame["blocks"][1].update(photo="pool"), None)[2], 'no real picture "pool". There are: veranda')):
            with self.assertRaises(S.Bad) as bad_list:
                make(change)
            self.assertIn(said, str(bad_list.exception)); frame["blocks"][1]["photo"] = "veranda"

    def test_a_correction_holds_only_what_changes(self):
        fix = dict(things={"crate": None, "hat": {"blocks": [{"shape": "cone", "color": "#FF0000", "size": .3, "at": [0, .15, 0]}]}}, beats=[dict(n=2, cam=[dict(t=0, see=["bob"])], do=[dict(t="word", who="bob", pose="hold")])])
        got = S.merged(SHOTS, fix)
        self.assertEqual(sorted(got["things"]), ["bob", "hat", "log", "sign"])
        self.assertEqual((got["beats"][0], got["beats"][1]["do"][0]["pose"], len(got["beats"])), (SHOTS["beats"][0], "hold", 2))
        self.assertEqual(S.merged(SHOTS, SHOTS), SHOTS, "a whole list sent again is that list")
        late = S.merged(dict(SHOTS, beats=SHOTS["beats"][1:]), dict(beats=SHOTS["beats"][:1]))
        self.assertEqual([b["n"] for b in late["beats"]], [1, 2], "a beat that was missing takes its place in order")

    def test_things_with_words_are_marked_and_measured_faults_are_said_by_beat(self):
        got = build(lambda s: s["things"].update(board={"is": "notice", "set": {"text": "NO NAPS"}}, cart={"is": "cart"}) or s["beats"][0]["do"].extend([dict(t=0, who="board", at=[5, 0, -3]), dict(t=0, who="cart", at=[7, 0, 0])]))
        marked = {n for n, t in got["play"]["things"].items() if t.get("words")}
        self.assertEqual(marked, {"sign", "board", "crate", "cart"}, "the brand's sign, a board with a text, blocks that carry a word, and a kind with words painted on")
        said = S.measured("Under the app's buttons or out of the picture:\nsign frames 66 to 90, worst left 0 top 3 right 4 bottom 5\nbob.face frames 140 to 149, worst left 1", SCRIPT)
        self.assertEqual(said, '- "sign" in beat 2, from 0.2 s to 1.0 s of the beat\n- "bob" in beat 2, from 2.7 s to 3.0 s of the beat')

    def test_the_page_for_writers_names_every_word_they_may_use(self):
        page = S.words(VOCAB)
        for word in ("grove [0, 0, 0]", "worker (actor, 1.1 wide, 1.82 tall)", "startle (a fright)", "name_sign (prop, 3 wide, 3.6 tall, carries the brand name)", "puff (dust)", "hands (between both hands)"):
            self.assertIn(word, page)
        twin = dict(VOCAB, kinds=dict(VOCAB["kinds"], villager=dict(ACTOR, note="a plain villager, 1.8 tall")))
        self.assertIn("poses and moves: the same as worker", S.words(twin), "a list two kinds share is written once")
        story = S.words(VOCAB, story=True)
        self.assertTrue("can: rest, hold, startle" in story and "between both hands" not in story and "[0, 0, 0]" not in story, "idea and script writers get what exists, not how it is moved")


class Shooter(Stand):
    """A stand-in whose shot writer sends a list that cannot be played once, then a good one."""

    def __init__(self, wrong=1, **more):
        super().__init__(**more); self.wrong = wrong

    def run(self, role, film, prompt, **how):
        if role.startswith("shots"):
            self.calls.append(role)
            if role == "shots look":
                self.looked = getattr(self, "looked", 0) + 1
                return '{"done": true}', "session-2"
            if role == "shots" and self.wrong:
                self.wrong -= 1
                return json.dumps(dict(SHOTS, things={**SHOTS["things"], "sign": {"is": "no such thing"}})), "session-2"
            if role in ("shots", "shots repair"): return "Here it is:\n" + json.dumps(SHOTS), "session-2"
            self.turned = getattr(self, "turned", 0) + 1; new = json.loads(json.dumps(SHOTS)); new["beats"][0]["cam"][0]["room"] = round(1.1 + self.turned / 100, 2)  # a mending that changes something: what is never allowed stays said of a list that was not changed (batch_sight.standing)
            return "Here it is:\n" + json.dumps(new), "session-2"
        return super().run(role, film, prompt, **how)


class LifeTest(unittest.TestCase):
    """What a film drawn with life may say and gets told. How it looks is measured on real films (tests/player_bench.py --life 1)."""

    def make(self, change=lambda s: None, life=1):
        s = copy.deepcopy(SHOTS); change(s); return S.build(s, copy.deepcopy(SCRIPT), VOCAB, "instagram", "Neuphoria", life=life)

    def test_new_words_exist_only_with_life(self):
        def new(s): s["beats"][0]["cam"][0].update(move="pull", still=True); s["beats"][0]["do"].append(dict(t=.5, who="bob", still=True))
        got = self.make(new)["play"]; self.assertEqual((got["cams"][0]["move"], got["cams"][0]["still"], got["tracks"]["bob"]["still"]), ("pull", True, [dict(a=15, v=True)]))
        with self.assertRaises(S.Bad) as bad: self.make(new, 0)
        self.assertIn("unknown still", str(bad.exception)); self.assertIn("hold, follow or push", str(bad.exception)); self.assertNotIn("holds", self.make(life=0)["play"])
        self.assertEqual(self.make(life=0)["play"], build(lambda s: None)["play"], "without life the film is letter for letter what it was")

    def test_a_surprise_tells_the_player_where_to_hold(self):
        beats = [b for b in SCRIPT["beats"] if S.surprised(b)]; self.assertTrue(beats, "the test's script has a surprise")
        self.assertEqual(self.make()["play"]["holds"], [[b["first_frame"], b["voice_starts_frame"], b["last_frame"] + 1] for b in beats])

    def test_living_people_in_a_photo_are_named_until_they_are_still(self):
        def photo(s, **more):
            s["things"].update(photo1=dict(blocks=[dict(shape="box", color="#FFFFFF", size=[2, 2, .1], at=[0, 1, 0])]), ann={"is": "worker"})
            s["beats"][0]["do"] += [dict(t=0, who="photo1", at=[0, 0, 0]), dict(t=0, who="ann", ride=dict(on="photo1", at=[0, 0, .1]), **more)]
        self.assertIn('"photo1" is a photo by its name, and ann', " ".join(self.make(photo)["tips"])); self.assertNotIn("is a photo by its name", " ".join(self.make(lambda s: photo(s, still=True))["tips"] + self.make(photo, 0)["tips"]))

    def test_the_page_says_whether_people_stir_by_themselves(self):
        self.assertEqual(S.words(VOCAB), S.words(dict(VOCAB, life=True)), "nothing about it without the switch"); self.assertIn("shift their weight", S.words(dict(VOCAB, life=True), life=1)); self.assertIn("nothing beyond what a pose does", S.words(VOCAB, life=1))

    def test_hints_are_plain_lines(self):
        import batch_facts
        p = dict(shots=18, hold_share=.94, close_face_share=.11, nobody_acts=[[1, 2.5], [5.2, 9.8]], first_pose_s=dict(wife=9.0, bob=2.0)); got = batch_facts.hints(p)
        self.assertEqual(got, ["The camera stands still in 17 of 18 shots.", "A face fills a third of the picture in 2 of 18 shots.", "Nobody on screen does anything from 5.2 to 9.8 s.", "Nobody on screen does anything from 1.0 to 2.5 s.", '"wife" stands in the first pose for 9 s on screen.'])
        self.assertEqual(batch_facts.hints(dict(p, hold_share=.5, close_face_share=.3, nobody_acts=[], first_pose_s={})), [])


class PlayedTest(unittest.TestCase):
    setUp, go = TB.BatchTest.setUp, TB.BatchTest.go

    def ready(self, b):
        """Two films of one format: its stage and its board are there."""
        home = b.stages / b.cards["ig-01"]["name"]; home.mkdir(parents=True)
        (home / "stage.tsx").write_text("export const x = 1", encoding="utf-8"); (home / "board.json").write_text(json.dumps(VOCAB), encoding="utf-8")
        return home

    def timed(self):
        """The stand-in voice gives beats of its own length: the shot list of the test is cut for these."""
        fixed = lambda beats, takes, **how: [dict(n=b["n"], say=b["say"], show=b["show"], feel=b["feel"], start_s=b["first_frame"] / 30, end_s=(b["last_frame"] + 1) / 30,
                                           say_at=b["voice_starts_frame"] / 30) for b in SCRIPT["beats"]]
        for name, fake in dict(timed=fixed).items():
            p = patch.object(batch.F, name, fake); p.start(); self.addCleanup(p.stop)

    def test_a_format_with_a_board_is_played_from_shot_lists_not_coded(self):
        machine(self); self.timed()
        stand = Shooter(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01", "ig-02"]); stand.films = lambda: b.mine
        home = self.ready(b)
        out = b.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 2))
        self.assertEqual((stand.calls.count("shots"), stand.calls.count("scene on stage"), stand.calls.count("scene")), (2, 0, 0), "no film was coded")
        self.assertEqual(stand.calls.count("shots repair"), 1, "the list that could not be played went back to its writer once")
        desk = b.dir / "ig-01/t1/desk"
        self.assertEqual(json.loads((desk / "play.json").read_text(encoding="utf-8"))["frames"], 150)
        self.assertTrue((home / "shots-example.json").is_file(), "the first list that made a film is the example for the next writers")
        self.assertTrue(all(f["way"] == "player" for f in b.mine))
        self.assertEqual(stand.looked, 2, "one look at the drawn frames per film")

    def test_a_drawing_that_is_given_up_is_drawn_anew_once_and_only_then_costs_the_story(self):
        """Left open on 26 Dec 2026: after a third break a script that had passed its readers was thrown away with its drawing."""
        for breaks, scripts, lists in ((3, 1, 2), (6, 2, 3)):
            machine(self); self.timed(); asked = []
            p = patch.object(batch.F, "measure", lambda *a, **how: asked.append(1) or ("The safe-area check failed: TypeError: reading 'at'" if len(asked) <= breaks else "")); p.start()
            stand = Shooter(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); out = b.go(); p.stop()
            self.assertEqual((out["state"], out["made"]), ("DONE", 1)); self.assertEqual((stand.calls.count("script"), stand.calls.count("shots")), (scripts, lists), f"{breaks} breaks")
            import shutil; shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)

    def test_a_list_that_breaks_the_player_goes_back_to_its_writer_and_the_story_stays(self):
        import batch_sheets
        machine(self); self.timed(); asked, told = [], []
        def breaks(*a, **how):
            asked.append(1)
            return "The safe-area check failed: TypeError: Cannot read properties of undefined (reading 'at')" if len(asked) == 1 else ""
        p = patch.object(batch.F, "measure", breaks); p.start(); self.addCleanup(p.stop)
        class Spy(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots repair": told.append(prompt)
                return super().run(role, film, prompt, **how)
        stand = Spy(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b)
        out = b.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 1))
        self.assertEqual(len(told), 1, "one break, one repair"); self.assertNotIn("broke", b.s["films"]["ig-01"]); self.assertIn("Cannot read properties of undefined", told[0], "its writer reads what the player said")
        self.assertEqual(b.mine[0]["tries"], 1, "the story that passed its readers was not thrown away for one break")
        stack = "x.mjs:12\n  const p = things[name].at;\n\nTypeError: Cannot read properties of undefined (reading 'at')\n" + "\n".join(f"    at file:///C:/long/path/measure.mjs:{n}:28" for n in range(40)) + "\nNode.js v24"
        said = batch_sheets.said(stack)
        self.assertTrue(said.startswith("TypeError: Cannot read properties"), "the line that names the error comes first, not the list of calls"); self.assertLessEqual(len(said), 900)
        self.assertEqual((batch_sheets.said(""), batch_sheets.said("plain words")), ("", "plain words"))

    def test_with_life_writers_take_turns_with_the_lists_that_passed(self):
        import batch_facts, batch_play as P
        machine(self); self.timed(); seen = []
        class Look(Shooter):
            def run(self, role, film, prompt, **how):
                if role in ("shots", "shots look"): seen.append((role, prompt))
                return super().run(role, film, prompt, **how)
        with patch.object(batch_facts, "play_facts", lambda folder: dict(shots=18, hold_share=.94, close_face_share=1, nobody_acts=[], first_pose_s={})):
            stand = Look(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01", "ig-02"]); stand.films = lambda: b.mine; b.build["life"] = 1; home = self.ready(b)
            for n, side in enumerate(("left", "low")):
                s = copy.deepcopy(SHOTS); s["beats"][0]["cam"][0]["from"] = side; (home / f"shots-example{'-2' if n else ''}.json").write_text(json.dumps(s), encoding="utf-8")
            b.go()
        self.assertEqual(sorted(f["example"] for f in b.mine), ["shots-example-2.json", "shots-example.json"], "each film another one")
        self.assertTrue(all("More words for a film that lives" in p for r, p in seen if r == "shots")); self.assertTrue(all("The camera stands still in 17 of 18 shots." in p for r, p in seen if r == "shots look"))
        self.assertTrue((home / "shots-example-3.json").is_file(), "a third opening joins"); self.assertFalse((home / "shots-example-4.json").exists(), "the same opening twice teaches nothing new")

    def test_a_person_s_wish_reaches_the_shot_writer_as_a_wish_and_a_silent_beat_can_last_longer(self):
        import batch_judge as V, batch_jobs as J
        takes = [[0] * batch.F.RATE, None]; film = dict(beats=batch.F.timed([dict(say="Hi", show="a"), dict(say="", show="b", seconds=1)], takes)); V.retime(film, takes, {1: 9.0, 2: 6.5})
        self.assertAlmostEqual(film["beats"][1]["end_s"] - film["beats"][1]["start_s"], 6.5, delta=.05); self.assertLess(film["beats"][0]["end_s"], 3, "a spoken beat keeps the length of its words")
        machine(self); self.timed(); asked = []
        class Wish(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots change":
                    asked.append(prompt); return ("{}" if len(asked) == 1 else json.dumps(dict(beats=[SHOTS["beats"][1]]))), "session-2"
                return super().run(role, film, prompt, **how)
        stand = Wish(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); b.go()
        with patch.object(J, "HOME", b.root.parents[1]): V.asked_for("t1", "ig-01", "more air at the end")
        again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine; out = again.go()
        self.assertEqual((out["made"], len(asked), again.s["films"]["ig-01"]["changed"]), (1, 2, "more air at the end")); self.assertIn("no stranger's opinion", asked[0]); self.assertIn("Nothing in your answer changes", asked[1])

    def test_a_viewer_fault_goes_back_to_the_shot_writer(self):
        machine(self); self.timed()
        stand = Shooter(wrong=0, bad_films=["ig-01"]); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.ready(b)
        self.assertEqual(b.go()["made"], 1)
        self.assertEqual((stand.calls.count("shots redo"), b.s["films"]["ig-01"]["redo"]), (1, 1))

    def test_a_format_whose_board_failed_is_still_coded(self):
        stand = Stand(); b, out = self.go(stand)
        self.assertEqual(out["made"], 3)
        self.assertEqual(stand.calls.count("shots"), 0)
        self.assertTrue(stand.calls.count("scene") >= 1 and stand.calls.count("scene on stage") >= 1)

    def test_a_hinglish_brief_gets_a_hindi_voice_and_a_script_in_two_writings(self):
        machine(self); self.timed()
        run = self.home / "runs/t1"; brief = json.loads((run / "brief.json").read_text(encoding="utf-8")); brief.update(language="Hinglish", market="India")
        (run / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
        asked, spoken = [], []
        class Hindi(Shooter):
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role in ("script", "stranger answers", "titles"): asked.append((role, prompt))
                if role == "script":
                    for i, b in enumerate(got["beats"]):
                        if not b["say"]: continue
                        b["voice"] = "Papa bole" if not self.n_voice and i == 0 else "\u092a\u093e\u092a\u093e \u092c\u094b\u0932\u0947"  # the first answer forgets Devanagari
                    self.n_voice += 1
                return got
        stand = Hindi(wrong=0); stand.n_voice = 0
        p = patch.object(batch.F, "speak", lambda beats, voice, speed, cache, lang="en": spoken.append((lang, voice, [b.get("voice") for b in beats])) or [range(48000) if b.get("say") else None for b in beats]); p.start(); self.addCleanup(p.stop)
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.ready(b)
        self.assertEqual((b.lang, b.go()["made"]), ("hi", 1))
        self.assertEqual(stand.calls.count("script"), 2, "a script without Devanagari for the narrator went back to its writer")
        self.assertTrue(all(lang == "hi" and voice is None for lang, voice, _ in spoken) and spoken[0][2][0].startswith("\u092a"))
        prompts = dict(asked)
        self.assertIn('"voice": the very same line in Devanagari', prompts["script"])
        self.assertNotIn("lifts a log", prompts["stranger answers"], "a stranger never reads what the script calls things")
        self.assertIn("Language: Hinglish, in Roman letters", prompts["titles"])

    def test_only_cleared_pictures_with_the_right_bytes_reach_a_film(self):
        from PIL import Image
        import batch_film as F, core
        folder = self.home / "runs/t1"; Image.new("RGB", (160, 100), "#336699").save(folder / "a.jpg")
        row = dict(file="a.jpg", sha256=core.file_id(folder / "a.jpg"), type="property", platforms=["instagram"], cleared=True, verified=True, permitted=True, expires=None, shows="the pool")
        brief = dict(assets=dict(pool=row, other=dict(row, platforms=["youtube"]), open=dict(row, cleared=False), changed=dict(row, sha256="0" * 64), silent=dict(row, shows=""), screen=dict(row, type="screen"),
                                 old=dict(row, expires="2020-01-01"), unsure=dict(row, verified=False), outside=dict(row, file="../a.jpg")))
        with self.assertRaises(ValueError):
            F.photos(dict(assets={"My Pool.1": row}), folder, "instagram")
        got = F.photos(brief, folder, "instagram")
        self.assertEqual(list(got), ["pool"])
        self.assertEqual((got["pool"]["file"], got["pool"]["ratio"], got["pool"]["shows"]), ("pool.jpg", 1.6, "the pool"))
        self.assertEqual(F.photos({}, folder, "instagram"), {})

    def test_hindi_words_are_compared_as_they_sound(self):
        import voice as V
        self.assertEqual(V.tokens("\u0917\u0948\u0902\u0921\u093e \u0939\u093e\u0901 trip"), V.tokens("\u0917\u0947\u0902\u0921\u093e \u0939\u093e\u0902 Trip"))
        self.assertEqual(batch.F.tongue(dict(language="Hinglish (Hindi in Roman letters)")), "hi")
        self.assertEqual(batch.F.tongue(dict(language="English")), "en")
        self.assertEqual(batch.F.tongue(dict(language="English, no Hindi")), "en")
        self.assertEqual(V.tokens("\u0939\u0948\u0964"), V.tokens("\u0939\u0948"), "the Hindi full stop is not part of the word")

    def test_writers_of_a_format_with_a_board_get_its_own_list_of_things(self):
        machine(self); self.timed()
        seen = []
        class Spy(Shooter):
            def ask(self, role, film, prompt, need, **how):
                if role in ("ideas", "script"): seen.append(prompt)
                return super().ask(role, film, prompt, need, **how)
        stand = Spy(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.ready(b); b.go()
        self.assertTrue(seen and all("name_sign (prop, 3 wide, 3.6 tall, carries the brand name)" in p for p in seen))


if __name__ == "__main__":
    unittest.main()
