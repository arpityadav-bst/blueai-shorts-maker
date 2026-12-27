"""Step 13: the kit's own body, a brand's things kept for its next setting, and three cures for a film that was watched."""
import safe
import json, shutil, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "adapters")]
import core, production, batch_after as A, batch_film as F, batch_jobs as J, batch_library as L, studio

SIGN = 'import React from "react";\nimport { G } from "./core";\n// BRAND THING ZorblatSign\n/** the board */\nexport const ZorblatSign = () => <group />;\n// END BRAND THING\n{more}export const pose = 1;\n'
MAN = '''import React from "react";
import { bodyAll } from "./probe";
export default () => <group>{bodyAll(3).head[1]}</group>;
'''
PROBE = '''import { BodyAt, bodyStand, bodySit, bodyWalk, bodyHold, bodyReach, bodyStartle, bodyJump, bodyBreath, bodyBlink, bodyJoints, bodyToWorld, bodyToLocal, bodyStride } from "./body";
const at: BodyAt = { p: [2, 0, 1], ry: 0.7 };
export const bodyAll = (f: number) => bodyJoints(bodyBreath(bodyJump(bodyStartle(bodyReach(at, bodyHold(bodyWalk(f), [0, 1, 0.3]), "hl", [2, 1, 2]), f, 4), f, 9), f));
const out = [bodyStand, bodySit, bodyAll(12), bodyToLocal(at, bodyToWorld(at, [1, 2, 3])), bodyBlink(3), bodyStride]; declare const process: any; process.stdout.write(JSON.stringify(out));
'''


class Things(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.old = production.library, L.alone; production.library = lambda brand: self.tmp / "library"; production.catalog.cache_clear(); self.said = []
        self.batch = NS(cfg={}, brief=dict(brand="Zorblat"), note=lambda file, **row: self.said.append(row["fault"])); L_alone = lambda build, name: ""; self.fine = L_alone

    def tearDown(self):
        production.library, L.alone = self.old; production.catalog.cache_clear(); shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, more=""):
        folder = self.tmp / "build"; (folder / "src").mkdir(parents=True, exist_ok=True); (folder / "src/stage.tsx").write_text(SIGN.replace("{more}", more), encoding="utf-8"); return folder

    def test_the_second_setting_of_a_brand_finds_the_things_of_the_first(self):
        self.assertEqual(L.keep(self.batch, self.build(), self.fine), ["ZorblatSign"])
        files, pieces, _ = production.catalog("Zorblat"); self.assertIn("ZorblatSign.tsx", files); self.assertEqual(pieces["ZorblatSign"], ["ZorblatSign.tsx"])
        self.assertIn("the board", "\n".join(F.listing({"ZorblatSign.tsx": files["ZorblatSign.tsx"]})))

    def test_a_second_thing_of_the_same_name_is_refused_and_the_catalog_still_reads(self):
        L.keep(self.batch, self.build(), self.fine); first = (self.tmp / "library/ZorblatSign.tsx").read_text(encoding="utf-8")
        self.assertEqual(L.keep(self.batch, self.build("// another\n"), self.fine), []); self.assertIn("already", self.said[-1])
        self.assertEqual((self.tmp / "library/ZorblatSign.tsx").read_text(encoding="utf-8"), first); production.catalog("Zorblat")

    def test_what_cannot_stand_alone_or_is_wrongly_named_or_comes_from_a_test_is_not_kept(self):
        self.assertEqual(L.keep(self.batch, self.build(), lambda build, name: "error TS2304"), []); self.assertIn("stand alone", self.said[-1])
        things, no = L.marked(SIGN.replace("{more}", "").replace("ZorblatSign", "sign"), "Zorblat"); self.assertEqual(things, {}); self.assertTrue(no)
        self.assertEqual(L.keep(NS(cfg=dict(purpose="test"), brief=self.batch.brief, note=self.batch.note), self.build(), self.fine), [])

    def test_the_writer_of_a_first_setting_is_told_of_the_body_and_the_brands_things(self):
        said = J.FIRST.replace("{brand}", L.short("Fox Tea")); self.assertIn("body.tsx", said); self.assertIn("// BRAND THING FoxSign", said); self.assertNotIn("{brand}", said)


class Body(unittest.TestCase):
    def test_a_small_scene_that_uses_only_the_kits_body_compiles_and_its_joints_hold(self):
        tsc = studio.RUNTIME / "node_modules/typescript/bin/tsc"
        if not tsc.is_file(): self.skipTest("the renderer is not on this computer")
        room = studio.RUNTIME / "v3-local/test-body"; shutil.rmtree(room, ignore_errors=True); (room / "src").mkdir(parents=True)
        try:
            for x in ("body.tsx", "core.tsx", *(p.name for p in (ROOT / "studio-kit/src").glob("looks*.tsx"))): shutil.copyfile(ROOT / "studio-kit/src" / x, room / "src" / x)
            (room / "src/voice.json").write_text('{"caps": []}', encoding="utf-8"); (room / "src/probe.tsx").write_text(PROBE, encoding="utf-8"); (room / "src/man.tsx").write_text(MAN, encoding="utf-8")
            code, out = F.run(room, "node", tsc, *L.CHECK, "src/man.tsx"); self.assertEqual(code, 0, out[:600])
            names = L.re.findall(r"^export (?:const|type|function) (\w+)", (room / "src/body.tsx").read_text(encoding="utf-8"), L.re.M); self.assertTrue(names and all(n.lower().startswith("body") for n in names), names)
        finally: shutil.rmtree(room, ignore_errors=True)


BEATS = [dict(n=1, say="Mia waits.", show="Mia at the door", start_s=0, end_s=2), dict(n=2, say="", show="the lift creeps", start_s=2, end_s=6), dict(n=3, say="Her cousin eats the wheel again.", show="cake", start_s=6, end_s=9), dict(n=4, say="", show="the end", start_s=9, end_s=11)]
TWO = dict(text='2 people would not miss this beat: "the lift creeps". Where: beat 2, 2 to 6 s', said_by=2, beat=2)
ODD = dict(text="I did not understand what eats the wheel again means", beat=3)


class After(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.film = dict(slot="yt-01", title="T", name_on="beat 3 on the box", beats=[dict(b) for b in BEATS], seen=[{}], idea=dict(title="T")); self.notes, self.asked = [], []
        self.way = NS(lengths=1, desk=self.tmp)
        self.batch = NS(build=dict(new_line=True, drop_beat=True, rescue_voice=True), lang="en", brief=dict(brand="Zorblat", facts=dict(a=dict(statement="A wheel decides"))), note=lambda file, **row: self.notes.append(row), save=lambda: None, speed=lambda film: 1.1,
                        speak=lambda beats, speed: [[0.0] * F.RATE if b.get("say") else None for b in beats], jobs=NS(ask=self.answer)); self.fine = "yes"

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def answer(self, role, slot, prompt, need, **how):
        self.asked.append(role); return dict(say="Her cousin gets the slice again.") if role == "new line" else dict(fine=self.fine, problem="untrue")

    def test_all_three_are_off_unless_named(self):
        for b in (dict(), core.switches({})): self.assertIsNone(A.wanted(NS(build=b), self.film, self.way, [TWO, ODD], []))
        self.assertFalse(A.told(NS(build={}), dict(self.film, idea=dict(words="none")), None))

    def test_only_a_played_film_with_nothing_broken_gets_one(self):
        self.assertIsNone(A.wanted(self.batch, self.film, None, [ODD], [])); self.assertIsNone(A.wanted(self.batch, self.film, self.way, [ODD, dict(text="Never allowed: a child")], []))

    def test_one_line_is_said_anew_once_and_held_against_the_facts(self):
        cut = A.wanted(self.batch, self.film, self.way, [ODD], []); self.assertEqual((cut["what"], cut["beat"]), ("new line", 3))
        self.assertTrue(A.cure(self.batch, self.film, self.way, cut)); self.assertEqual(self.film["beats"][2]["say"], "Her cousin gets the slice again."); self.assertEqual(self.asked, ["new line", "new line true"])
        self.assertAlmostEqual(self.film["beats"][1]["end_s"] - self.film["beats"][1]["start_s"], 4, 1); self.assertIsNone(A.wanted(self.batch, self.film, self.way, [ODD], []))

    def test_a_line_the_fact_checker_refuses_never_reaches_the_film(self):
        self.fine = "no"; cut = A.wanted(self.batch, self.film, self.way, [ODD], []); self.assertFalse(A.cure(self.batch, self.film, self.way, cut)); self.assertEqual(self.film["beats"][2]["say"], BEATS[2]["say"])

    def test_a_silent_beat_goes_only_when_two_would_not_miss_it(self):
        self.assertIsNone(A.wanted(self.batch, self.film, self.way, [dict(TWO, said_by=1)], [])); cut = A.wanted(self.batch, self.film, self.way, [TWO], [])
        step = lambda t, **k: dict(t=t, **k); shots = dict(things={}, beats=[dict(n=1, cam=[], do=[step(0, who="mia", at=[0, 0, 0])]), dict(n=2, cam=[], do=[step(1, who="mia", go=[2, 0, 0], gait="walk", len=1), step(1, sound="ding")]), dict(n=3, cam=[], do=[step(0, who="cake", at=[1, 0, 0])]), dict(n=4, cam=[], do=[])])
        core.write_json(self.tmp / "shots.json", shots, replace=True); self.assertTrue(A.cure(self.batch, self.film, self.way, cut)); now = core.read(self.tmp / "shots.json")["beats"]
        self.assertEqual([b["n"] for b in now], [1, 2, 3]); self.assertEqual(now[1]["do"][0], dict(t=0, who="mia", at=[2, 0, 0])); self.assertEqual(len(now[1]["do"]), 2); self.assertEqual(len(self.film["beats"]), 3); self.assertEqual(self.film["name_on"], "beat 2 on the box")

    def test_what_a_dropped_beat_left_behind_is_whole_and_in_order(self):
        step = lambda t, **k: dict(t=t, **k); shots = dict(beats=[dict(n=1, do=[]), dict(n=2, do=[step("end", who="mia", at=[9, 0, 0]), step(.2, who="mia", at=[1, 0, 0]), step(1, who="cup", poof=True), step(1, who="mia", still=True)]), dict(n=3, do=[step("word", who="mia", mood="shock")])])
        now = A.without(shots, 2)["beats"]; self.assertEqual([b["n"] for b in now], [1, 2]); left = now[1]["do"][:-1]; self.assertEqual([s for s in left if "at" in s][-1]["at"], [9, 0, 0]); self.assertIn(dict(t=0, who="cup", hide=True), left); self.assertIn(dict(t=0, who="mia", still=True), left)
        now = A.without(shots, 2, held=True)["beats"]; self.assertEqual({s["t"] for s in now[0]["do"]}, {"end"}); self.assertEqual(len(now[1]["do"]), 1)

    def test_a_stop_in_the_middle_of_a_cut_never_takes_a_second_beat(self):
        beats = [dict(n=n, cam=[], do=[]) for n in range(1, 5)]; core.write_json(self.tmp / "shots.json", dict(beats=beats), replace=True); film = dict(self.film, beats=[dict(b) for b in BEATS])
        A.drop(self.batch, film, self.way, dict(beat=2)); again = dict(self.film, beats=[dict(b) for b in BEATS]); A.drop(self.batch, again, self.way, dict(beat=2)); self.assertEqual(len(core.read(self.tmp / "shots.json")["beats"]), 3)

    def test_the_silent_script_that_was_given_up_never_comes_back(self):
        lost = dict(self.film, idea=dict(title="T", words="none"), sound=dict(beats=[]), turns={"beat": 1}, seen=[dict(found=[A.V.C.LOST + ": who?"])]); self.assertTrue(A.told(self.batch, lost, None)); self.assertNotIn("sound", lost); self.assertEqual(lost["turns"], {"beat": 1, "voice": 1}); self.assertFalse(A.V.back(lost))

    def test_a_silent_film_nobody_followed_gets_a_narrator_once(self):
        lost = dict(self.film, idea=dict(title="T", words="none"), state="build", seen=[dict(found=[A.V.C.LOST + ": who is she?"])]); self.assertTrue(A.told(self.batch, lost, None)); self.assertEqual((lost["state"], lost["idea"]["words"]), ("script", "told"))
        lost.update(idea=dict(title="T", words="none"), seen=[dict(found=[A.V.C.LOST + ": x"])], turns=dict(voice=1)); self.assertFalse(A.told(self.batch, lost, None))
        self.assertFalse(A.told(self.batch, dict(self.film, idea=dict(words="none"), seen=[dict(found=["The story felt stopped"])]), None))


if __name__ == "__main__":
    unittest.main()
