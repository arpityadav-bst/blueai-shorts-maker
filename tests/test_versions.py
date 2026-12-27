"""Which version of a film goes out, and what happens to wishes and remarks that came late."""
import json, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_batch as T  # the stand-in machine and its helpers. Never its class by name: its tests would all run here once more
from test_batch import J, Stand, batch


class VersionsTest(unittest.TestCase):
    setUp, go = T.BatchTest.setUp, T.BatchTest.go

    def test_an_older_version_goes_out_only_when_two_of_three_saw_both_and_say_so(self):
        """24 Dec: the count of small remarks sent out three films without their last mending."""
        import batch_judge as V
        b, out = self.go(Stand()); film = next(iter(b.s["films"].values())); att = b.folder(film); looked = []
        for name in ("a", "b"): (att / name).write_bytes(b"film")
        old = dict(video="a", found=[], sent=True, long=1); new = dict(video="b", found=["Picture fault at 1 s: x", "Picture fault at 2 s: y"], sent=True, long=1); film = dict(film, seen=[old, new])
        self.assertIs(V.best(film["seen"]), old)
        def sheets(video, folder, *a): folder.mkdir(parents=True); (folder / "words.md").write_text("w"); looked.append(1); return dict(clip=["clip-1.jpg", "words.md"])
        def says(*wants):  # what each of the three really prefers, whichever letter it was shown under
            left = list(wants)
            def ask(role, slot, prompt, need, **how):
                want = left.pop(); first = "a" if prompt.index("a/clip-1") < prompt.index("b/clip-1") else "b"
                if want is None: raise J.Fault("no answer")
                return dict(opened="yes", better="A" if want == first else "B", why="clearer")
            return ask
        with patch.object(batch.F, "sheets", sheets), patch("batch_ask.still", lambda *a, **k: ([], True)):  # the older drawing was looked at for what broke the newer one, and does not hold it (tests/test_carried.py)
            for wants, want in ((("a", "a", "b"), old), (("b", "b", "a"), new), (("a", None, "b"), new), ((None, None, None), new), (("a", None, None), old)):
                with patch.object(b.jobs, "ask", says(*wants)): self.assertIs(V.chosen(b, film), want, wants)
            n = len(looked); bad = dict(new, found=[V.C.LOST + ": who?"]); self.assertIs(V.chosen(b, dict(film, seen=[old, bad])), old); self.assertIs(V.chosen(b, dict(film, seen=[new, old])), old)
            self.assertEqual(len(looked), n, "a broken newest version, or a newest one that is also the best, needs nobody to look")

    def test_what_was_seen_but_not_mended_yet_is_mended_without_watching_again(self):
        """24 Dec: three films went out with real faults because two mendings were used up. One more is allowed for a weighty remark, and a stop never costs a look."""
        b, out = self.go(Stand()); import batch_judge as V
        slot, film = next((k, f) for k, f in b.s["films"].items() if f["way"] == "code"); att = b.folder(film); video = film["seen"][-1]["video"]
        (att / video).write_bytes(b"film"); self.assertIsNone(V.owed(dict(film, redo=len(film["seen"])), att, True)); self.assertIsNone(V.owed(film, att, False))
        self.assertEqual(V.owed(dict(film, redo=0), att, True), film["seen"][-1]); self.assertIsNone(V.owed(dict(film, redo=0, seen=[]), att, True))
        self.assertTrue(V.weighty(["Picture fault at 3 s: x"]) and V.weighty(["Said again by another viewer, dull: x"]) and V.weighty([V.MISSED])); self.assertFalse(V.weighty(["The viewer, dull: x"]))
        fault = "Picture fault at 3 s: the jacket covers his mouth"; path = b.dir / "state.json"; state = json.loads(path.read_text(encoding="utf-8")); n = len(film["seen"])
        state["films"][slot].update(state="build", redo=n - 1); state["films"][slot]["seen"][-1].update(found=[fault], sent=True); path.write_text(json.dumps(state), encoding="utf-8")
        asked = []
        def weigh(batch, f, told, again): asked.append((list(told), again)); return told if again and told else []
        stand = Stand(); b2 = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b2.s["films"].values()
        with patch.object(V, "weigh", weigh): out2 = b2.go()
        got = b2.s["films"][slot]; self.assertEqual(out2["state"], "DONE", out2); self.assertEqual(got["title"], film["title"]); self.assertGreater(len(got["seen"]), n)
        said = [json.loads(x) for x in (b2.dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(d["film"] == slot and d.get("found") == [fault] and d["decision"] == "fix" for d in said), "the remark from before the stop was mended, and nobody watched the old version again")

    def test_a_film_that_was_really_drawn_can_be_changed(self):
        """Its videos were moved under a name that wiped out the old telling: `change` broke half way, and no test had a video."""
        b, out = self.go(Stand()); import batch_judge as V
        slot, film = next((k, f) for k, f in b.s["films"].items() if f["way"] == "code"); here = b.dir / slot / "t1"; (here / "desk").mkdir(parents=True, exist_ok=True); (here / "video-0.mp4").write_bytes(b"film")
        with patch.object(J, "HOME", b.root.parents[1]): V.asked_for(b.root.name, slot, "a clearer question", words=True)
        got = json.loads((b.dir / "state.json").read_text(encoding="utf-8"))["films"][slot]
        self.assertEqual(got["was"]["had"]["title"], film["title"]); self.assertEqual(got["sound"]["title"], film["title"]); self.assertTrue((here / "before-1/video-0.mp4").is_file())

    def test_a_finished_film_can_get_the_real_place_as_its_last_picture_afterwards(self):
        """24 Dec, the owner: why did we remove the ending of real footage? we dont have to be so accurate all the time."""
        b, out = self.go(Stand()); import batch_judge as V, endcard, core
        slot, film = next((k, f) for k, f in b.s["films"].items() if f["way"] == "code"); done = b.root / "films" / f"{slot}.mp4"; done.write_bytes(b"drawn"); b.folder(film).mkdir(parents=True, exist_ok=True); joined = []
        def land(video, clip, brand, kind="", *a, out=None, **k): name = Path(clip).name; joined.append((Path(video).read_bytes(), name)); Path(out).write_bytes(b"drawn+" + name.encode()); return 33.0
        real = batch.Batch
        def with_clips(*a, **k): got = real(*a, **k); got.clips = {p: dict(pool=dict(file="pool"), night=dict(file="night")) for p in got.photos}; return got
        with patch.object(batch, "Batch", with_clips), patch.object(endcard, "land", land):
            with self.assertRaisesRegex(ValueError, "pool, night"): V.land("t1", slot, "beach")
            V.land("t1", slot, "pool"); V.land("t1", slot, "night")
        self.assertEqual(joined, [(b"drawn", "pool"), (b"drawn", "night")], "a second clip takes the place of the first, never behind it")
        got = core.read(b.root / "batch/state.json")["films"][slot]; self.assertEqual((got["lands_on"], got["landed"], got["seconds"]), ("night", True, 33.0))

    def test_the_report_says_how_much_was_understood_and_who_the_viewers_are(self):
        b, out = self.go(Stand()); text = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertIn("a stranger understood 100%", text); self.assertIn("AI readers", text)

    def test_two_wishes_for_one_film_both_reach_its_writer(self):
        """The audit of 24 Dec: a second wish erased the first, or was given to whoever draws, who then drew an old script."""
        b, out = self.go(Stand()); import batch_judge as V
        slot, film = next((k, f) for k, f in b.s["films"].items() if f["way"] == "code"); (b.dir / slot / "t1/desk").mkdir(parents=True, exist_ok=True); path = b.dir / "state.json"
        now = lambda: json.loads(path.read_text(encoding="utf-8"))["films"][slot]; had = now()
        with patch.object(J, "HOME", b.root.parents[1]):
            V.asked_for(b.root.name, slot, "a narrator", voice="none", speed=1.0); V.asked_for(b.root.name, slot, "a bigger duck")
        got = now(); self.assertEqual((got["state"], got["speed"], got["idea"]["words"], got["voice_by"]), ("script", 1.0, "none", "the person"))
        for x in ("a narrator", "a bigger duck"): self.assertTrue(x in got["wish"] and x in got["rework"] and x in got["note"], x)
        self.assertEqual((got["sound"]["idea"], got["sound"]["speed"]), (had["idea"], None), "the telling from before is kept whole")
        broken = [V.C.LOST + ": who?"]; got["fixes"] = 1; V.script(got, broken); self.assertIn("bigger duck", got["wish"], "a script that cannot be used did not carry out the wish")
        V.give_a_voice(b, got, broken); self.assertEqual(got["idea"]["words"], "none", "what a person asked for is not changed by a rule")
        self.assertTrue(V.back(got)); self.assertNotIn("speed", got); self.assertEqual(got["idea"], had["idea"]); self.assertIn("could not be written", got["doubts"][0])
        fresh = dict(had, sound=None); fresh.pop("sound"); V.script(fresh, []); self.assertNotIn("wish", fresh)

