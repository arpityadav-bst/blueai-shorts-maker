"""A format's world is listed from all its stories before any script (switch "cast_plan"): scripts are written at once, and the stage is built for the whole list.
26 Dec 2026: a mother got her daughter's figure, and seven scripts were begun two hours into the batch."""
import json, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T
from test_batch import Stand, batch
import batch_cast as C

LIST = dict(people=[dict(id="Maa", who="the mother", age=52, look="grey bun, green suit"), dict(id="nidhi", who="her grown daughter", age=26, look="short black hair, blue suit"),
                    dict(id="chotu", who="a boy", age=9, look="small"), dict(id="maa", who="twice", age=40, look="x")],
            animals=[dict(id="pup", what="a brown street pup")], places=[dict(id=f"p{i}", what="a place") for i in range(6)], things=[dict(id="key", what="the room key")],
            serves={"Idea a": ["maa", "nidhi", "nobody"]})


class Lists(Stand):
    def __init__(self, **more):
        super().__init__(**more); self.order, self.prompts = [], {}

    def ask(self, role, film, prompt, need, **how):
        self.order.append((role, film)); self.prompts.setdefault(role, []).append(prompt)
        if role == "cast": return json.loads(json.dumps(LIST))
        return super().ask(role, film, prompt, need, **how)

    def run(self, role, film, prompt, **how):
        self.order.append((role, film)); self.prompts.setdefault(role, []).append(prompt)
        return super().run(role, film, prompt, **how)


class CastPlan(unittest.TestCase):
    setUp = T.BatchTest.setUp

    def go(self, on, only=("ig-01", "ig-02")):
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=dict(cast_plan=on, stage_first=on))), encoding="utf-8")
        T.machine(self); stand = Lists(); b = batch.Batch("t1", lanes=3, jobs=stand, only=list(only)); stand.films = lambda: b.mine
        return b, b.go(), stand

    def test_the_list_is_cleaned_and_nobody_on_it_is_a_child(self):
        cast = C.clean(LIST)
        self.assertEqual([p["id"] for p in cast["people"]], ["maa", "nidhi", "chotu"], "ids are small letters and nobody comes twice")
        self.assertEqual(cast["people"][2]["age"], C.GROWN, "a child on the list becomes a grown-up: no film shows a child")
        self.assertEqual(len(cast["places"]), 4); self.assertEqual(cast["serves"], {"Idea a": ["maa", "nidhi"]})
        self.assertIn("- maa: the mother, 52 years old. grey bun, green suit", C.rows_of(cast)); self.assertIn("- pup (animal)", C.rows_of(cast))

    def test_every_script_is_written_for_the_list_before_any_stage_stands(self):
        b, out, stand = self.go(True)
        self.assertEqual((out["state"], out["made"]), ("DONE", 2)); self.assertEqual(stand.order.count(("cast", b.mine[0]["group"])), 1, "one list for the format")
        scripts = [i for i, (role, _) in enumerate(stand.order) if role == "script"]; scene = next(i for i, (role, _) in enumerate(stand.order) if role == "scene")
        self.assertEqual(len([i for i in scripts if i < scene]), 2, "both stories were written before the first stage was begun")
        self.assertTrue(all("THE WORLD THESE VIDEOS WILL BE SHOT IN" in p and "- nidhi: her grown daughter, 26 years old" in p for p in self.told(stand, "script")[:2]))
        first = stand.prompts["scene"][0]
        self.assertIn("THE WORLD'S LIST", first); self.assertIn("Build ALL of it into stage.tsx", first); self.assertIn("- maa: the mother, 52 years old", first)
        self.assertNotIn("THE WORLD'S LIST", stand.prompts["scene on stage"][0], "only the one who builds the stage is told to build it")
        self.assertEqual(b.s["casts"][b.mine[0]["group"]]["people"][0]["id"], "maa", "the list is kept in the run's state")

    def told(self, stand, role):
        """The whole words a writer got: what stands in the system prompt is put back."""
        return stand.prompts[role]

    def test_without_the_switch_and_for_a_single_film_nothing_changes(self):
        b, out, stand = self.go(False)
        self.assertEqual(out["made"], 2); self.assertNotIn("cast", stand.calls); self.assertNotIn("casts", b.s)
        scripts = [i for i, (role, _) in enumerate(stand.order) if role == "script"]; scene = next(i for i, (role, _) in enumerate(stand.order) if role == "scene")
        self.assertEqual(len([i for i in scripts if i < scene]), 1, "as before: the second story waits for the stage")

    def test_a_format_with_one_film_gets_no_list_and_a_list_that_fails_costs_nothing(self):
        b, out, stand = self.go(True, only=("ig-01",))
        self.assertEqual(out["made"], 1); self.assertNotIn("cast", stand.calls)

    def test_what_the_stage_lacks_of_the_list_is_written_down(self):
        notes = []; desk = self.home / "desk"; desk.mkdir(); (desk / "stage.tsx").write_text("export const Maa = 1\nexport const NidhiFigure = 2\n", encoding="utf-8")
        b = type("B", (), dict(s=dict(casts=dict(g=C.clean(LIST))), build=dict(cast_plan=True), note=lambda self, *a, **k: notes.append(k)))()
        self.assertEqual(C.missing(b, dict(slot="ig-01", group="g"), desk), ["chotu", "pup"]); self.assertIn("chotu, pup", notes[0]["fault"])
        self.assertEqual(C.missing(b, dict(slot="ig-01", group="other"), desk), [])


if __name__ == "__main__":
    unittest.main()
