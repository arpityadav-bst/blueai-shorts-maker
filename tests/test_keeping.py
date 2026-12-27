"""Every watched version is kept whole, an older one that goes out brings its beats, voice and desk back, and a finished film can be looked at anew."""
import json, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe
import test_batch as TB, test_shots as TS
from test_batch import J, Stand, batch, machine
import batch_judge as V, batch_tools as X, batch_versions as VS, core, ledger


class Drawer(Stand):
    """Writes a scene and its length the way a scene writer does: longer at first, shorter after the mending."""
    def __init__(self, home, **more): super().__init__(**more); self.home, self.told, self.n_drawn = home, [], 0

    def run(self, role, film, prompt, **how):
        self.told.append((role, prompt, how.get("resume")))
        if role.startswith("scene") and role != "scene look" and film in self.films_by():
            self.n_drawn += 1; desk = Path(how["folder"]); desk.mkdir(parents=True, exist_ok=True)
            (desk / "scene.tsx").write_text(f"scene {self.n_drawn}", encoding="utf-8"); (desk / "frames.json").write_text(json.dumps(dict(frames=900 - 50 * self.n_drawn)), encoding="utf-8"); (desk / "cues.json").write_text(str(self.n_drawn), encoding="utf-8")
            if role == "scene redo": self.films_by()[film]["beats"][-1]["show"] = "mended"; (desk / "late.txt").write_text("x"); (desk / "shots.json").write_text("added later")
        text, session = super().run(role, film, prompt, **how); return text, session or "s"

    def films_by(self): return {f["slot"]: f for f in self.films()}


def voiced(test):
    """The stand-in voice leaves its two files, another one each time."""
    n = []
    def voice(folder, *a, **k): n.append(1); (folder / "voice.wav").write_bytes(b"voice %d" % len(n)); (folder / "voice.json").write_text("{}", encoding="utf-8")
    p = patch.object(batch.F, "voice", voice); p.start(); test.addCleanup(p.stop)


class Coded(unittest.TestCase):
    setUp = TB.BatchTest.setUp

    def made(self, **more):
        machine(self); voiced(self); stand = Drawer(self.home, **more); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        return b, stand, b.go()

    def test_an_older_version_that_wins_brings_its_beats_voice_and_desk_back(self):
        with patch.object(V, "chosen", lambda b, film: film["seen"][0]):
            b, stand, out = self.made(bad_films=["ig-01"])
        film = b.s["films"]["ig-01"]; att = b.folder(film); self.assertEqual((out["made"], [v["video"] for v in film["seen"]]), (1, ["video-0.mp4", "video-1.mp4"]))
        for n, v in enumerate(film["seen"]):
            home, had = VS.whole(att, n); self.assertEqual((had["frames"], had["video"]), (v["frames"], v["video"])); self.assertTrue((home / "voice.wav").is_file())
        self.assertNotEqual(film["seen"][0]["frames"], film["seen"][1]["frames"], "the mending changed its length")
        same = lambda n, name: (att / "desk" / name).read_bytes() == (att / "versions" / str(n) / "desk" / name).read_bytes()
        self.assertTrue(all(same(0, x) for x in ("scene.tsx", "frames.json", "cues.json"))); self.assertFalse(same(1, "scene.tsx")); self.assertFalse((att / "desk/shots.json").is_file(), "a file only the later version had is gone")
        self.assertNotEqual(film["beats"][-1]["show"], "mended"); self.assertEqual(VS.whole(att, 1)[1]["beats"][-1]["show"], "mended"); self.assertIsNone(film["session"], "its writer remembers the later film")
        self.assertTrue((att / "desk/late.txt").is_file(), "only what belongs to a version is touched")

    def test_the_voice_of_an_older_version_comes_back(self):
        b, stand, out = self.made(); film = b.s["films"]["ig-01"]; att = b.folder(film); old = (att / "voice.wav").read_bytes()
        self.assertFalse(VS.restore(att, film, "video-0.mp4")); self.assertTrue(film["session"], "nothing was different, so its writer stays")
        (att / "voice.wav").write_bytes(b"another"); self.assertTrue(VS.restore(att, film, "video-0.mp4")); self.assertEqual((att / "voice.wav").read_bytes(), old)
        film["own_waits"] = 1; VS.restore(att, film, "video-0.mp4"); self.assertNotIn("own_waits", film, "a version from before the wish")
        self.assertFalse(VS.restore(att, film, "video-7.mp4"), "a version from before versions were kept changes nothing")

    def test_numbers_count_on_over_a_change_and_a_failed_change_gives_everything_back(self):
        b, stand, out = self.made(); film = b.s["films"]["ig-01"]; att = b.folder(film); (att / "video-0.mp4").write_bytes(b"film"); (b.root / "films/ig-01.mp4").write_bytes(b"film"); voice, scene = (att / "voice.wav").read_bytes(), (att / "desk/scene.tsx").read_bytes()
        with patch.object(J, "HOME", self.home): V.asked_for("t1", "ig-01", "funnier")
        again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine; now = again.s["films"]["ig-01"]
        self.assertEqual((VS.following(att, now), now["seen"]), (1, [])); self.assertTrue((att / "before-1/video-0.mp4").is_file() and (att / "before-1/voice.wav").is_file())
        now["was"]["had"]["session"] = None; now["session"] = "who drew the change that failed"
        (att / "voice.wav").write_bytes(b"another"); (att / "desk/scene.tsx").write_text("half done"); self.assertTrue(V.rescue(again, now, "it broke")); self.assertIsNone(now["session"])
        self.assertEqual(((att / "voice.wav").read_bytes(), (att / "desk/scene.tsx").read_bytes(), now["state"]), (voice, scene, "done")); self.assertIn("could not be made", now["remarks"][0]["text"])
        with patch.object(J, "HOME", self.home): V.asked_for("t1", "ig-01", "funnier")
        third = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: third.mine; third.go(); self.assertEqual([v["video"] for v in third.s["films"]["ig-01"]["seen"]], ["video-1.mp4"]); self.assertTrue(VS.whole(att, 0)[0] and VS.whole(att, 1)[0])

    def test_a_coded_film_looked_at_anew_stays_coded_and_goes_first_to_its_viewers(self):
        b, stand, out = self.made(); film = b.s["films"]["ig-01"]; att = b.folder(film); scene = (att / "desk/scene.tsx").read_bytes(); old = list(film["seen"]); film["redo"] = 2; b.save()
        got = X.reviewed(b, film, att); self.assertEqual((got["state"], film["state"], film["redo"], film["seen"], film["seen_before"], film["way"]), ("REVIEW NOTED", "build", 0, [], old, "code")); self.assertNotIn("session", film)
        self.assertEqual((att / "desk/scene.tsx").read_bytes(), scene)
        stand = Drawer(self.home, bad_films=["ig-01"]); again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine; self.assertEqual(again.go()["made"], 1)
        now = again.s["films"]["ig-01"]; told = [x for x in stand.told if x[0].startswith("scene")]; roles = [x[0] for x in told]; self.assertNotIn("scene", roles); self.assertEqual(roles[0], "scene redo", "nobody drew or looked at it before its viewers did")
        role, prompt, session = told[0]; self.assertIsNone(session)
        for x in ("RULES.md", "script.json", "PARTS.md", "scene.tsx", "frames.json", "Change only what the remarks"): self.assertIn(x, prompt)
        self.assertEqual([v["video"] for v in now["seen"]], ["video-1.mp4", "video-2.mp4"]); self.assertEqual((now["way"], len(now["seen_before"])), ("code", len(old))); self.assertNotIn("review", now); self.assertNotIn("was", now)

    def test_a_second_look_that_fails_gives_the_finished_film_back(self):
        b, stand, out = self.made(); film = b.s["films"]["ig-01"]; att = b.folder(film); title, idea = film["title"], film["idea"]; X.reviewed(b, film, att)
        with patch.object(batch.F, "stage", side_effect=J.Fault("it does not build")):
            again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine; self.assertEqual(again.go()["made"], 1)
        now = again.s["films"]["ig-01"]; self.assertEqual((now["title"], now["idea"], now["tries"], now["state"]), (title, idea, 1, "done")); self.assertIn("looked at anew", now["remarks"][0]["text"]); self.assertNotIn("review", now)


class Played(unittest.TestCase):
    setUp, timed, ready = TS.PlayedTest.setUp, TS.PlayedTest.timed, TS.PlayedTest.ready

    def made(self, stand, **build):
        TS.machine(self); self.timed(); voiced(self); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); self.assertEqual(b.go()["made"], 1); return b

    def second(self, stand, **build):
        path = self.home / "runs/t1/batch.json"; core.write_json(path, dict(core.read(path), build=build), replace=True)
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.assertEqual(b.go()["made"], 1); return b.s["films"]["ig-01"], b

    def listener(self, **more):
        said = []
        class Listens(TS.Shooter):
            def run(self, role, film, prompt, **how): said.append((role, prompt, how.get("resume"))); return super().run(role, film, prompt, **how)
        return Listens(wrong=0, **more), said

    def test_a_played_film_keeps_its_shot_list_and_its_new_writer_gets_everything(self):
        b = self.made(TS.Shooter(wrong=0)); film = b.s["films"]["ig-01"]; att = b.folder(film); shots = (att / "desk/shots.json").read_bytes(); X.reviewed(b, film, att)
        self.assertEqual((film["redo"], film["seen"], film["way"], len(film["seen_before"])), (0, [], "player", 1)); self.assertNotIn("session", film); self.assertNotIn("dress", film); self.assertEqual((att / "desk/shots.json").read_bytes(), shots)
        stand, said = self.listener(bad_films=["ig-01"]); now, b2 = self.second(stand, life=1); wrote = [x for x in said if x[0].startswith("shots")]
        self.assertEqual(wrote[0][0], "shots redo", "its viewers come first, and nobody stages it anew"); self.assertIsNone(wrote[0][2])
        for x in (TS.SCRIPT["beats"][0]["say"], "HOW A SHOT LIST WORKS", "THE SHOT LIST AS IT STANDS", '"crate"', "THE JOB"): self.assertIn(x, wrote[0][1])
        self.assertTrue(all("THE SHOT LIST AS IT STANDS" not in x[1] and x[2] for x in wrote[1:]), "told once, then it is the same writer")
        self.assertEqual((core.read(att / "desk/play.json")["life"], core.read(att / "versions/0/desk/play.json")["life"]), (1, 0), "the run's switches now, the old ones in the version before")

    def test_played_builds_it_again_and_an_old_record_without_viewings_is_numbered_on(self):
        b = self.made(TS.Shooter(wrong=0)); film = b.s["films"]["ig-01"]; att = b.folder(film)
        for k in ("seen", "landed", "viewers", "dress"): film.pop(k, None)
        import shutil; shutil.rmtree(att / "versions")
        for n in range(3): (att / f"video-{n}.mp4").write_bytes(b"old")
        film.update(changed="x", first=False, plain="y"); X.reviewed(b, film, att, played=True)
        for k in ("changed", "first", "way", "plain", "session", "review"): self.assertNotIn(k, film)
        self.assertEqual((film["seen"], film["seen_before"], film["redo"]), ([], [], 0)); self.assertTrue(VS.whole(att, 2)[0])
        stand, said = self.listener(); now, b2 = self.second(stand); self.assertEqual([x[0] for x in said if x[0].startswith("shots")][0], "shots"); self.assertEqual(([v["video"] for v in now["seen"]], now["way"]), (["video-3.mp4"], "player")); self.assertTrue(all((att / f"video-{n}.mp4").read_bytes() == b"old" for n in range(3)))

    def test_what_cannot_be_looked_at_anew_says_why(self):
        b = self.made(TS.Shooter(wrong=0)); film = b.s["films"]["ig-01"]; att = b.folder(film)
        with self.assertRaisesRegex(ValueError, "bought clips"): X.reviewed(b, dict(film, way="clips"), att)
        (att / "desk/shots.json").unlink()
        with self.assertRaisesRegex(ValueError, "working files"): X.reviewed(b, film, att)
        (b.home(b.cards["ig-01"]) / "board.json").unlink()
        with self.assertRaisesRegex(ValueError, "no board"): X.reviewed(b, film, att, played=True)


class Tools(unittest.TestCase):
    def test_a_setting_waits_for_every_batch(self):
        import argparse
        with patch.object(X, "running", lambda: ["sunny-esc"]), self.assertRaisesRegex(ValueError, "sunny-esc"): X.setting(argparse.Namespace(run="t1", slot="x", parade=True, board=False, mend=False))

    def test_readers_see_both_orders_and_their_votes_are_turned_back(self):
        seen = []
        def ask(prompt, need, **how): seen.append(prompt.index("left.jpg") < prompt.index("right.jpg")); return dict(opened="yes", better="A" if prompt.index("left.jpg") < prompt.index("right.jpg") else "B", why="w")
        self.assertEqual([n for n, _ in V.votes(ask, safe.ROOM, ["left.jpg", "right.jpg"], [False, True, False])], [0, 0, 0]); self.assertEqual(sorted(seen), [False, True, True])
        self.assertIn("The words are the same in both: words.md.", V.SIDE.format(a="x", b="y", **V.SAME)); self.assertIn("two versions of the same short video", V.SIDE.format(a="x", b="y", **V.SAME))

    def test_a_switch_the_player_does_not_know_is_refused(self):
        with self.assertRaisesRegex(ValueError, "does not know"): X.knows("nosuchword")


if __name__ == "__main__":
    unittest.main(verbosity=2)
