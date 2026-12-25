"""The mending loop with "route" and "short_check": the cheap cures cost no drawing, a stop in between loses nothing, and without the switches everything is as before."""
import json, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_batch as TB, test_keeping as TK, test_shots as TS
from support import put
import batch, batch_judge as V, batch_mend, batch_play as P, batch_setting as X, core


class Says(TS.Shooter):
    """Viewers who say one given thing in each round, and a shot writer who can change lengths."""
    def __init__(self, rounds, seconds=None): super().__init__(wrong=0); self.rounds, self.seconds, self.prompts = [list(x) for x in rounds], seconds or {}, []

    def ask(self, role, film, prompt, need, **how):
        self.prompts.append((role, prompt))
        if role == "new line true": return dict(fine="yes", problem="")
        if role != "line again": return super().ask(role, film, prompt, need, **how)
        self.calls.append(role)
        if self.seconds == "broken": raise TB.J.Fault("no answer")
        return dict(written="Shorter")

    def run(self, role, film, prompt, **how):
        self.prompts.append((role, prompt))
        if role == "shots length": self.calls.append(role); return json.dumps(dict(seconds=self.seconds, beats=[])), "session-2"
        return super().run(role, film, prompt, **how)


class Loop(unittest.TestCase):
    setUp, timed, ready = TS.PlayedTest.setUp, TS.PlayedTest.timed, TS.PlayedTest.ready

    def go(self, stand, silent=False, **build):
        """One played film whose viewers say what `stand.rounds` holds."""
        TS.machine(self); TK.voiced(self)
        beats = [dict(b, start_s=b["first_frame"] / 30, end_s=(b["last_frame"] + 1) / 30, say_at=b["voice_starts_frame"] / 30) for b in TS.SCRIPT["beats"]]
        if silent: beats[1].update(say="", written="Look a log", seconds=3)
        self.enterContext(patch.object(batch.F, "timed", lambda b, takes: [dict(x) for x in beats]))
        def watched(self_, film, video, *a, **k): found = stand.rounds.pop(0) if stand.rounds else []; return found, "a man and a log", True
        self.enterContext(patch.object(V, "watched", watched)); path = self.home / "runs/t1/batch.json"; core.write_json(path, dict(core.read(path), build=build), replace=True)
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); self.assertEqual(b.go()["made"], 1); return b.s["films"]["ig-01"], b

    def redone(self, stand): return [x for x in stand.calls if x in ("shots redo", "shots length", "line again")]

    def test_a_caption_that_was_gone_too_soon_costs_no_drawing_job(self):
        told = "Picture fault, over before the viewer understood it, give it more time: The words at 3 s were gone before I read them"
        stand = Says([[told], [told], []]); film, b = self.go(stand, silent=True, route=True)
        self.assertEqual(self.redone(stand), ["line again"]); self.assertEqual((film["redo"], len(film["seen"]), film["held"], film["beats"][1]["written"]), (0, 3, True, "Shorter"))
        self.assertEqual([x["sits_in"] for x in film["seen"][0]["found"]], ["caption"]); self.assertEqual(len([x for x in stand.calls if x == "shots look"]), 1, "only the first list was looked at")

    def test_a_cheap_cure_that_fails_never_costs_the_other_mendings(self):
        told = ["Picture fault, over before the viewer understood it, give it more time: The words at 3 s were gone before I read them", "Picture fault at 1 s: the crate hides the log"]
        stand = Says([told[:1], told, []], seconds="broken"); film, b = self.go(stand, silent=True, route=True); self.assertEqual(self.redone(stand), ["shots redo", "line again"]); self.assertEqual((film["redo"], len(film["seen"]), film["beats"][1]["written"]), (1, 3, "Look a log"))

    def test_without_the_switch_every_remark_goes_to_the_one_who_draws(self):
        told = "Picture fault, over before the viewer understood it, give it more time: The words at 3 s were gone before I read them"
        stand = Says([[told], []]); film, b = self.go(stand, silent=True); self.assertEqual(self.redone(stand), ["shots redo"]); self.assertEqual(film["redo"], 1); self.assertFalse({"acted", "turns", "held"} & set(film)); self.assertNotIn("The remarks are numbered", " ".join(p for _, p in stand.prompts))

    def test_a_matter_of_staging_is_redrawn_and_its_writer_may_hand_it_on(self):
        stand = Says([["Picture fault at 3 s: the crate hides the log"], []]); film, b = self.go(stand, route=True); self.assertEqual(self.redone(stand), ["shots redo"]); self.assertEqual((film["redo"], film["acted"]), (1, 1))
        self.assertRegex(film["trail"][0]["what"], "^redrawn, beat"); prompt = next(p for r, p in stand.prompts if r == "shots redo"); self.assertIn("1. Picture fault at 3 s", prompt); self.assertIn("The remarks are numbered", prompt)

    def test_a_silent_beat_gets_its_new_length_and_the_film_goes_on_from_there(self):
        """The new lengths are written down before anything is drawn on them: a stop there goes on with them."""
        stand = Says([["The viewer, dull: Got bored, nothing happens (at 4 s)"], []], seconds={"2": 1.5}); timed = []
        self.enterContext(patch.object(V, "retime", lambda film, takes, longer: timed.append(dict(longer)))); film, b = self.go(stand, silent=True, route=True)
        self.assertEqual((timed, self.redone(stand), film["redo"], film["acted"]), ([{2: 1.5}], ["shots length"], 0, 1)); self.assertEqual(len(film["seen"]), 2)
        self.assertIsNone(V.owed(film | dict(seen=film["seen"][:1]), b.folder(film), True), "after a stop the first version is not mended a second time")

    def test_a_remark_that_stays_says_what_was_tried(self):
        told = "The viewer, dull: Got bored, nothing happens (at 4 s)"; stand = Says([[told], [told]], seconds={}); film, b = self.go(stand, silent=True, route=True)
        self.assertEqual(self.redone(stand)[0], "shots length"); self.assertIn("tried, and left", (b.root / "films/report.md").read_text(encoding="utf-8")); self.assertIn(told, film["why_left"])
        note = next(p for r, p in stand.prompts if r == "answerer"); self.assertIn("Tried already: the shot writer kept the length", note, "what no cheap cure could change is weighed for a redraw")

    def test_a_remark_nobody_repeats_is_still_in_the_report(self):
        stand = Says([["Picture fault at 3 s: the crate hides the log"], []]); film, b = self.go(stand, route=True); text = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertIn("Said of an earlier version", text); self.assertRegex(text, r"the crate hides the log \.\.\. What was done: redrawn")

    def test_a_remark_that_is_left_is_in_the_report_also_when_nobody_says_it_again(self):
        """The dull beat keeps its length, another remark makes a new version, and its viewer says nothing of the dull beat."""
        dull = "The viewer, dull: Got bored, nothing happens (at 4 s)"; stand = Says([[dull, "Picture fault at 1 s: the crate hides the log"], []]); film, b = self.go(stand, silent=True, route=True); text = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertEqual(film["remarks"], []); self.assertRegex(text, r"Got bored, nothing happens \(at 4 s\) \.\.\. What was done: left\. tried: the shot writer kept the length")

    def test_after_a_mending_only_what_changed_is_looked_at(self):
        stand = Says([["Picture fault at 1 s: the crate hides the log"], []]); film, b = self.go(stand, route=True, short_check=True); looks = [p for r, p in stand.prompts if r in ("shots look", "shots check")]
        self.assertEqual(len(looks), 2); self.assertIn("Your changes were drawn", looks[1]); self.assertIn("the crate hides the log", looks[1]); self.assertNotIn("redone_for", film)
        kept = sorted(x.name for x in (b.folder(film) / "looks").iterdir()); self.assertEqual(kept, ["v0-0", "v1-narrow"])


class Settings(unittest.TestCase):
    setUp = TB.BatchTest.setUp

    def test_a_film_stays_on_the_setting_it_was_made_on(self):
        TS.machine(self); b = batch.Batch("t1", lanes=1, jobs=TB.Stand(), only=["ig-01"]); film = b.s["films"]["ig-01"]; home = TS.PlayedTest.ready(self, b); film.update(way="player", beats=[1]); self.assertEqual(X.of(b, film), home); self.assertEqual(X.version(home), 1)
        trial = b.dir / "trial"; trial.mkdir(parents=True); [put(home / x, "old") for x in ("stage.tsx", "board.tsx") if not (home / x).is_file()]
        for x in ("stage.tsx", "board.tsx", "board.json"): (trial / x).write_text('{"new": 1}', encoding="utf-8")
        old = (home / "stage.tsx").read_bytes()
        with patch.object(X.shutil, "copyfile", lambda a, z: Path(z).write_bytes(Path(a).read_bytes())): got = X.kept(b, home, trial, ["a stranger: the bush looks like dung"], "1. a round bush now", b.dir, [])
        self.assertNotEqual((home / "stage.tsx").read_bytes(), old); self.assertEqual((got["version"], X.version(home)), (2, 2))
        self.assertEqual(X.of(b, film).name, home.name + "@v1"); self.assertEqual((X.of(b, film) / "stage.tsx").read_bytes(), old); new = dict(slot="ig-01"); self.assertEqual(X.of(b, new), home); X.mark(new, home); self.assertEqual(new["setting"], 2)
        X.newest(b, film); self.assertEqual(X.of(b, film), home); self.assertEqual(X.remarks(b, home), [], "what was mended is no longer on the list")

    def test_a_mending_that_stops_goes_on_from_the_writer_s_work(self):
        TS.machine(self); b = batch.Batch("t1", lanes=1, jobs=TB.Stand(), only=["ig-01"]); home = TS.PlayedTest.ready(self, b); (home / "example.tsx").write_text("the finished film", encoding="utf-8"); (home / "board.tsx").write_text("old", encoding="utf-8")
        (home / "remarks.md").write_text("- a bush looks like dung\n", encoding="utf-8"); asked, built = [], []; vocab = core.read(home / "board.json")
        def run(role, *a, folder, **k): asked.append(role); (folder / "stage.tsx").write_text("mended", encoding="utf-8") if role == "setting mend" else None; return "DONE", "s1"
        def desk_of(b, h, look): look.mkdir(parents=True); (look / "stage.tsx").write_bytes((h / "stage.tsx").read_bytes())
        def stage(brief, key, build, frames, src, *a): built.append(src); return b.dir
        real = lambda a, z: Path(z).write_bytes(Path(a).read_bytes())  # the stand-in machine copies nothing
        with patch.object(X.shutil, "copyfile", real), patch.object(b.jobs, "run", run, create=True), patch.object(P, "desk_of", desk_of), patch.object(X.F, "draw", lambda *a, **k: []), patch.object(X.F, "stage", stage):
            with patch.object(P, "parade", side_effect=[(vocab, []), RuntimeError("the computer went off")]), self.assertRaises(RuntimeError): X.mend(b, home)
            self.assertEqual((home / "stage.tsx").read_text(encoding="utf-8"), "export const x = 1", "nothing a film uses was touched")
            with patch.object(P, "parade", lambda *a: (vocab, [])): got = X.mend(b, home)
        self.assertEqual((asked, built, got["version"], (home / "stage.tsx").read_text(encoding="utf-8")), (["setting mend", "setting look"], ["the finished film"], 2, "mended"))

    def test_a_mended_board_may_not_lose_a_name(self):
        had = dict(kinds=dict(man=dict(poses=dict(rest="r", wave="w"), set=dict(hat="h"), points=dict(hands="x"))), places=dict(yard="y")); less = json.loads(json.dumps(had)); less["kinds"]["man"]["poses"].pop("wave"); less["kinds"]["man"]["set"].pop("hat")
        self.assertEqual(X.names_of(had) - X.names_of(less), {"man.poses.wave", "man.set.hat"}); self.assertEqual(X.names_of(had) - X.names_of(had), set())


if __name__ == "__main__":
    unittest.main()
