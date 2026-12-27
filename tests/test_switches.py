"""What a run switches on, a run that only tests the skill, and the look a film keeps. No provider, player, video or real state."""
import json, re, sys, unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import support, test_deliver as D, test_shots as T
from support import core, order, read
import batch, batch_judge as V, batch_play as P


class Switches(unittest.TestCase):
    def test_a_run_that_says_nothing_has_everything_off(self):
        for cfg in (None, {}, dict(voice="x"), dict(build={}), dict(build=None)):
            got = core.switches(cfg)
            self.assertEqual(got, dict(eyes=False, life=0, look3d="", landing="today", upstream=False, route=False, short_check=False, batch_draw=0, eager_read=False,
                                       wait_on_limit=False, new_line=False, rescue_voice=False, drop_beat=False, voice_once=False, stage_first=False, cast_plan=False, own_pace=False, ideas_wide=False, stage_stock=False, starter=False, one_look=False, cast_check=False, heard_once=False, length_advice=False, keep_turns=False, remark_ledger=False, touched_beats=False, lean_checks=False, view_gate=False, cure_check=False, named_beats=False, pace=False, brisk=False, light=False, readers=[]))
            self.assertFalse([r for r in core.READERS if r in got["readers"]])
        core.switches({})["readers"].append("seats"); self.assertEqual(core.switches({})["readers"], [], "one run never switches a reader on for the next")

    def test_a_run_gets_what_it_names_and_an_unknown_name_is_an_error(self):
        got = core.switches(dict(build=dict(life=.5, look3d="clay", landing="lead", eyes=True, readers=["seats", "digest"])))
        self.assertEqual((got["life"], got["look3d"], got["landing"], got["eyes"], got["route"], got["readers"]), (.5, "clay", "lead", True, False, ["seats", "digest"]))
        for wrong, why in ((dict(lifes=1), "lifes"), (dict(eyes="yes"), "eyes"), (dict(eyes=1), "eyes"), (dict(life=True), "life"), (dict(life=-1), "life"), (dict(batch_draw=1.5), "batch_draw"),
                           (dict(landing="later"), "landing"), (dict(look3d="plasticine"), "look3d"), (dict(readers=["nobody"]), "nobody"), (dict(readers="seats"), "readers"), (["eyes"], "block")):
            with self.assertRaisesRegex(ValueError, why): core.switches(dict(build=wrong))

    def test_the_file_with_the_defaults_for_new_runs_can_be_read(self):
        core.switches(dict(build=read(core.NEW_RUNS)))

    def test_only_the_owners_words_lift_a_test(self):
        self.assertEqual([core.is_test(x) for x in (None, {}, dict(purpose="test"), dict(purpose=" Test "), dict(purpose="test", purpose_lifted=" "), dict(purpose="test", purpose_lifted="yes, upload these"))], [False, False, True, True, True, False])


class NewRun(support.Base):
    def test_a_new_order_starts_with_the_defaults_and_an_old_run_is_left_alone(self):
        home = self.d.parents[1]; ships = home / "defaults.json"; support.put(ships, dict(life=1)); p = patch.object(core, "NEW_RUNS", ships); p.start(); self.addCleanup(p.stop); folder = home / "runs/new"
        support.put(folder / "batch.json", dict(voice="x")); core.new_run(folder); self.assertEqual(read(folder / "batch.json"), dict(voice="x", build=dict(life=1)))
        support.put(folder / "batch.json", dict(build=dict(eyes=True))); core.new_run(folder); self.assertEqual(read(folder / "batch.json"), dict(build=dict(eyes=True)), "what somebody wrote by hand stays")
        frozen = dict(brand="B", videos=dict(instagram=1), formats=1, formats_from="fresh", references=[], stop=next(iter(order.STOPS)))
        for name, before in (("born", False), ("older", True)):
            run = home / "runs" / name; support.put(run / "order.json", dict(brand="B", said="make 1 reel"))
            support.put(run / ".work/agreed.json", dict(plan=order.plan_id(read(run / "order.json")), order=dict(frozen, agreed=dict(words="yes")), slots=dict(instagram=["fresh"])))
            if before: support.put(run / "request.json", dict(brand="B"))
            with patch.object(order, "write_sources", lambda *a: []), patch.object(order, "request", lambda *a, **k: None), patch.object(order, "lines", lambda *a: []), patch.object(order, "have", lambda *a: {}): order.look(name)
            self.assertEqual((run / "batch.json").is_file(), not before, name)
        self.assertEqual(read(home / "runs/born/batch.json"), dict(build=dict(life=1)))


class Looks(support.Base):
    def test_every_look_offered_is_one_the_kit_can_draw_and_the_other_way_round(self):
        kit = (Path(core.__file__).resolve().parents[1] / "studio-kit/src/looks.tsx").read_text(encoding="utf-8")
        table = kit[kit.index("const LOOKS: Record<string, Look> = {"):kit.index("let look: Look | undefined")]
        self.assertEqual(re.findall(r"^  (\w+): ", table, re.M), list(core.LOOKS))
        self.assertEqual(list(core.LOOKS), [*core.DRAWN, *core.OLD_LOOKS]); self.assertLessEqual(set(core.READY), set(core.DRAWN))

    def test_a_look_from_the_brands_notes_keeps_the_defaults_beside_it(self):
        home = self.d.parents[1]; ships = home / "defaults.json"; support.put(ships, dict(life=1, eyes=True)); folder = home / "runs/noted"
        support.put(folder / "batch.json", dict(build=dict(look3d="clay")))
        with patch.object(core, "NEW_RUNS", ships): core.new_run(folder)
        self.assertEqual(read(folder / "batch.json"), dict(build=dict(life=1, eyes=True, look3d="clay")))

    def test_the_words_of_the_choice_and_the_switch_must_agree(self):
        import batch_rules
        home = self.d.parents[1]; support.put(home / "runs/r/brief.json", dict(brand="Nobody Known"))
        def ask(**cfg): batch_rules.settings(home / "runs/r", "r", dict(cfg), {}, "en")
        for good in (dict(art_style="the clay one", build=dict(look3d="clay")), dict(art_style="3D, not clay"), dict(art_style="3D"), dict(art_style="clay or pristine, you pick", build=dict(look3d="pristine"))): ask(**good)
        with self.assertRaisesRegex(ValueError, "look3d"): ask(art_style="the clay one")
        with self.assertRaisesRegex(ValueError, "look3d"): ask(art_style="the clay one", build=dict(look3d="pristine"))


class TestRun(unittest.TestCase):
    """A run marked as a test, against the stand-in for the upload script and the list."""
    setUp, call, rows, go = D.Deliver.setUp, D.Deliver.call, D.Deliver.rows, D.Deliver.go

    def mark(self, **more):
        (self.home / "runs/r1/batch.json").write_text(json.dumps(dict(purpose="test", **more)), encoding="utf-8")

    def test_nothing_of_a_test_goes_out_or_into_the_list(self):
        self.mark(); code, got = self.call("r1"); self.assertEqual((code, list(got)[0], got["test"], got["status"]), (0, "test", True, "SCREEN")); self.assertNotIn("upload", got)
        before = self.list.read_text(encoding="utf-8")
        for line in (("--upload", "--yes", "go, upload both"), ("--claim", "--yes", "yes"), ("--cancel",)):
            code, got = self.call("r1", *line); self.assertEqual((code, got["status"]), (1, "HOLD"), line); self.assertIn("only tests the skill", got["reason"])
        self.assertEqual(self.list.read_text(encoding="utf-8"), before); self.assertFalse(list((self.home / "runs/r1/films").glob("upload.json*")))

    def test_the_owners_own_words_lift_it(self):
        self.mark(purpose_lifted="these two are good, put them up"); code, got = self.go(); self.assertEqual((code, got["status"]), (0, "UPLOADED"), got)
        self.assertNotIn("test", self.call("r1")[1])


class Films(unittest.TestCase):
    setUp, ready, timed = T.PlayedTest.setUp, T.PlayedTest.ready, T.PlayedTest.timed

    def made(self, *slots, **cfg):
        """A batch of played films in a run with these settings."""
        T.machine(self); self.timed(); (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(read(self.home / "runs/t1/batch.json"), **cfg)), encoding="utf-8")
        stand = T.Shooter(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=list(slots)); stand.films = lambda: b.mine
        self.ready(b); return b, b.go()

    def test_a_test_film_never_counts_as_made(self):
        b, out = self.made("ig-01", purpose="test"); self.assertEqual(out["made"], 1)
        path = self.home / "state/made.jsonl"; rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]; self.assertEqual([r.get("test") for r in rows], [True]); self.assertEqual([x for x in b.past() if rows[0]["title"] in x], [])
        import time; b.report(time.time()); self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1, "written once")
        b.cfg["purpose_lifted"] = "yes, use it"; b.report(time.time()); b.report(time.time()); self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 2); self.assertEqual(len([x for x in b.past() if rows[0]["title"] in x]), 1, "a film whose test was lifted counts")
        b.cfg.pop("purpose_lifted"); path.write_text(json.dumps({k: v for k, v in rows[0].items() if k != "test"}) + "\n", encoding="utf-8"); b.report(time.time()); self.assertEqual(len([x for x in b.past() if rows[0]["title"] in x]), 1); self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1, "a row from before the mark keeps counting, and is not written twice")

    def test_a_new_film_takes_the_switches_and_a_finished_one_keeps_how_it_was_drawn(self):
        b, out = self.made("ig-01", build=dict(life=1, look3d="clay")); desk = b.dir / "ig-01/t1/desk"; film = b.s["films"]["ig-01"]
        got = read(desk / "play.json"); self.assertEqual((got["life"], got["look3d"], got["frames"]), (1, "clay", 150))
        for held, want in ((dict(got), (1, "clay")), ({k: v for k, v in got.items() if k not in ("life", "look3d")}, (0, "")), (dict(got, life=.5), (.5, "clay"))):
            old = {k: v for k, v in film.items() if k != "dress"}; support.put(desk / "play.json", held)
            made = P.Player(b, old, b.home(b.cards["ig-01"]), desk, T.SCRIPT); made.take(T.SHOTS)
            now = read(desk / "play.json"); self.assertEqual((now["life"], now["look3d"]), want, "a change draws a film as it was, whatever the run switches on today")
        old = {k: v for k, v in film.items() if k != "dress"}; old["rework"] = "a clearer end"; support.put(desk / "play.json", dict(got, life=.25)); V.rework(old, desk, {}); self.assertFalse(desk.exists()); self.assertEqual(old["dress"], dict(life=.25, look3d="clay"), "also when its words are written again")

    def test_a_run_without_switches_plays_a_film_without_life(self):
        b, out = self.made("ig-01"); got = read(b.dir / "ig-01/t1/desk/play.json"); self.assertEqual((got["life"], got["look3d"]), (0, ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
