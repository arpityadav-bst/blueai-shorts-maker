"""The ready room of the skill and its copy for a brand (rooms/, scripts/batch_rooms.py, switch "starter"). The real builds are looked at by people; here only what can be told without them."""
import json, re, shutil, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import safe
import test_batch as T, test_fast as TF, test_shots as TS
from test_batch import batch, machine
from test_shots import VOCAB
import batch_fast, batch_play as P, batch_rooms as BR, shots as S

ROOMS = [r for r in sorted((HOME / "rooms").iterdir()) if r.is_dir()]
MINE = dict(name="Minto", word="soap", main="#224488", second="#EEAA33", form="tube")


class Ready(unittest.TestCase):
    """What every room in rooms/ must be, also the ones that are added later."""
    def test_a_room_is_whole_and_knows_no_brand(self):
        self.assertTrue(ROOMS)
        for r in ROOMS:
            with self.subTest(room=r.name):
                for name in (*BR.FILES, "board.json"): self.assertTrue((r / name).is_file(), name)
                self.assertRegex(r.name, r"^[a-z0-9]+(-[a-z0-9]+)*$"); self.assertFalse(r.name.endswith("-fine"))
                self.assertEqual(sorted(p.name for p in r.iterdir()), sorted((*BR.FILES, "board.json")), "nothing else travels with it")
                stage = (r / "stage.tsx").read_text(encoding="utf-8"); own = json.loads(re.search(r"^export const OWN\b[^=]*= (\{.*\});", stage, re.M).group(1))
                self.assertEqual((own["name"], own["word"]), ("YOUR BRAND", "")); self.assertIn(own["form"], BR.FORMS)
                for p in r.iterdir():
                    text = p.read_text(encoding="utf-8"); self.assertNotIn(chr(0x2014), text, p.name)
                    if p.suffix == ".tsx": self.assertLessEqual(len(text.splitlines()), 600, p.name)

    def test_its_list_is_complete_and_short_enough(self):
        """Whether it is the list of today's code is told by `scripts/batch_rooms.py NAME`, which needs the renderer; here only that no kind of it is gone from the code."""
        for r in ROOMS:
            with self.subTest(room=r.name):
                vocab = json.loads((r / "board.json").read_text(encoding="utf-8")); self.assertEqual(P.sound(vocab), [])
                self.assertLessEqual(len(S.words(vocab, story=True)), batch_fast.WORLD, "the chooser and the writers read the whole list")
                board = (r / "board.tsx").read_text(encoding="utf-8")
                for kind in vocab["kinds"]: self.assertRegex(board + (r / "stage.tsx").read_text(encoding="utf-8"), rf"\b{kind}\b")

    def test_its_example_can_be_played_with_and_without_a_product(self):
        for r in ROOMS:
            with self.subTest(room=r.name):
                vocab = json.loads((r / "board.json").read_text(encoding="utf-8")); shots = json.loads((r / "shots-example.json").read_text(encoding="utf-8"))
                self.assertLess((r / "shots-example.json").stat().st_size, P.EXAMPLE)
                for form in ("box", "none"):
                    got = BR.lesson(shots, dict(MINE, form=form)); self.assertEqual("product" in json.dumps(got), form != "none")
                    if form == "none": vocab = dict(vocab, kinds={k: dict(v, brand=True) if k == "sign" else v for k, v in vocab["kinds"].items() if k != "product"})
                    beats = [dict(n=b["n"], say="", show="", feel="plain", first_frame=i * 240, last_frame=i * 240 + 239) for i, b in enumerate(got["beats"])]
                    for b in got["beats"]: self.assertTrue(b["cam"], "no beat is left without a camera")
                    S.build(got, dict(frames=240 * len(beats), beats=beats), vocab, "instagram", "YOUR BRAND", checks=False)


class Own(unittest.TestCase):
    def own(self, **got): return BR.own(NS(brief=dict(brand="Minto")), got)

    def test_a_copy_in_another_name_is_foreign_and_a_product_goes_by_the_name_its_room_gives_it(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            there = Path(folder); self.assertFalse(BR.foreign(there, "A B")); (there / BR.OWNER).write_text(json.dumps(dict(own=dict(name="A&B"))), encoding="utf-8")
            self.assertEqual([BR.foreign(there, x) for x in ("A&B", "a & b.", "A B")], [False, False, True])
            (there / BR.OWNER).write_text(json.dumps(dict(own=dict(name="Dr. Coca-Cola's"))), encoding="utf-8"); self.assertFalse(BR.foreign(there, "Dr Coca Cola\u2019s"), "typed another way, the same brand")
        shots = dict(things=dict(t=dict(IS=1), p={"is": "tin"}), beats=[dict(n=1, cam=[dict(see=["p.top", "t"]), dict(see=["p"])], do=[dict(who="p"), dict(who="t")])])
        got = BR.lesson(shots, dict(MINE, form="none"), "tin"); self.assertEqual((list(got["things"]), got["beats"][0]["cam"], got["beats"][0]["do"]), (["t"], [dict(see=["t"])], [dict(who="t")]))

    def test_what_a_reader_answers_is_put_right_and_never_stops_an_order(self):
        self.assertEqual(self.own(word=" soap ", main="#224488", second="#eeaa33", form="Tube"), MINE)
        for bad in (dict(), dict(main="blue", second=None, form="a house", word=7), dict(main="#FFFFFF", second="#FFFFFE"), dict(main="#000000", second="#010101")):
            got = self.own(**bad); self.assertEqual((got["word"], got["form"], got["name"]), ("", "none", "Minto")); self.assertRegex(got["main"] + got["second"], r"^(#[0-9A-F]{6}){2}$")
            self.assertGreaterEqual(sum(abs(a - b) for a, b in zip(BR.spread(got["main"]), BR.spread(got["second"]))), 110); self.assertTrue(40 <= sum(BR.spread(got["main"])) / 3 <= 215)
        for word in ("Rs 99", "minto", "the best soap in town", "a.b"): self.assertEqual(self.own(word=word)["word"], "", word)

    def test_only_the_one_line_is_written_and_a_name_can_hold_any_sign(self):
        stage = (ROOMS[0] / "stage.tsx").read_text(encoding="utf-8"); odd = dict(MINE, name="O'Neil \"&\" S\\1 \\g<0> Süß")
        new = BR.signed(stage, odd); a, b = stage.splitlines(), new.splitlines(); self.assertEqual(len(a), len(b)); changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        self.assertEqual(len(changed), 1); self.assertEqual(json.loads(b[changed[0]].partition(" = ")[2].rstrip(";")), odd)
        with self.assertRaises(ValueError): BR.signed("export const A = 1;", MINE)


class Chooser(TF.Stock):
    world, colours = "home", {k: v for k, v in MINE.items() if k != "name"}
    def ask(self, role, film, prompt, need, **how):
        if role == "starter room":
            self.calls.append(role); self.told = prompt
            if isinstance(self.colours, Exception): raise self.colours
            return self.colours
        return super().ask(role, film, prompt, need, **how)


class Starter(unittest.TestCase):
    setUp = T.BatchTest.setUp
    timed = TS.PlayedTest.timed

    def run_(self, stand, only, grade="high", listed=None, prepare=None, **build):
        machine(self); self.timed(); TF.switched(self, **dict(dict(stage_stock=True, starter=True), **build))
        path = self.home / "runs/t1/batch.json"; cfg = json.loads(path.read_text(encoding="utf-8")); path.write_text(json.dumps(dict(cfg, grade=grade, art_style="high fidelity 3D, the user's words" if grade == "high" else "plain 3D")), encoding="utf-8")
        b = batch.Batch("t1", lanes=2, jobs=stand, only=only); stand.films = lambda: b.mine
        if prepare: prepare(b)
        self.read = []
        def read(B, home, name): self.assertTrue(home.name.endswith(".part") and "@v" in home.name, "core.clear refuses any other name beside real settings"); self.read.append((home / "stage.tsx").read_text(encoding="utf-8")); return VOCAB
        with patch.object(P, "listed", listed or read), patch.object(BR.core, "KIT", self.home / "a-kit"): batch_fast.stock(b)  # (the brand of these tests has characters of its own in the real skill)
        return b

    def test_a_new_brand_starts_in_the_room_copied_once_in_its_name(self):
        stand = Chooser(wrong=0); before = {p.name: p.read_bytes() for p in (HOME / "rooms/home").iterdir()}
        b = self.run_(stand, ["ig-01", "yt-01"]); there = b.stages / "home-fine"
        self.assertEqual((stand.calls.count("stage stock"), stand.calls.count("starter room"), len(self.read)), (2, 1, 1), "two formats, one copy")
        self.assertEqual(set(b.s["stock"].values()), {"home-fine"}); self.assertEqual(b.home(b.cards["ig-01"]), there); self.assertTrue(P.ready(there)); self.assertEqual(batch_fast.kept(b), [there])
        self.assertIn(f'"name": {json.dumps(b.brief["brand"])}', (there / "stage.tsx").read_text(encoding="utf-8")); self.assertIn(b.brief["brand"], stand.told); self.assertNotIn("YOUR BRAND", self.read[0].split("export const SEAT")[0].split("export const OWN")[1])
        self.assertEqual(json.loads((there / BR.OWNER).read_text(encoding="utf-8"))["own"]["form"], "tube"); self.assertEqual([p.name for p in b.stages.iterdir()], ["home-fine"], "no half copy is left")
        self.assertEqual({p.name: p.read_bytes() for p in (HOME / "rooms/home").iterdir()}, before, "the skill's own room is never touched")
        self.assertIn("ready room home, copied as home-fine", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))
        again = Chooser(wrong=0); again.world = "home-fine"; c = self.run_(again, ["ig-01", "yt-01"]); self.assertEqual((again.calls, c.home(c.cards["ig-01"])), ([], there), "a later sitting asks nothing again")

    def test_without_the_switch_for_the_plain_grade_and_for_a_brand_with_its_own_setting_no_room_is_shown(self):
        for how in (dict(starter=False), dict(grade="plain")):
            stand = Chooser(wrong=0); b = self.run_(stand, ["ig-01"], **how); self.assertEqual((stand.calls, b.s.get("stock") or {}), ([], {}), how); self.assertFalse(b.stages.exists())
        def own(b): TF.StageStock.stage(self, b, "their-own-fine")
        stand = Chooser(wrong=0); stand.world = "their-own-fine"; b = self.run_(stand, ["ig-01"], prepare=own); self.assertIn("WORLD their-own-fine", stand.shown); self.assertNotIn("WORLD home", stand.shown); self.assertNotIn("starter room", stand.calls)
        shutil.rmtree(b.stages); (b.dir / "state.json").unlink()
        for name, board in (("their-plain-one", True), ("unfinished-fine", False)):  # another grade, or not finished: it is still a setting of their own
            stand = Chooser(wrong=0); b = self.run_(stand, ["ig-01"], prepare=lambda b: TF.StageStock.stage(self, b, name, board=board)); self.assertEqual(stand.calls, [], name); shutil.rmtree(b.stages); (b.dir / "state.json").unlink(missing_ok=True)
        kit = self.home / "a-kit"; own = kit / "brands" / b.stages.name / "src"; own.mkdir(parents=True); (own / "hero.tsx").write_text("export const Hero = 1", encoding="utf-8")
        with patch.object(BR.core, "KIT", kit): self.assertEqual(BR.offered(b, []), [], "a brand with characters drawn for it")
        with patch.object(BR.core, "KIT", self.home / "no-kit"): self.assertEqual([r.name for r in BR.offered(b, [])], [r.name for r in ROOMS])
        self.assertEqual(BR.offered(NS(build=b.build, fine=True, stages=b.stages.parent), []), [], "a name without a Latin letter has no folder of its own")

    def test_none_is_an_answer_and_a_copy_that_fails_leaves_the_order_as_before(self):
        stand = Chooser(wrong=0); stand.world = "none"; b = self.run_(stand, ["ig-01"]); self.assertEqual(list(b.s["stock"].values()), [""]); self.assertFalse(b.stages.exists()); self.assertEqual(b.home(b.cards["ig-01"]), b.stage_of(b.cards["ig-01"]))
        (b.dir / "state.json").unlink()
        def broken(B, home, name): raise P.Fault("The board is not complete")
        stand = Chooser(wrong=0); b = self.run_(stand, ["ig-01", "yt-01"], listed=broken); self.assertEqual(stand.calls.count("starter room"), 1, "what does not build for one format is not tried for the next"); self.assertEqual(b.s["stock"], {}); self.assertEqual(list(b.stages.iterdir()), []); self.assertIn("The board is not complete", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))

    def test_a_stop_an_empty_answer_a_killed_start_and_a_quicker_run(self):
        stand = Chooser(wrong=0); stand.colours = batch_fast.J.Limit("the week is used up", "week"); b = self.run_(stand, ["ig-01"]); self.assertTrue(b.stop); self.assertEqual((b.s["stock"], b.stages.exists()), ({}, False))
        left = b.stages / ".room-t1-home@v0.part"; left.mkdir(parents=True); (left / "stage.tsx").write_text("half", encoding="utf-8")
        stand = Chooser(wrong=0); stand.colours = {}; b = self.run_(stand, ["ig-01"]); self.assertEqual([p.name for p in b.stages.iterdir()], ["home-fine"], "what a killed start left is gone"); self.assertEqual(json.loads((b.stages / "home-fine" / BR.OWNER).read_text(encoding="utf-8"))["own"]["form"], "none")
        shutil.rmtree(b.stages); (b.dir / "state.json").unlink(); real = BR.os.replace
        def late(a, z):
            if Path(z).name == "home-fine": shutil.copytree(a, z); raise PermissionError("the other run was quicker")
            return real(a, z)
        with patch.object(BR.os, "replace", late): b = self.run_(Chooser(wrong=0), ["ig-01"])
        self.assertEqual((list(b.s["stock"].values()), [p.name for p in b.stages.iterdir()]), (["home-fine"], ["home-fine"]))
        self.assertEqual(BR.furnish(b, ROOMS[0]).name, "home-fine"); theirs = NS(stages=b.stages, brief=dict(b.brief, brand=b.brief["brand"] + " & Co"), root=b.root, jobs=b.jobs)
        with self.assertRaisesRegex(ValueError, "another brand's name"): BR.furnish(theirs, ROOMS[0])

    def test_its_colours_come_from_the_brand_and_the_place_from_the_room(self):
        path = self.home / "runs/t1/brief.json"; path.write_text(json.dumps(dict(json.loads(path.read_text(encoding="utf-8")), identity=dict(colours=[dict(hex="#1fa86b")]))), encoding="utf-8")
        stand = Chooser(wrong=0); self.run_(stand, ["ig-01"]); self.assertIn("#1FA86B", stand.told); self.assertIn("young woman", stand.told); self.assertNotIn("sofa", BR.ASK)

    def test_a_second_room_is_offered_beside_the_first_without_a_change_of_the_code(self):
        rooms = self.home / "more-rooms"; shutil.copytree(HOME / "rooms/home", rooms / "home"); shutil.copytree(HOME / "rooms/home", rooms / "shop"); (rooms / "half").mkdir()
        with patch.object(BR, "ROOMS", rooms):
            stand = Chooser(wrong=0); b = self.run_(stand, ["ig-01"]); self.assertIn("WORLD home\n", stand.shown); self.assertIn("WORLD shop\n", stand.shown); self.assertNotIn("half", stand.shown)
            stand = Chooser(wrong=0); stand.world = "shop"; b = self.run_(stand, ["yt-01"]); self.assertIn("WORLD home-fine\n", stand.shown); self.assertNotIn("WORLD home\n", stand.shown); self.assertEqual(b.home(b.cards["yt-01"]).name, "shop-fine")


if __name__ == "__main__":
    unittest.main(verbosity=2)
