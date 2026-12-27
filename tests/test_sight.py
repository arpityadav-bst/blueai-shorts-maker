"""What code sees before a render, and whether a remark is really gone (scripts/batch_sight.py, switches "view_gate", "cure_check", "named_beats").
27 Dec 2026: films were rendered and watched with the camera inside a roof; and two strangers had named a fault before the render and again after its
mending, and the film went out with it. No provider, browser, player or real state: the maps are written by hand."""
import json, shutil, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import safe
import test_batch as T, test_shots as TS, test_look_stops as TL
from test_batch import batch, machine
import batch_film as F, batch_jobs as J, batch_judge as V, batch_remarks as M, batch_round as R, batch_sight as SI

ON = dict(route=True, short_check=True)
WALL = "one plain surface fills the picture, a part of the place itself: the camera stands in it or right against it"


def row(f, shot=0, flat=.3, of="", theirs=.2, **who):
    """who: name=(how large it would be, how much of that is seen[, face left, right, top, bottom])."""
    return dict(f=f, shot=shot, flat=flat, of=of, theirs=theirs, seen=[dict(id=k, alive=k != "cup", full=v[0], vis=v[0] * v[1], **({"face": dict(at=list(v[2:]), full=.01, vis=.01)} if len(v) > 2 else {})) for k, v in who.items()])


class Found(unittest.TestCase):
    """What a map says, in words for the writer."""

    def kinds(self, rows, caps=()):
        return [(k, a, z) for k, a, z, _ in SI.found(rows, caps)]

    def test_the_three_faults_and_nothing_else(self):
        self.assertEqual(self.kinds([row(0, flat=.95, theirs=0, man=(.1, 0)), row(12, flat=.95, theirs=0, man=(.1, 0))]), [("filled", 0.0, .4)], "a camera in the roof is said once, by its plainest name")
        self.assertEqual(self.kinds([row(0, man=(.1, 0)), row(12, man=(.1, .05))]), [("nobody", 0.0, .4)])
        self.assertEqual(self.kinds([row(n, theirs=0) for n in (0, 12, 24)]), [("bare", 0.0, .8)]); self.assertEqual(self.kinds([row(n, theirs=0) for n in (0, 12)]), [], "a short look at the place alone is no fault")
        trunk = [row(n, flat=.7, didi=(.06, .33)) for n in (0, 12)]; self.assertEqual(self.kinds(trunk), [("filled", 0.0, .4)]); self.assertIn("hides most of didi", SI.found(trunk)[0][3])
        for fine in (row(0, flat=.95, man=(.1, 1)), row(0, flat=.7, man=(.1, .6)), row(0, man=(.1, .3)), row(0, man=(.005, 0)), row(0, cup=(.1, 0)), row(0, flat=.7, of="quilt", man=(.1, .3))):
            self.assertEqual(self.kinds([fine, dict(fine, f=12)]), [], "a plain wall behind somebody, a half hidden man, one far away, a hidden cup, a quilt somebody hides behind")
        self.assertEqual(self.kinds([row(0, flat=.95, theirs=0), row(12)]), [], "one picture alone is no fault"); self.assertEqual(self.kinds([row(0, 0, flat=.95, theirs=0), row(12, 1, flat=.95, theirs=0)]), [], "nor two in different shots")

    def test_spoken_words_across_a_face(self):
        caps = [dict(a=0, b=40, w=[["Papa", 0], ["ko", 5], ["bulao", 9]])]; low, high = (.1, 1, .4, .6, .3, .45), (.1, 1, .35, .65, .1, .25)
        self.assertEqual(self.kinds([row(0, man=high), row(12, man=high)], caps), [("words", 0.0, .4)]); self.assertEqual(self.kinds([row(0, man=low), row(12, man=low)], caps), [])
        self.assertEqual(self.kinds([row(60, man=high), row(72, man=high)], caps), [], "nobody speaks then"); self.assertEqual(self.kinds([row(0, man=high), row(12, man=high)]), [])
        self.assertGreater(SI.under("a line that is long enough for two rows", [.4, .6, .2, .24]), .5); self.assertEqual(SI.under("one", [.4, .6, .2, .24]), 0)

    def test_the_kit_still_reads_as_the_map_expects(self):
        """The probe is laid into a copy of the kit. When the kit changes there, this says so before a film finds out."""
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            src = Path(d) / "src"; shutil.copytree(HOME / "studio-kit/src", src); SI.lay(src); text = (src / "player.tsx").read_text(encoding="utf-8")
            self.assertEqual((text.count("sight: id"), text.count("__SIGHT"), (src / "core.tsx").read_text(encoding="utf-8").count("probe(s, frame)"), (src / "probe.ts").is_file()), (2, 1, 1, True))
            self.assertNotIn("sight", (HOME / "studio-kit/src/player.tsx").read_text(encoding="utf-8"), "the kit itself is not touched")
            with self.assertRaises(ValueError): SI.lay(src)


class Films(unittest.TestCase):
    setUp, ready, timed, sit = T.BatchTest.setUp, TS.PlayedTest.ready, TS.PlayedTest.timed, TL.Stops.sit

    def again(self, b):
        shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages, ignore_errors=True)


class Gate(Films):
    def go(self, maps, answer=None, build=None, **k):
        """maps: what each map of the film shows, one after the other (then nothing). answer: what the writer sends back for the first of them."""
        n = []
        class Writer(TL.Plan):
            def run(self_, role, film, prompt, **how):
                if role == "shots repair" and "drawn as a map" in prompt:
                    self_.tick(role); self_.got.append((role, prompt)); self_.calls.append(role); return json.dumps(answer or {"beats": [TS.SHOTS["beats"][0]]}), "s"
                return super().run(role, film, prompt, **how)
        def mapped(way):
            n.append(1); one = maps[len(n) - 1] if len(n) <= len(maps) else []
            if isinstance(one, Exception): raise one
            return one
        machine(self); self.timed(); st = Writer(**k)
        with patch.object(SI, "mapped", mapped): b, out = self.sit(st, dict(ON, **(build if build is not None else {"view_gate": True})))
        return st, b, out, len(n)

    def test_what_a_viewer_could_not_see_goes_to_the_writer_before_anything_is_rendered(self):
        roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]; st, b, out, n = self.go([roof]); asked = [p for r, p in st.got if r == "shots repair"]
        self.assertEqual((out["state"], out["made"], len(asked)), ("DONE", 1, 1)); self.assertIn("1. at 0 to 0.4 s, beat 1: " + WALL, asked[0]); self.assertLess(st.calls.index("shots repair"), st.calls.index("viewer"))
        self.assertIn("who can be seen", (b.dir / "decisions.jsonl").read_text(encoding="utf-8")); self.again(b)
        st, b, out, n = self.go([roof], build={}); self.assertEqual((n, st.calls.count("shots repair"), out["made"]), (0, 0, 1), "without the switch nobody maps anything")

    def test_meant_is_an_answer_and_is_not_asked_again(self):
        dark = [row(0, man=(.1, 0)), row(12, man=(.1, 0))]; st, b, out, n = self.go([dark], answer={"meant": [1]}); film = b.mine[0]
        self.assertEqual((out["made"], len([1 for r, p in st.got if r == "shots repair"])), (1, 1)); self.assertEqual(len(film["meant"]), 1); self.assertIn("nobody asks again", next(p for r, p in st.got if r == "shots repair"))
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d, patch.object(SI, "mapped", lambda way: dark):
            way = NS(B=NS(build=dict(view_gate=True), note=lambda *a, **k: None), film=dict(film), shots=dict(beats=[dict(TS.SHOTS["beats"][0], n=7), dict(n=8, do=[])]), script=dict(beats=[dict(n=7, first_frame=0, last_frame=60)]), desk=Path(d) / "desk", key="ig-01")
            self.assertEqual(SI.gate(way), [], "another list with the same moment in it, under another number: the writer meant it"); way.shots["beats"][0]["cam"] = []; got = SI.gate(way); self.assertEqual(len(got), 1); self.assertEqual(SI.gate(way), [], "a list is mapped once")
            way.film["meant"] = []; SI.meant(way, got, {"meant": "all"}); self.assertEqual(way.film["meant"], []); SI.meant(way, [*got, ("x", "two"), ("y", "three")], {"meant": ["1: he hides for 2 seconds, until beat 3"]}); self.assertEqual(way.film["meant"], [got[0][1]], "the first number of an entry"); SI.meant(way, [], {"meant": [1]}); way.film["meant"] = []; SI.meant(way, [*got, ("x", "two")], {"meant": "1, 2"}); self.assertEqual(len(way.film["meant"]), 2)
            (Path(d) / "voice.json").write_text(json.dumps(dict(caps=[dict(a=0, b=9, w=[["new", 0]])])), encoding="utf-8"); way.film["meant"] = []; self.assertEqual(len(SI.gate(way)), 1, "a line said anew over the same list is mapped again")
            for one in (dict(review=True), dict(changed="x"), dict(was=dict(review="x"))): self.assertEqual(SI.gate(NS(**dict(vars(way), film=one))), [], "a film a person looks at or asked to change is touched only where they said")

    def test_the_same_list_is_mapped_once_and_a_writer_is_asked_twice_at_most_in_one_build(self):
        roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]; st, b, out, n = self.go([roof] * 30); per = [p for r, p in st.got if r == "shots repair"]
        self.assertEqual(out["made"], 1); self.assertLessEqual(len(per), 2, "the stand-in sends the same list back: a list that was mapped is not mapped again")

    def test_a_map_that_cannot_be_drawn_never_costs_the_film_and_a_limit_pauses_it(self):
        st, b, out, n = self.go([ValueError("no browser")]); self.assertEqual((out["made"], st.calls.count("shots repair")), (1, 0)); self.assertIn("Nobody could map who is seen", (b.dir / "faults.jsonl").read_text(encoding="utf-8")); self.again(b)
        st, b, out, n = self.go([J.Limit("the plan's limit", "plan")]); self.assertEqual(out["made"], 0)

    def test_it_stands_beside_what_the_safe_area_check_measured(self):
        roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]; said = ["Under the app's buttons or out of the picture (pixels of 1080 by 1920):\n bob frames 0-9"]
        machine(self); self.timed(); st = TL.Plan()
        with patch.object(SI, "mapped", lambda way: roof), patch.object(F, "measure", lambda *a, **k: said.pop() if said else ""), patch.object(batch, "machine", None, create=True):
            b, out = self.sit(st, dict(ON, view_gate=True))
        first = next(p for r, p in st.got if r == "shots repair"); self.assertIn("The film was drawn and measured", first); self.assertIn(WALL, first); self.assertEqual(out["made"], 1)


class Cure(Films):
    def go(self, marker, build=dict(cure_check=True), views=({"fault"}, set())):
        shown = []
        class Marks(TL.Plan):
            def ask(self_, role, film, prompt, need, **how):
                if role == "eyes marker": self_.calls.append(role); shown.append(prompt); return dict(dict(faults=[dict(second=1.0, meant="a log", taken_for="a sausage", people=2)]), **(marker if "WERE MENDED BEFORE" in prompt else {}))
                return super().ask(role, film, prompt, need, **how)
        frames = []; machine(self); self.timed(); st = Marks(views=list(views))
        with patch.object(F, "bare", lambda folder, key, wanted, *a, **k: frames.append(list(wanted)) or ["still-1.jpg"]): b, out = self.sit(st, dict(ON, **build))
        self.assertEqual(out["made"], 1); return st, b, shown, frames

    def test_a_remark_that_is_still_there_stands_first_in_the_writers_check(self):
        st, b, shown, frames = self.go({"remarks": {"1": {"now": "still there", "saw": "his hand is beside the log"}}}); check = next(p for r, p in st.got if r == "shots check")
        self.assertNotIn("WERE MENDED BEFORE", shown[0], "the first drawing was not mended yet"); self.assertIn("hand misses the log", shown[1]); self.assertIn("The strangers were told none of it", shown[1])
        a, z = check.index(SI.STILL + "Picture fault at 3 s"), check.index("a sausage"); self.assertLess(a, z); self.assertIn("They saw: his hand is beside the log", check)
        self.assertEqual(b.mine[0]["cures"][0]["still there"], 1); self.assertIn(SI.STILL, (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))

    def test_cured_or_not_to_be_seen_in_a_still_says_nothing_and_a_bad_answer_is_no_verdict(self):
        for marker in ({"remarks": {"1": {"now": "cured", "saw": "x"}}}, {"remarks": {"1": {"now": "not in these stills"}}}, {}, {"remarks": "nothing"}, {"remarks": {"1": {"now": "no idea"}}}):
            st, b, shown, frames = self.go(marker); self.assertNotIn(SI.STILL, next(p for r, p in st.got if r == "shots check"), marker); self.again(b)

    def test_a_remark_left_for_a_reason_is_told_with_that_reason_and_a_short_answer_is_heard(self):
        film = dict(own={"2": "she must look alone here."}, seen=[1]); rows = [(1, "Picture fault at 3 s: x"), (2, "The viewer: she is alone. Do: y"), (3, "z"), (4, "w")]
        got = SI.still(None, film, rows, dict(remarks={"1": "still there", "2": {"now": "no, still there"}, "3": {"now": "not cured"}})); self.assertFalse(SI.still(None, {}, rows[:1], dict(remarks={"1": "cured, the man still stands there"}))); self.assertEqual(len(got), 3); self.assertIn("You had answered: she must look alone here. If that is why you left it, and it still holds, leave it", got[1]); self.assertNotIn("You had answered", got[0])
        self.assertEqual(film["cures"], [{"cured": 0, "still there": 3, "not in these stills": 0, "no answer": 1, "after": 1}], "silence is no verdict, and is counted as silence")
        SI.answers(NS(build=dict(cure_check=True)), film, [dict(n=1, answer="done"), dict(answer="x"), "y", dict(n="3", answer="")]); self.assertEqual(film["own"], {"1": "done."})

    def test_in_a_film_the_writers_own_answer_stands_behind_what_is_still_there(self):
        class Leaves(TL.Plan):
            def ask(self_, role, film, prompt, need, **how):
                if role == "eyes marker": self_.calls.append(role); return dict(faults=[], remarks={"1": {"now": "still there", "saw": "x"}})
                return super().ask(role, film, prompt, need, **how)
        machine(self); self.timed(); st = Leaves(views=[{"fault"}, set()], redo="done"); b, out = self.sit(st, dict(ON, cure_check=True)); self.assertEqual(out["made"], 1)
        self.assertIn("You had answered: left on purpose. If that is why you left it", next(p for r, p in st.got if r == "shots check"))

    def test_every_beat_with_a_still_is_described_and_a_moment_is_found_again_after_new_times(self):
        old = [dict(n=1, start_s=0, end_s=10), dict(n=2, start_s=10, end_s=20)]; new = [dict(n=1, start_s=0, end_s=5, show="x"), dict(n=2, start_s=5, end_s=15, show="y")]
        self.assertEqual((SI.now_at(15, old, new), SI.now_at(4, old, new), SI.now_at(15, None, new), SI.now_at(15, old, new[:1])), (10, 2, 15, None)); self.assertEqual(SI.shown([(1, "Picture fault at 15 s: x")], new, 450, [], old=old), [300])
        beats = [dict(n=i, start_s=(i - 1) * 4, end_s=i * 4, show=f"what beat {i} shows", say="") for i in (1, 2, 3)]; asked = []; film = dict(slot="ig-01", redone_for="1. Picture fault at 9 s: x", seen=[])
        b = NS(build=dict(cure_check=True), jobs=NS(ask=lambda role, k, prompt, need, **how: asked.append(prompt) or (dict(opened="yes", pictures={"1s": {}}) if role == "eyes" else dict(faults=[]))), note=lambda *a, **k: None)
        with patch.object(F, "bare", lambda *a, **k: ["still-1.jpg"]): R.eyes(b, film, safe.ROOM, 360, beats, only=[1])
        self.assertIn("what beat 1 shows", asked[-1]); self.assertIn("what beat 3 shows", asked[-1]); self.assertNotIn("what beat 2 shows", asked[-1])

    def test_the_strangers_see_the_changed_beats_also_when_the_last_one_is_not_among_them(self):
        beats = [dict(n=i, start_s=(i - 1) * 4, end_s=i * 4) for i in range(1, 11)]; some = beats[1:3]
        self.assertEqual([round(f / 30, 1) for f in R.moments(some, 1200, whole=beats)], [6.0, 7.7, 10.0, 11.7]); self.assertGreater(max(R.moments(some, 1200)), 900, "as it is without the switch: pictures from all over the film")
        self.assertGreater(max(R.moments(some, 900, whole=beats)), 700, "a film that was really drawn shorter gets them spread, as ever")

    def test_without_the_switch_the_marker_is_asked_as_ever(self):
        st, b, shown, frames = self.go({}, build={}); self.assertFalse([p for p in shown if "WERE MENDED BEFORE" in p]); self.assertNotIn("cures", b.mine[0])

    def test_the_stills_are_also_taken_at_the_seconds_a_remark_names(self):
        beats = [dict(n=1, start_s=0, end_s=10, show="x"), dict(n=2, start_s=10, end_s=20, show="y")]
        self.assertEqual(SI.shown([(1, "Picture fault at 2 s: x"), (2, "The viewer: slow. Where: Beat 2, 12 to 14 s. Do: y"), (3, "no second")], beats, 600, [150, 290]), [60, 150, 290, 390]); self.assertEqual(SI.shown([(1, "Picture fault at 5 s: x")], beats, 600, [150]), [150], "a moment that is shown already")
        self.assertEqual(len(SI.shown([(i, f"Picture fault at {i} s: x") for i in range(1, 20)], beats, 600, [])), 8); self.assertEqual(SI.shown([(1, "Picture fault at 90 s: x")], beats, 600, [1]), [1])


class Named(Films):
    def test_which_beats_a_remark_is_about(self):
        beats = [dict(n=i, start_s=(i - 1) * 5, end_s=i * 5) for i in range(1, 9)]
        for words, want in (("x: y. Where: Beats 2 and 3, 5 to 12 s. Do: as in beat 7", {2, 3}), ("x. Where: Beats 4 to 6, 15 to 28 s", {4, 5, 6}), ("x. Where: Beats 1, 3 and 5. Do: z", {1, 3, 5}), ("Picture fault at 12 s: z", {3}), ("at 31.0 s: a sausage", {7}), ("The viewer, dull: slow", set()), ("x. Where: Beat 40", set()), ("x. Where: Beat 3, 5 to 7 seconds", {3}), ("x. Where: Beats 6 to 8 and 2", {2, 6, 7, 8}), ("x. Where: Beats 4\u20135, 12\u201314 s", {4, 5})):
            self.assertEqual(SI.beats_of(words, beats), want, words)

    def test_the_one_look_is_told_to_look_at_all_and_send_only_what_has_a_reason(self):
        for on in (True, False):
            machine(self); self.timed(); st = TL.Plan(views=[{"fault"}, set()], look="change"); b, out = self.sit(st, dict(ON, one_look=True, named_beats=on)); prompt = next(p for r, p in st.got if r == "shots one look")
            self.assertEqual((out["made"], "SEND ONLY WHAT HAS A REASON. Look at the whole film" in prompt), (1, on)); self.assertEqual("is about beat 2" in prompt, on); self.assertIn("three shots", prompt.lower(), "the director's look stays"); self.again(b)


    def test_a_remark_that_names_no_beat_is_never_told_away(self):
        beats = [dict(n=i, start_s=(i - 1) * 5, end_s=i * 5) for i in range(1, 9)]; b = NS(build=dict(named_beats=True)); say = lambda fix: SI.reasons(b, dict(beats=beats), fix)
        both = say("1. Nobody can tell what is going on: who is he?\n2. The story felt stopped in the middle\n3. Picture fault at 12 s: his hand"); self.assertIn("is about beat 3. Remark 1, 2 name no beat and may be about the whole story: send every beat that needs to change for them.", both)
        self.assertNotIn("name no beat", say("1. Picture fault at 12 s: his hand")); self.assertIn("Remark 1 names no beat", say("1. The story felt stopped in the middle")); self.assertEqual(SI.reasons(NS(build={}), dict(beats=beats), "1. x"), "")


class Safe(Films):
    """A check never costs a film, never undoes itself, and what is never allowed never slips out on two new viewers' word."""

    def test_a_correction_for_the_gate_that_breaks_the_player_gives_way_to_the_list_before_it(self):
        n = []; roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]
        def measure(*a, **k): n.append(1); return "The player crashed" if len(n) == 3 else ""  # it plays, it plays, and the second correction breaks it
        class Writer(TL.Plan):
            def run(self_, role, film, prompt, **how):
                if role == "shots repair": self_.tick(role); self_.calls.append(role); beat = json.loads(json.dumps(TS.SHOTS["beats"][0])); beat["cam"][0]["room"] = 1.1 + len(n) / 10; return json.dumps({"beats": [beat]}), "s"
                return super().run(role, film, prompt, **how)
        machine(self); self.timed(); st = Writer()
        with patch.object(SI, "mapped", lambda way: roof), patch.object(F, "measure", measure): b, out = self.sit(st, dict(ON, view_gate=True))
        self.assertEqual((out["made"], b.mine[0]["tries"]), (1, 1), "the film is not lost over a check"); self.assertIn("the list before it goes on", (b.dir / "faults.jsonl").read_text(encoding="utf-8")); self.assertNotIn("1.3", json.dumps(json.loads((b.folder(b.mine[0]) / "desk/shots.json").read_text(encoding="utf-8"))["beats"][0]["cam"][0]))

    def test_the_check_after_a_mending_never_tells_the_writer_to_undo_a_repair(self):
        way = NS(B=NS(build=dict(view_gate=True)), film=dict(redone=[2], redone_for="1. x")); SI.also(way, dict(beats=[dict(n=1), dict(n=2), "junk"])); self.assertEqual(way.film["redone"], [1, 2])
        for film, build in ((dict(), dict(view_gate=True)), (dict(redone=[2], redone_for="1. x"), {})): was = dict(film); SI.also(NS(B=NS(build=build), film=film), dict(beats=[dict(n=1)])); self.assertEqual(film, was)

    def test_in_a_film_a_beat_the_gate_had_mended_is_checked_as_a_change_that_was_asked_for(self):
        roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]; n = []
        class Writer(TL.Plan):
            def run(self_, role, film, prompt, **how):
                beat = lambda i: json.loads(json.dumps(TS.SHOTS["beats"][i]))
                if role in ("shots redo", "shots repair"):
                    self_.tick(role); self_.got.append((role, prompt)); self_.calls.append(role); one = beat(1 if role == "shots redo" else 0); one["cam"][0]["room"] = 1.2; return json.dumps({"beats": [one]}), "s"
                return super().run(role, film, prompt, **how)
        def mapped(way): n.append(1); return roof if len(n) == 2 else []  # the list as the mending left it
        machine(self); self.timed(); st = Writer(views=[{"fault"}, set()])
        with patch.object(SI, "mapped", mapped): b, out = self.sit(st, dict(ON, view_gate=True))
        self.assertEqual(out["made"], 1); self.assertIn("You changed beat 1, 2, because viewers said this", next(p for r, p in st.got if r == "shots check"))

    def test_two_maps_that_fail_are_enough_for_a_batch(self):
        n = []; b = NS(build=dict(view_gate=True), note=lambda *a, **k: None)
        def broken(way): n.append(1); raise ValueError("no browser")
        with patch.object(SI, "mapped", broken):
            for i in range(5): SI.gate(NS(B=b, film={}, shots=dict(beats=[i]), script=dict(beats=[]), desk=Path("nowhere/desk"), key="x"))
        self.assertEqual(len(n), 2)

    def test_a_list_that_left_the_build_is_known_and_the_one_look_begins_with_what_the_viewers_saw(self):
        roof = [row(0, flat=.95, theirs=0), row(12, flat=.95, theirs=0)]; n = []; asked = []
        class Writer(TL.Plan):
            def run(self_, role, film, prompt, **how):
                if role == "shots repair": asked.append(self_.viewing); beat = json.loads(json.dumps(TS.SHOTS["beats"][0])); beat["cam"][0]["room"] = 1.1 + len(asked) / 10; self_.tick(role); self_.calls.append(role); return json.dumps({"beats": [beat]}), "s"
                return super().run(role, film, prompt, **how)
        machine(self); self.timed(); st = Writer(views=[{"fault"}, set()], look="done")
        with patch.object(SI, "mapped", lambda way: n.append(1) or roof): b, out = self.sit(st, dict(ON, view_gate=True, one_look=True))
        self.assertEqual(out["made"], 1); before = st.calls[:st.calls.index("shots one look")]; self.assertEqual(before.count("shots repair"), 2, "twice before the first viewing, and not again between the viewers and the look")

    def film(self, views, answer=([], True), again=False, st=None, build=ON, **k):
        """answer: what the one reader says who is asked whether it is gone, or a list of answers (an exception is raised)."""
        asked = []; rest = list(answer) if isinstance(answer, list) else None
        def reader(jobs, film, video, beats, faults, end=None):
            asked.append((Path(video).name, list(faults), len(json.loads(st.state.read_text(encoding="utf-8"))["films"]["ig-01"]["seen"]))); got = (rest.pop(0) if rest else ([], True)) if rest is not None else answer
            if isinstance(got, Exception): raise got
            return ([x for x in faults] if got[0] == "all" else got[0], got[1])
        if not again: machine(self); self.timed(); st = TL.Plan(views=views, **k)
        with patch.object(SI, "asked_again", reader): b, out = self.sit(st, build, again)
        return st, b, out, asked

    def test_one_reader_is_asked_whether_something_never_allowed_is_really_gone(self):
        """Strangers saw a child, the writer changed something else, new viewers did not mention it: until 27 Dec 2026 it went out without a word."""
        st, b, out, asked = self.film([{"child"}, set()]); self.assertEqual((out["made"], len(asked), b.mine[0]["redo"]), (1, 1, 1)); self.assertEqual(asked[0][0], "video-1.mp4"); self.assertIn("looks under 18", asked[0][1][0]); self.assertIn("1 of 1 gone", (b.dir / "decisions.jsonl").read_text(encoding="utf-8")); self.assertNotIn("forbidden", b.mine[0]); self.again(b)
        st, b, out, asked = self.film([{"child"}, set(), set()], answer=[("all", True)]); film = b.mine[0]; self.assertEqual((out["made"], film["redo"], film["tries"]), (1, 2, 1), "still there: mended once more, and then it is gone"); self.assertTrue(V.broken(film["seen"][1]["found"])); self.assertFalse(V.broken(film["seen"][2]["found"])); self.assertEqual(self.out[-1], "video-2.mp4"); self.again(b)
        st, b, out, asked = self.film([{"fault"}, set()]); self.assertEqual((out["made"], asked), (1, []), "nobody is asked in a film without such a thing"); self.again(b)
        st, b, out, asked = self.film([{"child"}, {"child"}, set()]); self.assertEqual([x[0] for x in asked], ["video-2.mp4"], "viewers who say it themselves need nobody to ask")

    def test_an_unsure_reader_never_holds_a_film_for_ever_and_nobody_to_look_pauses_it(self):
        st, b, out, asked = self.film([{"child"}] + [set()] * 20, answer=("all", True)); film = b.mine[0]; self.assertLessEqual(len(asked), 12); self.assertEqual(out["state"], "DONE"); self.assertGreater(film["tries"], 1, "mended its usual number of times, then the next idea"); self.again(b)
        st, b, out, asked = self.film([{"child"}, set()], answer=("all", False)); self.assertEqual((out["made"], len(asked), b.mine[0]["tries"]), (0, 2, 1), "nobody could look, asked twice: the batch pauses and no idea is thrown away"); n = st.calls.count("viewer")
        st, b, out, asked = self.film(None, again=True, st=st); self.assertEqual((out["made"], len(asked), st.calls.count("viewer")), (1, 1, n), "the same command again: it is looked at then")

    def test_a_reader_who_can_never_look_does_not_hold_the_batch_for_ever(self):
        st, b, out, asked = self.film([{"child"}] + [set()] * 20, answer=("all", False)); starts = 1
        while out["state"] == "PAUSED" and starts < 9: st, b, out, asked = self.film(None, again=True, st=st, answer=("all", False)); starts += 1; film = b.mine[0]
        self.assertTrue(starts < 9, "a reader who can never look does not hold the batch for ever"); self.assertGreater(film["tries"] + film["redo"], 1)

    def test_nobody_to_look_pauses_twice_at_most_and_not_at_all_when_the_film_is_mended_anyway(self):
        kid, tents = "Never allowed, a character who looks under 18: a boy", "Never allowed, a promise that is not true: tents"; notes = []; can = [False]; b = NS(jobs=None, note=lambda *a, **k: notes.append(k), save=lambda: None)
        def see(film, way, n, *said): way.shots = {"a": n}; film.setdefault("seen", []).append(dict(video="v.mp4", found=[])); return M.texts(SI.gone(b, film, way, [M.record(x) for x in said], [dict(say="x")], safe.ROOM))
        with patch.object(SI, "asked_again", lambda jobs, film, video, beats, faults, end=None: ([], True) if can[0] else (film.update(not_looked="no pictures") or list(faults), False)):
            way = NS(); film = {}; see(film, way, 1, kid); self.assertEqual(see(film, way, 2, tents), [tents, kid], "mended in any case: no pause, and the old thing goes on the list too"); self.assertIn("Nobody could look, so it counts as still there: no pictures", notes[-1]["reason"])
            film = {}; see(film, way, 1, kid)
            for _ in range(2):
                with self.assertRaises(J.Limit): see(film, way, 2)
            self.assertEqual(see(film, way, 2), [kid]); self.assertEqual(see(film, way, 3), [kid], "the next version of that film does not pause the batch again")
            can[0] = True; self.assertEqual(see(film, way, 4), []); can[0] = False; see(film, way, 5, kid)
            with self.assertRaises(J.Limit): see(film, way, 6)  # somebody had looked in between: it begins anew

    def test_a_version_nobody_was_asked_about_never_looks_sound_to_whatever_picks_one(self):
        st, b, out, asked = self.film([{"child"}, set(), set()], answer=[J.Limit("the plan's limit", "plan")]); seen = json.loads(st.state.read_text(encoding="utf-8"))["films"]["ig-01"]["seen"]
        self.assertTrue(V.broken(seen[-1]["found"]), "a rescue, or a choice between versions, goes by this"); self.assertEqual(len(seen[-1]["open"]), 1); self.assertNotIn("sure", seen[-1])
        st, b, out, asked = self.film(None, again=True, st=st); one = b.mine[0]["seen"][1]; self.assertEqual((out["made"], V.broken(one["found"]), "open" in one, one["sure"]), (1, [], False, True))

    def test_a_limit_or_a_kill_in_that_very_job_asks_again_and_loses_nothing(self):
        for build in (ON, dict(ON, one_look=True, view_gate=False)):
            st, b, out, asked = self.film([{"child"}, set(), set()], answer=[J.Limit("the plan's limit", "plan")], build=build); self.assertEqual((out["made"], asked[0][2]), (0, 2), "the viewing was saved before anybody was asked"); n = st.calls.count("viewer")
            st, b, out, asked = self.film(None, again=True, st=st, build=build); self.assertEqual((out["made"], len(asked), st.calls.count("viewer")), (1, 1, n), "asked again, and the film is not watched again for it"); self.again(b)

    def test_what_holds_and_what_clears(self):
        kid, no, name = "Never allowed, a character who looks under 18: a boy", "Never allowed, a promise that is not true: at 3 s a viewer expects tents", "Never allowed, the brand name can never be read whole: x"; asked = []
        def reader(jobs, film, video, beats, faults, end=None): asked.append(list(faults)); return [], True
        b = NS(jobs=None, note=lambda *a, **k: None, save=lambda: None); one = [dict(say="x")]
        def see(film, way, *said, words=one): film.setdefault("seen", []).append(dict(video=f"video-{len(film['seen'])}.mp4" if film.get("seen") else "video-0.mp4", found=[])); got = M.texts(SI.gone(b, film, way, [M.record(x) for x in said], words, safe.ROOM)); one = film["seen"][-1]; self.assertTrue(not one.get("sure") or M.texts(one["found"]) == got, "what was decided is saved with the version: a stop right after it decides nothing else"); return got
        with patch.object(SI, "asked_again", reader):
            way = NS(shots={"a": 1}); film = {}; see(film, way, kid, no); self.assertEqual(see(film, way), [kid, no], "the same list and words: both still stand"); self.assertEqual(asked, [])
            self.assertEqual(see(film, way, words=[dict(say="y")]), [kid], "other words: the promise is asked about, the child in the same pictures is not"); self.assertEqual(asked, [[no]])
            way.shots = {"a": 2}; self.assertEqual(see(film, way), []); self.assertEqual((asked[-1], "forbidden" in film), ([kid], False)); self.assertEqual(see(film, way), [], "gone is gone"); self.assertEqual(len(asked), 2)
            film = {}; see(film, way, name); self.assertEqual((see(film, way), "forbidden" in film), ([], False), "one viewer who read the name proves that it can be read")
            can, mouse = "Never allowed, another brand or a famous character: a can of cola", "Never allowed, another brand or a famous character: a mouse"; way.shots = {"b": 1}; film = {}; see(film, way, can); way.shots = {"b": 2}; n = len(asked)
            self.assertEqual((see(film, way, mouse), asked[n:]), ([mouse], [[can]]), "the viewers named another thing of the same kind: the first one is not forgotten over it, it is asked about"); way.shots = {"b": 3}; self.assertEqual(see(film, way), []); self.assertEqual(asked[-1], [mouse])
            self.assertTrue(film["seen"][-1]["sure"]); film = {}; see(film, None, kid); self.assertEqual(see(film, None), []); self.assertEqual(asked[-1], [kid], "a coded film has no list to compare: somebody looks")
            film = {}; see(film, way, kid); film["seen"].append(dict(video="video-1.mp4", found=[])); got = SI.gone(b, film, way, [M.record(V.UNSEEN)], one, safe.ROOM); self.assertEqual(M.texts(got), [V.UNSEEN], "nobody watched it: that is told, and nothing is decided")
            film = {}; see(film, way, kid); way.shots = {"a": 3}; see(film, way); n = len(asked); SI.gone(b, film, way, [], one, safe.ROOM); self.assertEqual(len(asked), n, "a version is asked about once")


class New(unittest.TestCase):
    def test_a_new_idea_starts_with_none_of_it(self):
        film = dict(mapped="x", meant=["a"], cures=[1], forbidden={}, own={}); V.fresh(film); self.assertEqual(film, {})


if __name__ == "__main__":
    unittest.main()
