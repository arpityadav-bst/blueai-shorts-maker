"""What becomes of one film in a batch: mended, replaced, changed by a person, kept. The stand-ins and the made up run stand in test_batch.py."""
import json, unittest
from pathlib import Path
from unittest.mock import patch
import safe
import test_batch as TB
from test_batch import batch, exactly, F, Fault, J, Limit, machine, seen, Stand, TemporaryDirectory, yes


class FilmsTest(TB.Case):
    def test_three_replaced_films_are_not_a_fault_of_the_skill(self):
        class Broken(Stand):
            def ask(self, role, film, prompt, need, **how):
                no = role == "viewer looks again" and film in self.bad_films; got = super().ask(role, film, prompt, need, **how)
                if no: got["child"] = "a small boy at 3 s"
                return got
        stand = Broken(bad_films=["ig-01"] * 9 + ["ig-02"] * 9 + ["yt-01"] * 9); b, out = self.go(stand)  # still there after the last cure too (26 Dec 2026: one more mending that only takes the thing out)
        self.assertEqual((out["state"], out["made"]), ("DONE", 3)); self.assertEqual({f["tries"] for f in b.s["films"].values()}, {2})
        self.assertFalse((b.dir / "faults.jsonl").is_file(), "a replaced film is the batch working as meant")

    def test_a_film_is_not_thrown_away_for_a_thing_that_can_be_left_out(self):
        """26 Dec 2026: a finished film was replaced, and its first drawing went out, for monkeys one mending had left in the picture."""
        told = []
        class Broken(Stand):
            def ask(self, role, film, prompt, need, **how):
                no = role == "viewer looks again" and film in self.bad_films; got = super().ask(role, film, prompt, need, **how)
                if no: got["child"] = "a small boy at 3 s"
                return got
            def run(self, role, film, prompt, **how):
                if role == "scene redo": told.append(prompt)
                return super().run(role, film, prompt, **how)
        stand = Broken(bad_films=["yt-01"] * 7); machine(self); b = batch.Batch("t1", lanes=1, jobs=stand, only=["yt-01"]); stand.films = lambda: b.mine; out = b.go(); film = b.mine[0]
        self.assertEqual((out["made"], film["tries"]), (1, 1), "the same idea: its last cure took the thing out")
        self.assertTrue(film["last_cure"]); self.assertFalse(batch.V.broken(film["seen"][-1]["found"]))
        self.assertIn("THIS MUST BE GONE", told[-1]); self.assertIn("a mending has already left it in", told[-1]); self.assertNotIn("already left it in", told[0])
        self.assertEqual(batch.V.urgent("The viewer: slow"), "The viewer: slow"); self.assertTrue(batch.V.removable(["Never allowed, x: y"])); self.assertFalse(batch.V.removable(["Never allowed, x", batch.V.C.LOST + ": who?"]))

    def test_a_script_the_checker_did_not_clear_is_not_built(self):
        class Vague(Stand):
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "truth": got["scripts"] = {k: dict(v, unsupported="No, but it promises more") for k, v in got["scripts"].items() if k != "yt-01"}
                return got
        b, out = self.go(Vague(answer="ship"))
        self.assertEqual(out["made"], 0, "a missing answer and a yes with a but are both no pass, and nobody can ship them")

    def test_a_never_allowed_thing_needs_what_and_where(self):
        self.assertEqual([seen(x) for x in ("no", "No.", "", None, "none seen", "Nope", "not seen", "-", False, "Not that I saw.")], [""] * 10)
        self.assertTrue(seen("No, but the caption 'A log' is cut off at 9 s"), "a no with a finding behind it is a finding")
        self.assertEqual([seen(x) for x in ("No children", "None visible", "No, all captions are fully visible")], [""] * 3)
        self.assertTrue(yes(True) and yes("true") and exactly("Yes.", "yes") and exactly(True, "yes") and exactly("no", "no"))
        self.assertFalse(exactly("Yes, but the last line promises more", "yes") or exactly(None, "yes") or exactly("a child in beat 2", "no"))
        self.assertEqual(seen("the caption 'Oh look' is cut at the right edge at 9 s"), "the caption 'Oh look' is cut at the right edge at 9 s")
        self.assertIn("did not say where", seen("Yes"))

    def test_a_remark_is_mended_once_and_never_costs_a_good_film(self):
        """24 Dec: three good films were thrown away because one viewer still had a small remark after the mending."""
        stand = Stand(bad_films=["yt-01"] * 5); b, out = self.go(stand); film = b.s["films"]["yt-01"]
        self.assertEqual((out["made"], film["redo"], film["tries"]), (3, 1, 1)); self.assertIn("hand misses the log", film["remarks"][0]["text"]); self.assertIn("WHY IT STAYED: it belongs to the joke", film["remarks"][0]["text"], "advice is mended or it gets a reason")
        self.assertIn("What viewers still said", (b.root / "films/report.md").read_text(encoding="utf-8"))

    def test_only_a_broken_film_or_brand_is_replaced(self):
        import batch_judge as V
        self.assertEqual([V.go_on(*x, 1, 2) for x in (([], True, 0), (["Picture fault at 3 s"], True, 0), (["Picture fault at 3 s"], True, 1), ([], False, 0), ([], False, 1))], ["keep", "mend", "keep", "mend", "keep"])
        self.assertEqual([V.go_on(["Never allowed, a child"], True, n, 1, 2) for n in range(3)], ["mend", "mend", "replace"])
        seen = [dict(video="a", found=["Picture fault"], sent=True), dict(video="b", found=["Never allowed, money"], sent=True), dict(video="c", found=[], sent=False)]
        self.assertEqual(V.best(seen)["video"], "a", "a mending that broke something never costs the version before it")
        self.assertEqual(V.best([dict(video="a", found=[], sent=True), dict(video="b", found=[], sent=True)])["video"], "b")
        self.assertEqual(V.best([dict(video="a", found=["x"], sent=False), dict(video="b", found=[V.UNSEEN], sent=True)])["video"], "a", "a version nobody saw never beats one that was seen")
        self.assertEqual([V.go_on([x], True, 0, 1, 2) for x in (V.UNREAD, V.UNSEEN, "Not clear, x")], ["keep", "keep", "mend"])

    def test_the_time_of_a_film_is_never_a_rule(self):
        import batch_judge as V
        with TemporaryDirectory() as t:
            beats = [dict(say="Look", end_s=4.0), dict(say="", end_s=20.0)]
            self.assertEqual(V.length(Path(t), 600, beats, 30), 600)
            for wrote, film in ((900, 900), (300, 300), (30, 120)):  # longer, shorter, and never before the last word
                (Path(t) / "frames.json").write_text(json.dumps(dict(look=[1], frames=wrote)), encoding="utf-8"); self.assertEqual(V.length(Path(t), 600, beats, 30), film)
        self.assertAlmostEqual(F.timed([dict(say="", show="a", seconds=9), dict(say="", show="b")], [None] * 2)[0]["end_s"], 9.0)

    def test_a_good_film_survives_a_mending_that_fails(self):
        """24 Dec, blind audit: a remark on a good film, then one error while mending it, and the film was thrown away."""
        class Fails(Stand):
            def run(self, role, film, prompt, **how):
                if role == "scene redo": raise Fault("the scene could not be built")
                return super().run(role, film, prompt, **how)
        b, out = self.go(Fails(bad_films=["yt-01"])); film = b.s["films"]["yt-01"]
        self.assertEqual((out["made"], film["tries"]), (3, 1)); self.assertIn("A later mending failed", film["remarks"][-1]["text"])

    def test_a_change_that_fails_leaves_the_film_the_person_had(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); (b.dir / slot / "t1/desk").mkdir(parents=True, exist_ok=True); title = b.s["films"][slot]["post"]
        with patch.object(J, "HOME", b.root.parents[1]):
            V.asked_for(b.root.name, slot, "make the end funnier"); V.asked_for(b.root.name, slot, "and warmer light")
        self.assertIn("make the end funnier\nand warmer light", json.loads((b.dir / "state.json").read_text(encoding="utf-8"))["films"][slot]["change"], "said twice, both count")
        class Fails(Stand):
            def run(self, role, film, prompt, **how):
                if role == "scene change": raise Fault("The scene broke")
                return super().run(role, film, prompt, **how)
        stand = Fails(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["tries"], film["post"]), (3, 1, title)); self.assertIn("could not be made", film["remarks"][0]["text"]); self.assertNotIn("was", film)

    def test_a_finished_film_can_get_new_words_and_a_narrator(self):
        """24 Dec, the owner: the same story, but with a voice, or with a clearer question."""
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); desk = b.dir / slot / "t1/desk"; desk.mkdir(parents=True, exist_ok=True); (desk / "scene.tsx").write_text("x", encoding="utf-8")
        title = b.s["films"][slot]["idea"]["title"]; asked = []
        with patch.object(J, "HOME", b.root.parents[1]): V.asked_for(b.root.name, slot, "with a narrator, a little slower", voice="told", speed=1.0)
        class Hears(Stand):
            def ask(self, role, film, prompt, need, **how): asked.append((role, prompt)); return super().ask(role, film, prompt, need, **how)
            def run(self, role, film, prompt, **how): asked.append((role, prompt)); return super().run(role, film, prompt, **how)
        stand = Hears(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["idea"]["title"], film["idea"]["words"], film["tries"]), (3, title, "told", 1)); self.assertEqual((again.speed(film), again.speed({})), (1.0, 1.1)); said = dict(asked)
        self.assertIn("a little slower", said["script"]); self.assertIn("script.json and voice.json are new", said["scene change"]); self.assertTrue((desk.parent / "before-1").is_dir()); self.assertNotIn("rework", film)

    def test_a_film_nobody_could_watch_is_kept_and_said_so(self):
        class NoEyes(Stand):
            def run(self, role, film, prompt, **how):
                if role == "viewer": raise Fault("The viewer fell over")
                return super().run(role, film, prompt, **how)
        b, out = self.go(NoEyes()); self.assertEqual((out["state"], out["made"]), ("DONE", 3)); self.assertTrue(all("nobody could watch" in f["remarks"][0]["text"] and f["tries"] == 1 for f in b.s["films"].values()))

    def test_an_answer_that_was_left_out_is_asked_again_and_is_no_verdict(self):
        asked = []
        class Forgets:
            def ask(self, role, who, prompt, need, **how): asked.append(who); return dict(scripts={who.split(",")[0]: dict(a=1)})
        got = J.Jobs.every(Forgets(), "reader", [dict(id=x) for x in "abcd"], lambda rows: "", kind="reader"); self.assertEqual((asked, sorted(got)), (["a,b,c,d", "b,c,d", "c,d"], ["a", "b", "c"]))

    def test_a_broken_film_that_was_mended_never_goes_out_unseen(self):
        import types, batch_judge as V
        def fails(*a): raise Fault("no")
        b = types.SimpleNamespace(view=fails, note=lambda *a, **k: None); bad = dict(slot="ig-01", seen=[dict(found=["Never allowed, a character who looks under 18: x"])])
        self.assertRaises(Limit, V.watched, b, bad); self.assertEqual(V.watched(b, dict(slot="ig-01"))[0], [V.UNSEEN])

    def test_an_unchecked_script_pauses_and_a_story_is_never_given_up_for_it(self):
        class Silent(Stand):
            def every(self, role, rows, prompt, **how):
                got = J.Jobs.every(self, role, rows, prompt, **how); return {} if role == "truth" else got
        b, out = self.go(Silent()); self.assertEqual((out["state"], {f["tries"] for f in b.s["films"].values() if f["tries"]}), ("PAUSED", {1}))

    def test_a_swap_with_nothing_to_swap_leaves_the_film_as_it_was(self):
        import batch_judge as V
        b, out = self.go(Stand()); slot = next(iter(b.s["films"])); path = b.dir / "state.json"; had = json.loads(path.read_text(encoding="utf-8")); had["films"][slot]["tries"] = batch.TRIES; path.write_text(json.dumps(had), encoding="utf-8")
        (b.dir / slot / f"t{batch.TRIES}/desk").mkdir(parents=True)
        with patch.object(J, "HOME", b.root.parents[1]), patch.object(batch.Batch, "next_idea", lambda self, film: film.update(state="short") or False):
            with self.assertRaisesRegex(ValueError, "stays as it is"): V.swap(b.root.name, slot)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["films"][slot], had["films"][slot]); self.assertTrue((b.dir / slot / f"t{batch.TRIES}/desk").is_dir())

    def test_a_wish_for_a_script_that_cannot_be_written_keeps_the_story(self):
        import batch_judge as V
        film = dict(state="script", wish="funnier", note="x", sound=dict(title="Old", beats=[1])); self.assertTrue(V.back(film))
        self.assertEqual((film["state"], film["title"]), ("build", "Old")); self.assertIn("funnier", film["doubts"][0])

    def test_a_person_can_take_the_next_idea_instead(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(iter(b.s["films"])); old = b.s["films"][slot]["idea"]["title"]; (b.root / "films" / f"{slot}.mp4").write_bytes(b"film")  # the stand-in machine writes no file
        with patch.object(J, "HOME", b.root.parents[1]), patch.object(batch.J, "Jobs", lambda *a, **k: Stand()): got = V.swap(b.root.name, slot)
        self.assertNotEqual(got["now"], old); self.assertTrue(list((b.dir / slot).glob("before-swap-*.mp4"))); self.assertFalse((b.root / "films" / f"{slot}.mp4").is_file())
        stand = Stand(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); self.assertEqual(again.go()["made"], 3)

    def test_a_story_that_is_given_up_takes_its_figures_with_it(self):
        """24 Dec: the duck would have been played by the wooden figure nobody understood."""
        b, out = self.go(Stand()); import batch_judge as V
        film = next(iter(b.s["films"].values())); home = b.home(b.cards[film["slot"]]); home.mkdir(parents=True, exist_ok=True); (home / "stage.tsx").write_text("x", encoding="utf-8")
        mates = [f for f in b.s["films"].values() if f is not film and f["group"] == film["group"]]
        V.retire(b, dict(film, first=False)); self.assertTrue(home.is_dir())
        if mates: V.retire(b, dict(film, first=True)); self.assertTrue(home.is_dir(), "another film stands on it")
        for f in mates: f["beats"] = []
        V.retire(b, dict(film, first=True)); self.assertFalse(home.is_dir()); self.assertTrue(home.with_name(home.name + "-before-1").is_dir())

    def test_what_a_stranger_still_says_about_a_script_reaches_who_draws_it(self):
        b, out = self.go(Stand()); film = next(iter(b.s["films"].values())); self.assertIn("stumbled", film)

    def test_leaving_when_the_real_place_appears_is_no_fault(self):
        import batch_view, endcard
        with patch.object(endcard, "facts", lambda v: (1080, 1920, 30, 43.6)):
            self.assertEqual([batch_view.after_the_story(x, "v") for x in ("40.0", "about 12 s", "", None)], [True, False, False, False])

    def test_a_script_with_nothing_broken_is_never_lost(self):
        import batch_judge as V
        film = dict(beats=[1], title="good", state="read"); V.script(film, ["Not clear, what stops them"]); film.update(beats=[2], title="worse"); V.script(film, ["Nobody can tell what is going on: who wants what"])
        self.assertTrue(V.back(film)); self.assertEqual((film["title"], film["beats"], film["state"]), ("good", [1], "build")); self.assertFalse(V.back(dict()))

    def test_a_no_that_hides_something_is_seen_and_a_yes_with_a_but_is_no_no(self):
        for x in ("No, although the girl in yellow looks very young", "None, the girl on the left could be a teenager", "no, maybe one"): self.assertTrue(seen(x), x)
        for x in ("Nobody", "no children at all", "nothing like that", "No one"): self.assertEqual(seen(x), "", x)
        self.assertEqual([J.no(x) for x in ("no", "No, it stops", "", None, "cannot tell", "yes, but the log came out of nowhere", "Mostly yes", True)], [True] * 5 + [False] * 3)

    def test_a_person_can_have_a_finished_film_changed(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); (b.dir / slot / "t1/desk").mkdir(parents=True, exist_ok=True)
        with patch.object(J, "HOME", b.root.parents[1]):
            with self.assertRaisesRegex(ValueError, "Say what should change"): V.asked_for(b.root.name, slot, " ")
            self.assertEqual(V.asked_for(b.root.name, slot, "make the end funnier")["state"], "CHANGE NOTED")
        stand = Stand(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["tries"], film["changed"]), (3, 1, "make the end funnier")); self.assertEqual([r for r in stand.calls if r.startswith("scene") and "look" not in r], ["scene change"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
