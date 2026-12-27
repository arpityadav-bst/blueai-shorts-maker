"""A story is held against the world it is shot in before it is spoken or drawn (scripts/batch_world.py, the switch "cast_check").
26 Dec 2026: films whose stories needed figures their world did not have built 300 to 700 blocks and took three times as long, and nobody had checked the rule the writers were given."""
import json, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T, test_shots as TS
from test_batch import batch, machine
from test_shots import Shooter
from test_fast import switched
import batch_jobs as J, batch_world


class Cast(Shooter):
    """A stand-in whose cast reader says what the world lacks, for the scripts named, at every asking."""

    def __init__(self, lacks=None, fail=None, **more):
        super().__init__(**more); self.lacks, self.fail, self.asked, self.notes = lacks or {}, fail, [], []

    def ask(self, role, film, prompt, need, **how):
        if role == "script": self.notes.append(prompt)
        if role == batch_world.ROLE:
            self.calls.append(role); self.asked.append((film, prompt, how))
            if self.fail: raise self.fail
            return dict(scripts={slot: dict(new_characters=list(self.lacks.get(slot, ([], []))[0]), new_things=list(self.lacks.get(slot, ([], []))[1])) for slot in film.split(",")})
        return super().ask(role, film, prompt, need, **how)


class CastCheck(unittest.TestCase):
    setUp = T.BatchTest.setUp
    ready, timed = TS.PlayedTest.ready, TS.PlayedTest.timed

    def go(self, stand, board=True, **build):
        switched(self, **build); machine(self); self.timed()
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        if board: self.ready(b)
        return b, b.go()

    def test_a_story_with_a_figure_its_world_lacks_goes_back_once_with_what_is_missing(self):
        stand = Cast(lacks={"ig-01": (["a pup", "a giant"], ["a lantern"])}, wrong=0); b, out = self.go(stand, cast_check=True)
        self.assertEqual((out["state"], out["made"]), ("DONE", 1))
        self.assertEqual(stand.calls.count(batch_world.ROLE), 2, "asked at every reading, so the record knows whether the mended story fits")
        self.assertEqual(stand.calls.count("script"), 2, "the script went back once")
        film, prompt, how = stand.asked[0]
        self.assertEqual((how.get("kind"), how.get("blind")), ("reader", True)); self.assertIn("He finds a log", prompt)
        self.assertIn(b.world(b.cards["ig-01"]).strip()[:40], prompt, "the reader is given the world the film will be played in")
        said = (b.dir / "decisions.jsonl").read_text(encoding="utf-8")
        self.assertEqual(said.count(batch_world.LACKS), 1, "the remark is made once"); self.assertIn("a pup; a giant; a lantern", said)
        self.assertLess(stand.calls.index(batch_world.ROLE), stand.calls.index("shots"), "before anything is drawn")
        self.assertEqual(len(stand.notes), 2); self.assertNotIn(batch_world.LACKS, stand.notes[0]); self.assertIn(batch_world.LACKS + ". It lacks: a pup; a giant; a lantern.", stand.notes[1], "the writer of the mending is told what is missing")
        self.assertIn("Never at the cost of what carries the film", stand.notes[1]); self.assertNotIn("crude", stand.notes[1])
        self.assertFalse([x for x in b.s["films"]["ig-01"].get("stumbled") or [] if batch_world.LACKS in json.dumps(x)], "it never reaches the shot writer as a stranger's stumble")
        self.assertEqual(b.s["films"]["ig-01"]["lacks"], ["a pup", "a giant", "a lantern"], "the mended story still needs them, and the record says so")

    def test_one_new_thing_is_allowed_and_a_story_that_fits_is_not_touched(self):
        for lacks in ({"ig-01": ([], ["a lantern"])}, {}):
            stand = Cast(lacks=lacks, wrong=0); b, out = self.go(stand, cast_check=True)
            self.assertEqual((out["made"], stand.calls.count(batch_world.ROLE), stand.calls.count("script")), (1, 1, 1))
            self.assertNotIn(batch_world.LACKS, (b.dir / "decisions.jsonl").read_text(encoding="utf-8") if (b.dir / "decisions.jsonl").is_file() else "")
            import shutil; shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages, ignore_errors=True)

    def test_two_new_things_are_one_too_many(self):
        stand = Cast(lacks={"ig-01": ([], ["a lantern", "a cart"])}, wrong=0); b, out = self.go(stand, cast_check=True)
        self.assertEqual((out["made"], stand.calls.count("script")), (1, 2)); self.assertIn("a lantern; a cart", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))

    def test_without_the_switch_nobody_is_asked(self):
        stand = Cast(lacks={"ig-01": (["a pup"], [])}, wrong=0); b, out = self.go(stand)
        self.assertEqual((out["made"], stand.calls.count(batch_world.ROLE), stand.calls.count("script")), (1, 0, 1))

    def test_the_first_film_of_a_format_builds_its_world_for_its_story_and_is_not_asked(self):
        stand = Cast(lacks={"ig-01": (["a pup"], [])}, wrong=0); b, out = self.go(stand, board=False, cast_check=True)
        self.assertEqual((out["made"], stand.calls.count(batch_world.ROLE), stand.calls.count("script")), (1, 0, 1))

    def test_a_reader_who_does_not_answer_is_no_verdict_and_the_plans_limit_still_pauses_the_batch(self):
        stand = Cast(fail=J.Fault("the reader gave no answer"), wrong=0); b, out = self.go(stand, cast_check=True)
        self.assertEqual((out["made"], stand.calls.count("script")), (1, 1)); self.assertNotIn("lacks", b.s["films"]["ig-01"]); self.assertIn("go on unchecked", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))
        import shutil; shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages, ignore_errors=True)
        stand = Cast(fail=J.Limit("The plan's usage limit was reached", "plan"), wrong=0); b, out = self.go(stand, cast_check=True)
        self.assertEqual(out["made"], 0, "a pause is a pause, nothing is drawn from a script that could not be read")

    def test_the_remark_names_what_is_missing_and_never_what_to_write(self):
        film = {}
        self.assertEqual(batch_world.found(film, dict(new_characters=[], new_things=["a sign"])), []); self.assertNotIn("lacks", film)
        self.assertEqual(batch_world.found(film, None), []); self.assertEqual(batch_world.found(film, dict(new_characters="a pup", new_things=[])), [], "a word where a list belongs is no verdict")
        got = batch_world.found(film, dict(new_characters=["  a   pup "], new_things=[]))
        self.assertEqual(film["lacks"], ["a pup"]); self.assertTrue(got[0].startswith(batch_world.LACKS + ". It lacks: a pup. "))
        self.assertEqual(batch_world.found(film, None), []); self.assertEqual(film["lacks"], ["a pup"], "nobody answered: what was known stays")
        self.assertEqual(batch_world.found(dict(fixes=1), dict(new_characters=["a pup"], new_things=[])), [], "after its mending the remark is not made again")
        changed = dict(fixes=0, reads=2); self.assertEqual(batch_world.found(changed, dict(new_characters=["a pup"], new_things=[])), [], "a finished film whose words its owner changed is read anew with fixes at 0: the remark never speaks into that"); self.assertEqual(changed["lacks"], ["a pup"])
        known = dict(lacks=["a pup"]); self.assertEqual(batch_world.found(known, {}), []); self.assertEqual(batch_world.found(known, dict(new_characters=["x"])), []); self.assertEqual(known["lacks"], ["a pup"], "an answer nobody can read wipes nothing")
        self.assertEqual(batch_world.found(film, dict(new_characters=[], new_things=[])), []); self.assertNotIn("lacks", film, "a story that fits now carries nothing from before")

    def test_only_a_film_played_in_a_built_world_and_never_a_film_made_from_pictures(self):
        build = dict(cast_check=True); cards = {"ig-01": dict(platform="instagram")}
        with self.subTest("ready"):
            import batch_play as P
            from unittest.mock import patch
            b = NS(build=build, paint=False, cards=cards, home=lambda card: Path("x"))
            with patch.object(P, "ready", lambda home: True):
                self.assertTrue(batch_world.due(b, dict(slot="ig-01", fixes=0))); self.assertTrue(batch_world.due(b, dict(slot="ig-01", fixes=1)), "asked at every reading")
                self.assertFalse(batch_world.due(NS(build=build, paint=True, cards=cards, home=b.home), dict(slot="ig-01", fixes=0)))
                self.assertFalse(batch_world.due(NS(build=dict(cast_check=False), paint=False, cards=cards, home=b.home), dict(slot="ig-01", fixes=0)))
            with patch.object(P, "ready", lambda home: False):
                self.assertFalse(batch_world.due(b, dict(slot="ig-01", fixes=0)))


if __name__ == "__main__":
    unittest.main()
