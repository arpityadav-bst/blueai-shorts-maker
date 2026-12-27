"""The two sheets of looks, the pick by number, what is ready, and what a strong look asks of the batch. No provider, player, video or real state."""
import json, re, shutil, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe
import support
from support import core, read
import batch_film as F, batch_jobs as J, batch_sheets, batch_view, look_pick

ROOT = Path(core.__file__).resolve().parents[1]
WISH = ["Pristine PBR", "Low poly", "Toon cel + outline", "Gooch technical", "Voxel", "Velvet / felt", "Paper craft", "Isometric tri-tone", "Flat vector", "PS1 retro", "Moebius comic", "Pencil sketch", "1-bit dither", "Pixel art",
        "Watercolour", "Oil paint", "Comic halftone", "CRT television", "Engraving", "Ink wash (sumi-e)", "Chalkboard", "Film noir", "Thermal camera"]


class Sheets(unittest.TestCase):
    def test_both_sheets_ship_whole_with_the_skill(self):
        from PIL import Image
        for kind, count in (("threejs", 23), ("bought", 50)):
            folder, doc = look_pick.load(kind); rows = doc["looks"]
            self.assertEqual([r["number"] for r in rows], list(range(1, count + 1)), kind); self.assertEqual(len({r["id"] for r in rows}), count)
            for r in rows: self.assertTrue((folder / r["picture"]).is_file(), f"{kind} {r['number']}: its own picture is missing")
            with Image.open(folder / doc["sheet"]) as sheet: w, h = sheet.size
            boxes = [look_pick.box(doc["layout"], n, count) for n in range(count)]
            for x, y, bw, bh in boxes: self.assertTrue(0 <= x and x + bw <= w and 0 <= y and y + bh <= h, "a tile lies outside its sheet")
            self.assertEqual(len({(x, y) for x, y, _, _ in boxes}), count, "two looks share a tile")
        self.assertTrue((ROOT / "references/looks/bought/makers.json").is_file())

    def test_the_three_js_sheet_is_the_owners_list_and_no_other(self):
        rows = look_pick.load("threejs")[1]["looks"]
        self.assertEqual([r["name"] for r in rows], WISH); self.assertNotIn("clay", core.DRAWN); self.assertIn("lowpoly", core.DRAWN)
        for r in rows: self.assertTrue(r.get("seen") and "ready" in r, f"{r['id']}: a look says what a viewer sees and whether it is ready")

    def test_a_ready_look_says_on_what_it_was_seen_moving(self):
        for k, r in core.DRAWN.items():
            if k in core.READY: self.assertTrue(str(r.get("checked") or "").strip(), f"{k} is called ready and does not say on which film it was seen moving"); self.assertNotIn("why_not", r)
            else: self.assertNotIn("checked", r, f"{k}: seen moving, then it is ready"); self.assertTrue(str(r.get("why_not") or "").strip(), f"{k} is not ready and does not say why")
        self.assertEqual(len(core.DRAWN), 23)

    def test_the_page_says_of_every_look_what_the_list_says(self):
        page = (ROOT / "references/looks.md").read_text(encoding="utf-8"); rows = re.findall(r"^\| (\d+) \| ([^|]+) \| `(\w+)` \| (ready|NOT READY)", page, re.M)
        self.assertEqual([(int(n), name.strip(), k, state == "ready") for n, name, k, state in rows], [(r["number"], r["name"], k, bool(r.get("ready"))) for k, r in core.DRAWN.items()])
        for word in ("--catalogue threejs", "--catalogue bought", "--pick", "NOT READY YET", "not tried yet", "<Alive>"): self.assertIn(word, page)

    def test_the_gitignore_lets_the_sheets_into_the_repository(self):
        rules = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("*.jpg", rules); self.assertIn("!/references/looks/**/*.jpg", rules, "pictures are kept out of the repository; the sheets of looks are the exception")

    def test_no_look_names_a_studio_a_film_or_a_known_character(self):
        sys.path.insert(1, str(ROOT / "adapters")); import look_sample
        for kind in ("threejs", "bought"):
            for r in look_pick.load(kind)[1]["looks"]: self.assertIsNone(look_sample.NAMED.search(" ".join(str(r.get(k, "")) for k in ("name", "note", "prompt", "seen", "how"))), f"{kind} {r['number']}")


class Offer(unittest.TestCase):
    def setUp(self):
        self.room = Path(__import__("tempfile").mkdtemp(prefix="looks-")); self.addCleanup(shutil.rmtree, self.room, True)
        shutil.copytree(ROOT / "references/looks/threejs", self.room / "sheets/threejs")
    def mark(self, ready):
        card = self.room / "sheets/threejs/threejs-looks.json"; doc = read(card)
        for r in doc["looks"]:
            r["ready"] = r["id"] in ready; r.pop("why_not", None)
            if r["id"] == "voxel" and "voxel" not in ready: r["why_not"] = "the cubes flicker"
        card.write_text(json.dumps(doc), encoding="utf-8")

    def test_a_look_that_is_not_ready_is_greyed_on_the_sheet_and_named_with_its_reason(self):
        from PIL import Image
        self.mark({r for r in core.DRAWN if r not in ("voxel", "sketch")}); got = look_pick.offer("threejs", self.room / "out", root=self.room / "sheets")
        self.assertEqual([(x["number"], x["why"]) for x in got["not_ready"]], [(5, "the cubes flicker"), (12, "not yet seen moving on a finished film")])
        self.assertEqual(Path(got["picture"]).parent, self.room / "out", "the sheet that ships is never drawn on")
        doc = read(self.room / "sheets/threejs/threejs-looks.json"); was, now = Image.open(self.room / "sheets/threejs" / doc["sheet"]).convert("L"), Image.open(got["picture"]).convert("L")
        def light(im, n): x, y, w, h = look_pick.box(doc["layout"], n - 1, 23); return sum(im.crop((x, y + 100, x + w, y + 400)).resize((8, 8)).getdata()) / 64
        self.assertLess(light(now, 5), light(was, 5) * .6); self.assertLess(light(now, 12), light(was, 12) * .6); self.assertAlmostEqual(light(now, 4), light(was, 4), delta=3)
        self.assertEqual([x["ready"] for x in got["looks"]].count(False), 2); self.assertIn("greyed out", got["say"])

    def test_when_every_look_is_ready_the_owners_picture_is_shown_as_it_is(self):
        self.mark(set(core.DRAWN)); got = look_pick.offer("threejs", self.room / "out", root=self.room / "sheets")
        self.assertEqual(Path(got["picture"]), self.room / "sheets/threejs/threejs-looks-catalog.jpg"); self.assertNotIn("not_ready", got); self.assertFalse((self.room / "out").exists())

    def test_the_bought_sheet_says_maker_cost_and_that_nothing_was_tried(self):
        got = look_pick.offer("bought", self.room / "out", films=10)
        self.assertEqual(len(got["looks"]), 50); self.assertTrue(all(not x["tried"] for x in got["looks"])); self.assertIn("not tried yet", got["say"])
        anime = next(x for x in got["looks"] if x["number"] == 31); self.assertTrue(any("Seedance 2.6" in c and "10 films" in c for c in anime["cost"]), anime["cost"])
        self.assertTrue(any("no price in our table yet" in c for x in got["looks"] for c in x["cost"]), "a maker we have no price for is said so, not left out")
        self.assertEqual(Path(got["picture"]).parent, self.room / "out")


class Pick(unittest.TestCase):
    def setUp(self):
        self.room = Path(__import__("tempfile").mkdtemp(prefix="pick-")); self.addCleanup(shutil.rmtree, self.room, True)
        shutil.copytree(ROOT / "references/looks/threejs", self.room / "sheets/threejs"); card = self.room / "sheets/threejs/threejs-looks.json"; doc = read(card)
        for r in doc["looks"]: r["ready"] = r["id"] != "voxel"
        card.write_text(json.dumps(doc), encoding="utf-8"); self.run_ = self.room / "run"; self.run_.mkdir()

    def test_the_number_writes_the_look_into_the_runs_settings_and_keeps_what_stood_there(self):
        support.put(self.run_ / "batch.json", dict(voice="v", grade="high", build=dict(route=True)))
        got = look_pick.pick(self.run_, "threejs", "12", "the pencil one please", root=self.room / "sheets"); card = read(self.run_ / "batch.json")
        self.assertEqual((got["state"], got["look3d"]), ("CHOSEN", "sketch")); self.assertEqual(card["build"], dict(route=True, look3d="sketch")); self.assertEqual((card["voice"], card["grade"]), ("v", "high"))
        self.assertEqual(card["art_style"], "three.js, look 12: Pencil sketch. the pencil one please")
        support.put(self.run_ / "batch.json", dict(art_style="drawn here, in high fidelity please", grade="high")); look_pick.pick(self.run_, "threejs", 9, "number nine", root=self.room / "sheets")
        self.assertEqual(read(self.run_ / "batch.json")["art_style"], "three.js, look 9: Flat vector. number nine (said before: drawn here, in high fidelity please)", "what the user said at the first step stays")
        look_pick.pick(self.run_, "threejs", 22, "no, noir", root=self.room / "sheets"); self.assertEqual(read(self.run_ / "batch.json")["art_style"], "three.js, look 22: Film noir. no, noir", "an earlier pick is not carried along")
        (self.run_ / "batch.json").unlink()
        look_pick.pick(self.run_, "threejs", 22, "noir", by="the assistant: 'you decide'", root=self.room / "sheets"); self.assertEqual(read(self.run_ / "batch.json")["art_style_by"], "the assistant: 'you decide'")
        look_pick.pick(self.run_, "threejs", 9, "flat, I choose it myself", root=self.room / "sheets"); self.assertNotIn("art_style_by", read(self.run_ / "batch.json"), "a pick of the user's own is not reported as chosen for them")

    def test_what_the_pick_writes_is_what_the_batch_accepts_for_every_look_whatever_looks_the_users_words_name(self):
        import batch_rules
        support.put(self.room / "brief.json", dict(brand="Nobody Known")); card = self.room / "sheets/threejs/threejs-looks.json"; doc = read(card)
        for r in doc["looks"]: r["ready"] = True
        card.write_text(json.dumps(doc), encoding="utf-8"); shutil.copyfile(self.room / "brief.json", self.run_ / "brief.json")
        with patch.object(core, "READY", list(core.DRAWN)):
            for r in doc["looks"]:
                for words in ("yes, this one", "like an anime, hand painted, glossy, not clay, realistic photo"):
                    (self.run_ / "batch.json").unlink(missing_ok=True); look_pick.pick(self.run_, "threejs", r["number"], words, root=self.room / "sheets")
                    batch_rules.settings(self.run_, "run", read(self.run_ / "batch.json"), {}, "en")  # look 1 holds the word pristine and look 15 the word watercolour: both were refused once

    def test_the_command_reads_its_words_by_their_place(self):
        import contextlib, io
        sys.path.insert(1, str(ROOT / "adapters")); import look_sample
        def call(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), patch.object(look_sample, "ROOT", self.room): code = look_sample.main(list(args))
            return code, out.getvalue()
        (self.room / "runs/12").mkdir(parents=True); (self.room / "runs/bought").mkdir()
        code, said = call("12", "--pick", "bought", "12"); self.assertEqual((code, json.loads(said)["look"]), (0, "Miniature world"), "a run named like the number is still the run")
        code, said = call("bought", "--catalogue", "bought"); self.assertEqual((code, json.loads(said)["state"]), (0, "SHEET")); self.assertTrue((self.room / "runs/bought/looks/ai-video-looks-catalog.jpg").is_file())
        code, said = call("typo", "--catalogue", "threejs"); self.assertEqual(code, 1); self.assertIn("no run folder", said); self.assertFalse((self.room / "runs/typo").exists(), "a mistyped run name makes no folder")
        code, said = call("typo", "--pick", "threejs", "12", "--words", "x"); self.assertEqual(code, 1); self.assertFalse((self.room / "runs/typo").exists())
        self.assertEqual(call("12", "--catalogue", "bought", "--pick", "bought", "3")[0], 2, "one of the two at a time")

    def test_a_look_that_is_not_ready_cannot_be_chosen_and_words_are_needed(self):
        with self.assertRaisesRegex(ValueError, "not ready"): look_pick.pick(self.run_, "threejs", 5, "cubes", root=self.room / "sheets")
        with self.assertRaisesRegex(ValueError, "own words"): look_pick.pick(self.run_, "threejs", 12, "", root=self.room / "sheets")
        with self.assertRaisesRegex(ValueError, "1 to 23"): look_pick.pick(self.run_, "threejs", 24, "x", root=self.room / "sheets")
        support.put(self.run_ / "batch.json", dict(way="clips", look="anime"))
        with self.assertRaisesRegex(ValueError, "clips"): look_pick.pick(self.run_, "threejs", 12, "pencil", root=self.room / "sheets")

    def test_a_bought_number_writes_nothing_and_says_what_comes_next(self):
        got = look_pick.pick(self.run_, "bought", 32, films=3)
        self.assertEqual((got["state"], got["look"], got["tried"]), ("NOT TRIED YET", "Soft hand-painted anime", False)); self.assertFalse((self.run_ / "batch.json").exists())
        self.assertIn("cannot be ordered yet", got["next"]); self.assertIn("owner's own word", got["next"]); self.assertNotIn("words_for_a_maker", got, "the sample's own scene is no brief for a maker")
        self.assertTrue(Path(got["picture"]).is_file(), "the picture is named where it lies"); self.assertTrue(any("by hand-in only" in c for c in got["cost"]), got["cost"])
        shutil.copytree(ROOT / "references/looks/bought", self.room / "sheets/bought"); card = self.room / "sheets/bought/looks.json"; doc = read(card)
        for r in doc["looks"]:
            if r["number"] == 32: r["tried"] = True; r["style"] = "soft hand-painted backgrounds, warm light"
        card.write_text(json.dumps(doc), encoding="utf-8"); got = look_pick.pick(self.run_, "bought", 32, root=self.room / "sheets")
        self.assertEqual((got["state"], got["words_for_a_maker"]), ("BOUGHT LOOK", "soft hand-painted backgrounds, warm light")); self.assertIn("bought-looks.md", got["next"])
        self.assertEqual(look_pick.kind_of("Three.js"), "threejs"); self.assertEqual(look_pick.kind_of("bought"), "bought")


class Rules(support.Base):
    def test_a_real_run_draws_only_a_ready_look_a_test_run_any(self):
        import batch_rules
        home = self.d.parents[1]; support.put(home / "runs/r/brief.json", dict(brand="Nobody Known"))
        def ask(**cfg): batch_rules.settings(home / "runs/r", "r", dict(cfg), {}, "en")
        with patch.object(core, "READY", ["sketch"]):
            ask(art_style="three.js, look 12: Pencil sketch. yes", build=dict(look3d="sketch")); ask(art_style="3D", build=dict(look3d="voxel"), purpose="test"); ask(art_style="3D", build=dict(look3d="clay"))
            with self.assertRaisesRegex(ValueError, "not ready"): ask(art_style="three.js, look 5: Voxel. the cubes", build=dict(look3d="voxel"))
            with self.assertRaisesRegex(ValueError, "never by hand"): ask(art_style="3D", build=dict(look3d="sketch"))
            with self.assertRaisesRegex(ValueError, "lost on the way"): ask(art_style="three.js, look 12: Pencil sketch. yes", build=dict(look3d="noir"))
            for lost in ("three.js, look 12: Pencil sketch. yes", "three.js, look 1: Pristine PBR. the glossy one", "three.js, look 15: Watercolour. painted"):  # the words came over and the look did not (a run taken over, notes without "build"): never a batch in the plain look
                with self.assertRaisesRegex(ValueError, "lost on the way"): ask(art_style=lost)
                with self.assertRaisesRegex(ValueError, "lost on the way"): ask(art_style=lost, build=dict(route=True))
            with self.assertRaisesRegex(ValueError, "never by hand"): ask(art_style="three.js, look 12: anything typed by hand", build=dict(look3d="sketch"))
            for said in ("3D, a flat and soft toon feeling", "3D, not like watercolour", "3D, no voxel or low poly", "3D, without pixel art", "3D, low poly"): ask(art_style=said)  # a look of the sheet is never read out of a sentence: without a pick the films are drawn as the setting was made, as before

    def test_a_run_is_drawn_in_one_look_once_a_film_of_it_exists(self):
        import batch_rules
        home = self.d.parents[1]; support.put(home / "runs/r/brief.json", dict(brand="Nobody Known")); state = dict(films={"ig-01": dict(state="done")})
        def ask(state, **cfg): batch_rules.settings(home / "runs/r", "r", dict(cfg), state, "en")
        with patch.object(core, "READY", list(core.DRAWN)):
            sketch = dict(art_style="three.js, look 12: Pencil sketch. yes", build=dict(look3d="sketch")); ask(state, **sketch); self.assertEqual(state["dress"], ["", "", "sketch"])
            with self.assertRaisesRegex(ValueError, "all look the same way"): ask(state, art_style="three.js, look 22: Film noir. now this", build=dict(look3d="noir"))
            with self.assertRaisesRegex(ValueError, "all look the same way"): ask(state, art_style="3D")
            old = dict(films={"ig-01": dict(state="done")}, dress=["", ""]); ask(old, art_style="3D"); ask(old, **sketch)  # a run from before the sheet kept two words: its drawn look was never written down and is not held against it
        run = home / "runs/p"; (run / "batch").mkdir(parents=True); support.put(run / "batch.json", dict(art_style="three.js, look 12: Pencil sketch. yes", build=dict(look3d="sketch"))); support.put(run / "batch/state.json", dict(films={"ig-01": dict(state="done"), "ig-02": dict(state="script")}))
        with patch.object(core, "READY", list(core.DRAWN)):
            with self.assertRaisesRegex(ValueError, "one look"): look_pick.pick(run, "threejs", 22, "noir now")
            look_pick.pick(run, "threejs", 12, "the same again"); self.assertEqual(read(run / "batch.json")["build"]["look3d"], "sketch")

    def test_a_look_that_was_picked_comes_over_whole_into_a_new_run_and_from_the_notes(self):
        import order as O
        old, new = self.d.parents[0] / "old", self.d.parents[0] / "new"; old.mkdir(parents=True); new.mkdir(parents=True)
        support.put(old / "request.json", dict(brand="B", research_started=__import__("datetime").datetime.now().astimezone().isoformat())); support.put(old / "fresh.json", {})
        support.put(old / "batch.json", dict(art_style="three.js, look 12: Pencil sketch. yes", build=dict(look3d="sketch", route=True, life=1), voice="v", cost_yes="yes", purpose="test"))
        support.put(new / "batch.json", dict(build=dict(route=True)))
        O.borrow(dict(scout_from="old", formats_from="fresh", brand="B"), new); got = read(new / "batch.json")
        self.assertEqual((got["art_style"], got["build"], got["voice"]), ("three.js, look 12: Pencil sketch. yes", dict(route=True, look3d="sketch"), "v"), "the look is the user's like its words; the other switches of that run are not"); self.assertNotIn("cost_yes", got); self.assertNotIn("purpose", got)

    def test_the_switch_takes_every_look_of_the_sheet_and_the_two_from_before(self):
        for name in ("", "toon", "sketch", "thermal", "clay", "pristine"): self.assertEqual(core.switches(dict(build=dict(look3d=name)))["look3d"], name)
        with self.assertRaisesRegex(ValueError, "look3d"): core.switches(dict(build=dict(look3d="plasticine")))


class Film(unittest.TestCase):
    def test_the_report_and_the_viewer_are_told_the_look(self):
        self.assertEqual(look_pick.told("sketch"), "look 12 of the three.js sheet, Pencil sketch"); self.assertEqual(look_pick.told(""), ""); self.assertEqual(look_pick.told("clay"), "clay")
        said = batch_view.worn(dict(dress=dict(look3d="sketch"))); self.assertIn("pencil", said); self.assertIn("no fault", said)
        for film in ({}, dict(dress=dict(look3d="")), dict(dress=dict(look3d="clay"))): self.assertEqual(batch_view.worn(film), "")

    def test_every_reader_who_is_shown_a_film_in_a_look_reads_first_that_it_is_meant_and_nobody_else(self):
        from types import SimpleNamespace as NS
        b = NS(s=dict(films={"ig-01": dict(dress=dict(look3d="sketch")), "ig-02": dict(dress=dict(look3d=""))}))
        self.assertIn("pencil", batch_view.told(b, "viewer", "ig-01")); self.assertIn("pencil", batch_view.told(b, "promise", "ig-01")); self.assertEqual(batch_view.told(b, "viewer", "ig-02"), "")
        self.assertEqual(batch_view.told(b, "eyes", "ig-01"), "", "the stills from before the render are plain: whoever looks at them is told nothing of a look"); self.assertEqual(batch_view.told(b, "viewer", "a-setting"), "")
        room = Path(__import__("tempfile").mkdtemp(prefix="told-")); self.addCleanup(shutil.rmtree, room, True); jobs = J.Jobs(room / "jobs.jsonl"); sent = []
        jobs.call = lambda folder, model, prompt, *a, **k: sent.append(prompt) or dict(result="fine", session_id="s1", usage={}); jobs.told = lambda role, key: batch_view.told(b, role, key)
        jobs.run("viewer", "ig-01", "WATCH", kind="reader", folder=room, tools="Read", blind=True); jobs.run("viewer answers", "ig-01", "ANSWER", kind="reader", folder=room, tools="Read", blind=True, resume="s1")
        jobs.run("stranger", "ig-01", "HEAR", kind="reader", folder=room, blind=True); jobs.run("shots", "ig-01", "WRITE", kind="writer", folder=room, tools="Read"); jobs.run("eyes", "ig-01", "STILLS", kind="reader", folder=room, tools="Read", blind=True)
        self.assertTrue(sent[0].startswith("The video is made on purpose to look like this:") and sent[0].endswith("WATCH")); self.assertEqual(sent[1:], ["ANSWER", "HEAR", "WRITE", "STILLS"], "a second turn, a reader without pictures, a writer and the stills are told nothing")

    def test_writers_are_told_what_the_look_cannot_show_and_menders_that_their_frames_are_plain(self):
        row = core.DRAWN["dither"]; said = J.styled(row); self.assertIn("only two colours", said); self.assertIn("no colour", said); self.assertIn("small face", said.lower()); self.assertEqual(J.styled(None), "")
        self.assertNotIn("..", said); self.assertIn("MIND: viewers saw the finished film in a look of its own", J.unstyled(row)); self.assertEqual(J.unstyled(None), "")
        for k in ("sketch", "engrave", "sumie", "noir", "dither", "thermal", "voxel", "pixel"): self.assertTrue(core.DRAWN[k].get("writer"), f"{k}: a writer has to know what this look cannot show")
        self.assertIn("leave its colours", J.look_again(["a.jpg"], [], "a cottage", styled=True)); self.assertNotIn("leave its colours", J.look_again(["a.jpg"], [], "a cottage"))
        play = (ROOT / "scripts/batch_play.py").read_text(encoding="utf-8"); self.assertIn("{look}", play[play.index('SHOTS = """'):play.index('SHOTS = """') + 200]); self.assertIn("look=J.styled(", play)

    def test_a_film_in_a_look_is_never_measured_against_plain_frames(self):
        import batch_round as R
        from types import SimpleNamespace as NS
        film = dict(seen=[dict(video="video-0.mp4", frames=90)], dress=dict(look3d="sketch"), beats=[])
        b = NS(build=dict(short_check=True), folder=lambda f: Path("nowhere"))
        with patch.object(R, "differs", side_effect=AssertionError("a film in its look was held against plain frames")):
            self.assertEqual(R.changed(b, film, safe.ROOM, [1, 2]), []); self.assertEqual(R.kept(b, film, safe.ROOM, [1, 2], 90), ""); b.build = {}; self.assertEqual(R.kept(b, film, safe.ROOM, [1, 2], 90), "")
        self.assertEqual(core.OWN_FRAME, [k for k in core.DRAWN if k != "pbr"])
        kit = (ROOT / "studio-kit/src/looks.tsx").read_text(encoding="utf-8"); table = kit[kit.index("const LOOKS: Record<string, Look> = {"):kit.index("let look: Look | undefined")]
        own = [k for k, row in re.findall(r"^  (\w+): (.*)$", table, re.M) if "plan" in row or row.startswith(("hand(", "lined("))]; self.assertEqual(own, core.OWN_FRAME, "the looks that draw the frame themselves, in the kit and in core")
        held = [k for k, row in re.findall(r"^  (\w+): (.*)$", table, re.M) if row.startswith("hand(") or "every: 2" in row and k in core.DRAWN]; self.assertEqual(sorted(held), sorted(core.HELD), "the looks that hold a picture for two frames, in the kit and in the list")

    def test_the_stillness_of_a_film_that_holds_each_picture_is_counted_between_pictures(self):
        import numpy as np, batch_facts as BF
        jump = np.array([0, 9, 0, 9, 0, 9, 0, 9], dtype=float)  # every second step is a held picture: nothing moves there by design
        with patch.object(BF, "small", lambda v: None), patch.object(BF, "moving", lambda v, frames: jump), patch.object(BF.batch_eyes, "facts", lambda v: (30, 9, .3)), patch.object(BF, "cuts", lambda v, frames: []), patch.object(BF, "samples", lambda *a: None):
            self.assertEqual(BF.of_file("x.mp4")["still_share"], .5); self.assertEqual(BF.of_file("x.mp4", held=2)["still_share"], 0)

    def test_staging_is_checked_on_the_plain_drawing_and_a_finished_film_is_shown_in_its_look(self):
        asked = []
        def fake(folder, *args, **how): asked.append([str(x) for x in args]); return 1, "stop here"
        with patch.object(F, "run", fake):
            for call in (lambda: batch_sheets.draw(safe.ROOM, "k", [1], safe.ROOM, "instagram"), lambda: batch_sheets.draw(safe.ROOM, "k", [1], safe.ROOM, "instagram", plain=False),
                         lambda: batch_sheets.bare(Path("nowhere"), "k", [1], safe.ROOM, plain=True), lambda: batch_sheets.bare(Path("nowhere"), "k", [1], safe.ROOM)):
                with self.assertRaises(J.Fault): call()
        self.assertEqual([a[-1] == "plain" for a in asked], [True, False, True, False])
        stills = (ROOT / "studio-kit/stills.mjs").read_text(encoding="utf-8"); kit = (ROOT / "studio-kit/src/looks.tsx").read_text(encoding="utf-8")
        self.assertIn('plain === "plain" ? { plain: true }', stills); self.assertIn("getInputProps() as { plain?: boolean }).plain) look = undefined", kit)

    def test_a_heat_camera_film_without_the_mark_of_the_living_goes_back_to_its_writer(self):
        room = Path(__import__("tempfile").mkdtemp(prefix="alive-")); self.addCleanup(shutil.rmtree, room, True); support.put(room / "brief.json", dict(brand="Example"))
        with patch.object(F.studio, "stage", side_effect=RuntimeError("staged")):
            with self.assertRaisesRegex(J.Fault, "Alive"): F.stage(room / "brief.json", "k", "b", 30, "export default () => null;", {}, None, look="thermal")
            for src, look in (("import { Alive } from './core'; export default () => <Alive><group /></Alive>;", "thermal"), ("export default () => null;", "sketch"), ("export default () => null;", "")):
                with self.assertRaisesRegex(RuntimeError, "staged"): F.stage(room / "brief.json", "k", "b", 30, src, {}, None, look=look)
        self.assertIn("<Alive>", (ROOT / "references/scene-rules.md").read_text(encoding="utf-8")); self.assertIn("export const Alive", (ROOT / "studio-kit/src/core.tsx").read_text(encoding="utf-8"))
        self.assertIn("userData={{ alive: !!kind.poses, ", (ROOT / "studio-kit/src/player.tsx").read_text(encoding="utf-8"), "a film from a shot list marks its people by itself")

    def test_a_film_drawn_again_in_a_look_that_is_not_ready_is_marked_as_not_for_posting(self):
        import batch_tools
        with patch.object(core, "READY", ["sketch"]):
            self.assertIn("never for posting", batch_tools.unready("voxel")["not_for_posting"])
            for fine in ("sketch", "", "clay"): self.assertEqual(batch_tools.unready(fine), {})
        tool = (ROOT / "scripts/batch_tools.py").read_text(encoding="utf-8"); body = tool[tool.index("def again(a):"):tool.index("def unready(look):")]
        self.assertEqual(body.count("**unready(worn)"), 2, "both answers of `again` speak of the look the film was really drawn in"); self.assertNotIn("unready(a.look3d)", body)
        self.assertIn('worn = str(play.get("look3d") or "")', body, "a film from a shot list: its own look counts when none is named")

    def test_the_kit_keeps_what_the_review_of_the_first_draft_found(self):
        src = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "studio-kit/src").glob("looks*.tsx")}
        self.assertNotIn("m.uniforms = ", src["looks-pass.tsx"], "three.js reads a shader's numbers from the object the material had when the shader was built: a new object every frame leaves them at the first frame")
        self.assertIn("} finally { scene.overrideMaterial = null;", src["looks-pass.tsx"]); self.assertIn("} finally { for (const undo of back.reverse()) undo(); }", src["looks.tsx"])
        self.assertIn("had.v === v", src["looks-mat.tsx"], "a shape whose corners are moved in place is counted anew"); self.assertIn('addEventListener("dispose"', src["looks-mat.tsx"])
        self.assertIn("s.scene.updateMatrixWorld(true)", src["looks.tsx"], "every look reads where things are in THIS frame"); self.assertIn("o.instanceColor = null", src["looks-pass.tsx"], "the colour of a piece stays out of the light picture")
        self.assertIn("film(c.rgb)+texture2D(tSky,uv).rgb", src["looks-pass.tsx"], "the sky is laid in after the lens"); self.assertIn("m.onBeforeCompile !== THREE.Material.prototype.onBeforeCompile", src["looks-mat.tsx"])
        self.assertIn('s.move === "follow"', (ROOT / "studio-kit/src/player.tsx").read_text(encoding="utf-8"))

    def test_no_file_of_the_kit_is_longer_than_600_lines_and_every_look_file_is_copied_into_a_build(self):
        import production
        for p in (ROOT / "studio-kit/src").glob("*.tsx"): self.assertLessEqual(len(p.read_text(encoding="utf-8").splitlines()), 600, p.name)
        files, _, _ = production.catalog("Example"); self.assertLessEqual({"looks.tsx", "looks-pass.tsx", "looks-post.tsx", "looks-mat.tsx", "looks-voxel.tsx"}, set(files))


if __name__ == "__main__":
    unittest.main()
