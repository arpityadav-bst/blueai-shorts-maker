"""Any brand on any computer: the example briefs, the owner's rules, the first small set, the kind of set, the brand's own face, the page about a brand, the setup's film."""
import contextlib, io, json
from support import *
import batch_rules, batch_upstream, core, face, first_set, order, wishes
sys.path[:0] = [str(core.KIT), str(core.KIT / "adapters")]
HERE = core.KIT / "references/examples"


def said(**more):
    return dict(dict(brand="Minto", said="make films", videos={"youtube": 5}, stop="films", references=[]), **more)


class Home(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.home = Path(tmp.name)
        for m in (patch.object(core, "HOME", self.home),): m.start(); self.addCleanup(m.stop)

    def run_of(self, name, brand="Minto", made=0, cfg=None, **brief):
        folder = self.home / "runs" / name; put(folder / "brief.json", dict(dict(brand=brand, product_kind="toothpaste"), **brief)); put(folder / "batch.json", cfg or {"grade": "plain"})
        put(folder / "batch/state.json", dict(films={f"yt-{i:02}": dict(slot=f"yt-{i:02}", state="done", idea={}) for i in range(1, made + 1)})); return folder

    def notes(self, name, words):
        path = self.home / "state/brand-notes" / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(words, encoding="utf-8"); return path


class Examples(unittest.TestCase):
    def test_both_invented_briefs_pass_the_brief_check_and_say_that_they_are_invented(self):
        for name in ("product", "app"):
            b = core.read(HERE / f"brief-{name}.json"); core.brand.brief(b); self.assertTrue(b["made_up"]); self.assertFalse(b["assets"])
            self.assertEqual({f["source"] for f in b["facts"].values()}, {"made up for the example"}); self.assertEqual({f["expires"] for f in b["facts"].values()}, {None})

    def test_an_invented_brand_is_only_ever_a_test(self):
        with TemporaryDirectory() as d:
            root = Path(d); put(root / "brief.json", core.read(HERE / "brief-product.json")); cfg = dict(art_style="plain 3D toon")
            with self.assertRaisesRegex(ValueError, "made_up"): batch_rules.settings(root, "t", cfg, {}, "en")
            batch_rules.settings(root, "t", dict(cfg, purpose="test"), {}, "en")
            import deliver; put(root / "runs/t/brief.json", core.read(root / "brief.json")); put(root / "runs/t/batch.json", dict(purpose="test", purpose_lifted="yes, upload them"))
            with patch.object(deliver, "ROOT", root): self.assertEqual(deliver.tests(["t"]), ["t"])


class Notes(Home):
    def test_the_shipped_rules_are_read_only_where_nobody_wrote_their_own(self):
        self.assertIn("Three moments to ask", order.brand_notes("Minto")); self.notes("_all.md", "mine"); self.assertEqual(order.brand_notes("Minto"), "mine")


class Set(Home):
    def test_a_new_brand_gets_a_small_set_first_until_films_are_there(self):
        o = said(); self.assertIn("3 films first, then the other 2", first_set.line(o)); got = first_set.told(o, {}, dict(state="GO")); self.assertIn("--only", got["first_set"])
        self.run_of("a", made=3, cfg=dict(purpose="test")); self.assertTrue(first_set.due(o))  # films of a test show nobody anything
        self.run_of("b", made=3); self.assertFalse(first_set.due(o)); self.assertIn("look is new", first_set.due(o, dict(grade="high", art_style="x"))); self.assertFalse(first_set.due(o, dict(grade="plain", art_style="x")))

    def test_it_is_not_offered_where_nobody_needs_it(self):
        for more in (dict(videos={"youtube": 3}), dict(first_set="no"), dict(stop="ideas"), dict(scripts="wait"), dict(decide="you decide", decide_covers=["all"])):
            self.assertFalse(first_set.due(said(**more)), more)
        self.assertTrue(first_set.due(said(decide="you pick the voice", decide_covers=["voice"]))); self.assertNotIn("first_set", first_set.told(said(), {}, dict(state="ASK")))

    def test_the_kind_of_set(self):
        self.assertEqual(first_set.shape(said(), None), "test"); self.assertEqual(first_set.shape(said(videos={"instagram": 30}), "file"), "stock"); self.assertEqual(first_set.shape(said(shape="series"), None), "series")
        h = dict(ready=[], formats=[], results=None); self.assertEqual(wishes.suggested(said(shape="series"), h), 1); self.assertEqual(wishes.suggested(said(), h), 3)
        with self.assertRaisesRegex(ValueError, "shape is one of"): wishes.tidy(said(shape="heap"), h)
        root = self.home / "r"; put(root / "request.json", dict(order=dict(shape="series"))); self.assertIn("the same people come back", batch_upstream.Up(root, dict(brand="x")).purpose())

    def test_reels_only_can_be_picked(self):
        q = next(q for q in wishes.questions(said(videos={}), dict(new=True, before=[], ready=[], results=None)) if q["field"] == "videos")
        self.assertIn({"instagram": 2}, [x["value"] for x in q["options"]]); self.assertLessEqual(len(q["options"]), 4)


class Face(Home):
    def batch(self, folder, **cfg):
        return NS(brief=core.read(folder / "brief.json"), cfg=dict(dict(grade="high", art_style="toon, high fidelity"), **cfg), cards={"yt-01": {}}, home=lambda card: self.home / "state/stages/minto/shelf-fine")

    def test_the_first_real_order_writes_it_and_later_ones_are_held_against_it(self):
        folder = self.run_of("a", identity=dict(colours=[dict(hex="#1fa86b"), dict(hex=""), dict(hex="green")])); done = [dict(slot="yt-01")]; put(self.home / "state/stages/minto/shelf-fine/people.json", {"she": "Rina"})
        face.keep(self.batch(folder, purpose="test"), done); self.assertFalse(face.of("Minto")); face.keep(self.batch(folder), []); self.assertFalse(face.of("Minto"))
        face.keep(self.batch(folder), done); mine = face.of("Minto"); self.assertEqual((mine["look"], mine["palette"], mine["people"], mine["voice"]), ("high toon", ["#1FA86B"], "minto/shelf-fine/people.json", "the free one"))
        face.keep(self.batch(folder, grade="plain"), done); self.assertEqual(face.of("Minto"), mine)  # once
        self.assertFalse(face.against("Minto", dict(grade="high", art_style="x"))); self.assertEqual(len(face.against("Minto", dict(grade="plain", art_style="x", voice="fal:eleven-v3:Ann"))), 2)
        self.assertIn("against_the_face", face.told("Minto", dict(grade="plain", art_style="x"), {})); self.assertEqual(face.told("Other", {}, {"a": 1}), {"a": 1})

    def test_it_joins_the_notes_that_are_there(self):
        path = self.notes("minto.md", "# Minto\n- never pink\n"); folder = self.run_of("a"); face.keep(self.batch(folder), [dict(slot="yt-01")]); words = path.read_text(encoding="utf-8")
        self.assertIn("never pink", words); self.assertEqual(words.count("- face:"), 1); self.assertNotIn("brand_colours", face.handed(dict(brand="Minto")))

    def test_the_drawer_gets_at_most_four_colours(self):
        b = dict(brand="New", identity=dict(colours=[dict(hex=f"#00000{i}") for i in range(6)])); self.assertEqual(len(face.handed(b)["brand_colours"]["hex"]), 4)

    def test_the_page_about_a_brand(self):
        folder = self.run_of("a", facts={"f1": dict(statement="The key <clicks>", distinctive=True)}, no_go=["prices"], made_up=True); self.notes("minto.md", "- seen by the brand: yes")
        page = Path(face.sheet("a")["file"]).read_text(encoding="utf-8")
        for words in ("The key &lt;clicks&gt;", "prices", "Seen by the brand: yes", "An invented brand"): self.assertIn(words, page)
        self.assertEqual(folder, Path(face.sheet("a")["file"]).parent)


class Setup(unittest.TestCase):
    def go(self, args, todo=(), made=None):
        import setup; out = io.StringIO()
        with patch.object(setup, "plan", return_value=list(todo)), patch.object(setup, "left", return_value=[]), patch.object(setup, "signed_in", return_value=""), patch.object(setup, "film", return_value=made or ({}, "no renderer")) as film,\
             patch.object(sys, "argv", ["setup.py", *args]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): code = setup.main()
        return json.loads(out.getvalue()), film.call_count, code

    def test_ready_after_an_install_only_with_a_film(self):
        ran = []; part = ("a part", 1, lambda: ran.append(1))
        got, films, code = self.go(["--yes", "yes, install it"], [part]); self.assertEqual((got["status"], films, code, ran), ("LEFT", 1, 1, [1])); self.assertIn("no renderer", got["still"])
        self.assertEqual(self.go(["--yes", "yes, install it"], [part], (dict(film="f.mp4"), ""))[0]["status"], "READY")

    def test_the_film_alone_never_installs(self):
        ran = []; part = ("a part", 1, lambda: ran.append(1)); got, films, _ = self.go(["--film"], [part]); self.assertEqual((got["status"], got["missing"], films, ran), ("LEFT", ["a part"], 0, []))
        self.assertEqual(self.go(["--film"], [], (dict(film="f.mp4"), ""))[0]["status"], "READY"); self.assertEqual(self.go([])[1], 0)


if __name__ == "__main__": unittest.main()
