"""Bought looks: the table of makers, the looks always offered, films handed in as files, and the blind look at every clip. Nothing is bought and nothing is asked on the net."""
import json, sys, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "scripts"), str(ROOT / "adapters")]
import test_clips as C
import batch_handed as H, batch_jobs as J, batch_paint as BP, batch_rules, core, fal_media as M, look_sample, look_ways, makers

PAGE = "# A maker\n\n## Pricing\n\nBefore discounts, **$0.068** at **480p**, or **$0.30** at **1080p**.\n\n**Offer:** Get **50% off** this endpoint until **January 14, 2027 at 00:00 UTC**.\n\n## API Information\n**$9** at **1080p**"


def image(path, size=(90, 160), shade=0):
    from PIL import Image
    Path(path).parent.mkdir(parents=True, exist_ok=True); Image.new("RGB", size, (shade, 90, 90)).save(path)


class Makers(unittest.TestCase):
    def test_the_table_holds_every_maker_with_a_price_or_says_it_was_not_read(self):
        rows = makers.load()
        for name in ("Seedance 2.5", "Seedance 2.6", "Kling 3.0", "Veo 3.1", "HappyWan Prime", "Wan 3.0 Prime", "MiniMax H3 Max", "Omni Human 1.5", "Veed Fabric 1.0", "Lip Sync 2.0"):
            self.assertTrue(any(r["name"].startswith(name) and r["place"] == "Magnific" for r in rows), name)
        for r in rows:
            self.assertTrue(r.get("credits_10s") or r.get("usd_second") or r.get("usd_picture") or r.get("price_words"), r["id"]); self.assertRegex(r["read"], r"^2026-\d\d-\d\d$|^202\d"); self.assertIn("tried", r)
        self.assertEqual((M.CLIP[0], M.CLIP[2], M.FINE[0], M.FINE[2]), ("fal-ai/minimax/hailuo-02/standard/image-to-video", 6, "alibaba/happy-wan/prime/image-to-video", 3))
        self.assertEqual(makers.find("Veo 3.1")["place"], "fal"); self.assertEqual(makers.find("Veo 3.1 on Magnific")["place"], "Magnific"); self.assertIsNone(makers.find("")); self.assertIsNone(makers.find("Nobody 9"))

    def test_a_price_is_read_from_the_page_with_its_offer_and_a_dead_page_changes_nothing(self):
        with TemporaryDirectory() as t:
            t = Path(t); (t / "references").mkdir(); row = dict(id="x-fal", name="X", place="fal", kind="clip", model="x", usd_second=.2, price_at=r"\$([\d.]+)\*\* at \*\*1080p", read="2026-12-01", looks=[])
            (t / makers.SHIPS).write_text(json.dumps(dict(makers=[row, dict(row, id="y-fal", model="y")])), encoding="utf-8")
            def fetch(model):
                if model == "y": raise OSError("no line")
                return PAGE
            got = makers.read(t, fetch); self.assertIn("now 0.3", got["read"]["x-fal"]); self.assertIn("y-fal", got["left_as_they_were"])
            new = {r["id"]: r for r in makers.load(t)}; self.assertEqual((makers.dollars(new["x-fal"], "2027-01-13"), makers.dollars(new["x-fal"], "2027-01-14")), (.15, .3)); self.assertEqual((new["y-fal"]["usd_second"], new["y-fal"]["read"]), (.2, "2026-12-01"))
            self.assertIn("the page shows no price", makers.read(t, lambda m: "nothing here")["left_as_they_were"]["x-fal"]); self.assertEqual(makers.dollars({r["id"]: r for r in makers.load(t)}["x-fal"], "2027-02-01"), .3)

    def test_the_standing_looks_name_a_maker_the_batch_can_buy_from_and_the_rest_as_hand_in(self):
        rows = {r["look"]: r for r in look_ways.standing(10, 3, ["real footage"], ["anime"])}
        self.assertEqual(list(rows), ["anime", "hand-painted anime", "realistic", "ultra realistic", "3d glossy"]); self.assertEqual(rows["anime"]["seen"], "not seen in this search"); self.assertIn("as real footage", rows["realistic"]["seen"])
        self.assertIn("HappyWan Prime on fal", rows["anime"]["maker"]); self.assertIn(f"{M.cost(10, 3, maker=M.FINE)['usd']:.0f} US dollars", rows["anime"]["maker"]); self.assertTrue(all("hand-in only" in x for x in rows["anime"]["by_hand"])); self.assertFalse(any("HappyWan Prime on fal" in x for x in rows["anime"]["by_hand"]))
        self.assertTrue(rows["anime"]["sample"] and not rows["realistic"]["sample"]); self.assertTrue(set(rows) <= set(look_sample.STYLE))
        for words in look_sample.STYLE.values(): self.assertNotRegex(words.lower(), r"ghibli|pixar|disney|shinkai|miyazaki|dreamworks")


class Search(unittest.TestCase):
    def test_a_hit_whose_page_does_not_answer_is_named_and_one_without_comments_still_counts(self):
        import breakouts, tempfile, contextlib, io
        root, old = Path(tempfile.mkdtemp()), (breakouts.ROOT, breakouts.ask); (root / "runs/x").mkdir(parents=True); rows = [dict(id=i, title=i, channel="c", view_count=n, duration=20) for i, n in (("good", 900000), ("dead", 800000))]
        def ask(args, seconds):
            if "--flat-playlist" in args: return "\n".join(map(json.dumps, rows))
            if "v=dead" in args[0] or "--write-comments" in args or "%(comment_count)s" in args: return ""
            return json.dumps(dict(view_count=900000, like_count=9, channel_follower_count=1000, upload_date="20261220"))
        try:
            breakouts.ROOT, breakouts.ask = root, ask
            with contextlib.redirect_stdout(io.StringIO()): breakouts.main(["x", "a search"])
            got = json.loads((root / "runs/x/breakouts.json").read_text(encoding="utf-8")); self.assertEqual([h["title"] for h in got["hits"]], ["good"]); self.assertEqual([h["title"] for h in got["not_read"]], ["dead"]); self.assertIsNone(got["hits"][0]["comments"])
        finally: breakouts.ROOT, breakouts.ask = old

    def test_a_format_whose_clips_look_mixed_is_said_so_and_never_left_out(self):
        import order, tempfile
        run = type("R", (), dict(root=Path(tempfile.mkdtemp()), req=dict(brand="Zorblat")))
        got = look_ways.said(run, dict(youtube=dict(search=[dict(format="friends", look=["mixed"]), dict(format="old scout")])))["formats"]; self.assertEqual(len(got), 1); self.assertIn("friends", got[0]); self.assertIn("no one look", got[0])


class Handed(unittest.TestCase):
    setUp, count = C.Clips.setUp, C.Clips.count

    def desk(self, answers, **more):
        B = C.Desk(self.home, answers); B.cfg.update(bought_from="files", **more); B.build = dict(readers=[]); B.clips = {}; usual = B.ask
        def ask(role, film, prompt, need, **how):  # the viewers of the clips run side by side: each answer belongs to its beat, not to whoever asks first
            if role != "clip viewer": return usual(role, film, prompt, need, **how)
            B.asked.append((role, prompt)); return B.clips[film.split()[-1]].pop(0)
        B.ask = ask; return B

    def painter(self, B):
        self.kit = self.home / "stage"; p = C.Clips.painter(self, B, 2); p.desk = self.home / "ig-01/desk"; p.built = lambda: p.watched(p.alive()); return p

    def put(self, name, shade=1, slot="ig-01"):
        path = self.home / "bought" / slot / name
        if name.endswith("mp4"): path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(f"clip {name} {shade}".encode())
        else: image(path, shade=shade)

    def test_a_whole_film_is_handed_in_and_nothing_is_bought(self):
        B = self.desk([dict(shots=[C.shot(1), C.shot(2)]), C.fine(1, 2), dict(shots=[C.shot(2, motion="Papa puts the log down and waves slowly")])])
        B.clips = {"1": [dict(ok="yes")], "2": [dict(ok="no", problem="at 2 s Papa has another face"), dict(ok="yes")]}
        with patch.object(H, "frame", lambda v, s, out: image(out)):
            with self.assertRaisesRegex(J.Waits, "Waits for 2 files"): self.painter(B).start()
            told = (self.home / "bought/ig-01/wanted.md").read_text(encoding="utf-8"); self.assertTrue("p-01.jpg" in told and "p-02.jpg" in told and "moment 2" in told and "cast.jpg" in told)
            self.put("p-01.png"); self.put("p-02.png", 2); p = self.painter(B); p.start()
            with self.assertRaisesRegex(J.Waits, "p-01.mp4, p-02.mp4"): p.look(0)
            self.assertIn("2.0 seconds", (self.home / "bought/ig-01/wanted.md").read_text(encoding="utf-8"))
            self.put("p-01.mp4"); self.put("p-02.mp4"); p = self.painter(B); p.start()
            with self.assertRaisesRegex(J.Waits, "Waits for 1 file .*p-02.mp4"): p.look(0)
            self.assertIn("made for the words or the picture before this change", (self.home / "bought/ig-01/wanted.md").read_text(encoding="utf-8"))
            self.put("p-02.mp4", 9); p = self.painter(B); p.start(); self.assertEqual(p.look(0), [6.0, 6.0])
        self.assertEqual([r for r, _ in B.asked], ["pictures", "pictures look", "clip viewer", "clip viewer", "pictures again", "clip viewer"]); self.assertEqual((self.bought, B.spent()), ([], 0)); self.assertFalse(list((self.home / "ig-01/desk").glob("clip-*/")))

    def test_a_clip_made_from_the_sheets_needs_no_first_picture_and_a_wrong_file_is_named(self):
        B = self.desk([dict(shots=[C.shot(1), C.shot(2)])])
        self.put("p-01.mp4"); image(self.home / "bought/ig-01/p-02.jpg", (160, 90))
        with patch.object(H, "frame", lambda v, s, out: image(out)), self.assertRaisesRegex(J.Waits, "Waits for 1 file "): self.painter(B).start()
        self.assertIn("not upright", (self.home / "bought/ig-01/wanted.md").read_text(encoding="utf-8")); self.assertTrue((self.home / "ig-01/desk/p-01.jpg").is_file())

    def test_what_was_taken_what_is_new_and_what_cannot_be_told_yet(self):
        B = self.desk([]); out = self.home / "ig-01/desk/p-01.jpg"; out.parent.mkdir(parents=True); things = self.home / "ig-01/desk/things.jpg"; book = self.home / "bought/ig-01/taken.json"
        self.put("p-01.jpg"); H.take(B, out, "one", [things]); self.assertFalse(book.is_file(), "while the things sheet is missing nobody knows what the picture was made for")
        image(things); H.take(B, out, "one", [things]); self.assertTrue(book.is_file())
        with self.assertRaisesRegex(J.Waits, "p-01.jpg"): H.take(B, out, "two", [things])
        self.put("p-01.png", 7); H.take(B, out, "two", [things]); H.take(B, out, "two", [things])
        with self.assertRaises(J.Waits): H.take(B, out, "three", [things])
        self.put("p-01.mp4")
        with patch.object(H, "frame", lambda v, s, o: image(o, shade=50)): H.take(B, out, "three", [things]); H.take(B, out, "three", [things])

    def test_a_wish_is_used_up_once_and_the_new_files_are_asked_for_afterwards(self):
        """The change is finished before the film waits: a new start asks for the same files, it does not word the beats anew."""
        B = self.desk([dict(shots=[C.shot(1), C.shot(2)]), C.fine(1, 2), dict(shots=[C.shot(2, "The aunt stands alone by the gate of the lawn and holds the heavy log high over her head")]), C.fine(2)]); B.clips = {"1": [dict(ok="yes")], "2": [dict(ok="yes"), dict(ok="yes")]}
        for n in (1, 2): self.put(f"p-0{n}.png", n); self.put(f"p-0{n}.mp4", n)
        with patch.object(H, "frame", lambda v, s, out: image(out)):
            p = self.painter(B); p.start(); p.look(0); p.redo("the aunt should hold it", "")
            for _ in range(3):
                q = self.painter(B)
                with self.assertRaisesRegex(J.Waits, "p-02.jpg"): q.start()
            self.assertEqual([r for r, _ in B.asked].count("pictures again"), 1)
            self.put("p-02.png", 9); q = self.painter(B); q.start()
            with self.assertRaisesRegex(J.Waits, "p-02.mp4"): q.look(0)
            self.put("p-02.mp4", 9); q = self.painter(B); q.start(); self.assertEqual(q.look(0), [6.0, 6.0]); self.assertEqual(B.answers, [])

    def test_twice_at_most_holds_over_new_starts(self):
        B = self.desk([dict(shots=[C.shot(1), C.shot(2)]), C.fine(1, 2)] + [dict(shots=[C.shot(2, motion=f"Papa puts the log down and waves slowly, take {i}")]) for i in range(5)]); B.clips = {"1": [dict(ok="yes")], "2": [dict(ok="no", problem="the lamp jumps")] * 9}
        for n in (1, 2): self.put(f"p-0{n}.png", n)
        self.put("p-01.mp4"); self.film = dict(slot="ig-01", tries=1, idea=dict(title="t")); starts = 0
        with patch.object(H, "frame", lambda v, s, out: image(out)):
            while starts < 8:
                self.put("p-02.mp4", starts); starts += 1; p = self.painter(B); p.start()
                try: p.look(0); break
                except J.Waits: pass
        self.assertEqual((starts, [r for r, _ in B.asked].count("pictures again"), B.rows[-1]["decision"]), (3, 2, "keep"))

    def test_missing_sheets_let_a_film_wait_and_cost_it_no_idea(self):
        import batch, threading
        B = batch.Batch.__new__(batch.Batch); B.stop, B.save, B.lock, B.lanes, B.paint = "", lambda: None, threading.RLock(), 2, {"look": "anime"}; B.note = lambda *a, **k: None; B.held = lambda f: False; used = []
        def write(film): raise J.Waits("Waits for 2 files", [])
        B.write, B.next_idea = write, lambda f: used.append(f); films = [dict(slot=f"ig-0{i}", state="script", tries=1) for i in (1, 2, 3)]
        B.settle(films); self.assertEqual(([f["state"] for f in films], [f["waits"] for f in films], used, B.stop), (["script"] * 3, ["Waits for 2 files"] * 3, [], ""))

    def test_the_sheets_are_handed_in_too_and_stay_with_the_format(self):
        B = self.desk([dict(cast=[dict(name="Papa", looks="fifty, grey hair"), dict(name="Aunt", looks="sixty, green sari")], place="a lawn"), dict(under_18="no", wrong="no", words="no", cast_look="yes", place_look="yes")])
        home = self.home / "nag-anime"
        with self.assertRaisesRegex(J.Waits, "cast.jpg, place.jpg"): BP.sheets(B, home, dict(name="nag", platform="instagram"))
        self.put("cast.jpg", slot="sheets-nag-anime"); self.put("place.webp", slot="sheets-nag-anime"); BP.sheets(B, home, dict(name="nag", platform="instagram")); self.assertTrue((home / "look.json").is_file()); self.assertEqual(self.bought, [])

    def test_the_makers_own_way_of_being_told(self):
        B = self.desk([], maker="Seedance 2.5"); shot = dict(C.shot(1), who=["Papa"], camera="medium shot, one slow push in", light="low sun from the left", sound=[["thud", 1]]); kit = dict(look="anime", place="a lawn", cast=[])
        said = H.words(B, shot, kit, C.MOVES, "as before"); self.assertTrue(said.startswith("medium shot")); self.assertIn("No BGM", said); self.assertIn("No subtitles", said); self.assertIn("who holds what", said); self.assertIn('"camera"', H.form(B)); self.assertIn("@Image 1 defines", H.with_sheets(B, kit))
        B.cfg["maker"] = "Veo 3.1"; self.assertNotIn("No BGM", H.words(B, shot, kit, C.MOVES, "as before"))
        B.cfg.update(bought_from="", clips="fine"); shot.update(near="a tea bush, out of focus", pace="slow, then one quick turn")  # the makers the batch itself buys from are told in their own way too (26 Dec 2026)
        said = H.words(B, shot, kit, C.MOVES, "as before"); self.assertTrue(said.startswith("Look: anime"), "this maker wants the look first"); self.assertLess(said.index("In the shot: Papa"), said.index("medium shot"))
        for word in ("Close to the lens: a tea bush", "Pace: slow, then one quick turn", "Light: low sun", "Sounds of the action: thud", "No music", "who holds what"): self.assertIn(word, said)
        self.assertTrue(said.rstrip().endswith("no cuts."), "what must not appear stands last"); self.assertIn('"near"', H.form(B)); self.assertIn('"pace"', H.form(B)); self.assertIn("ground-level", H.form(B))
        B.cfg["clips"] = ""; self.assertIn("[Push in]", H.form(B)); self.assertNotIn("Sounds of the action", H.words(B, dict(shot, sound=[]), kit, C.MOVES, "as before")); self.assertEqual(H.with_sheets(B, kit), "", "the cheap maker takes one first picture and no sheets")
        import makers; self.assertEqual((makers.find("Kling 4.5 Preview")["references"], makers.find("Kling 4.0")["voices"]), (2, 3)); self.assertTrue(all(r["tell"].get("camera_words") for r in makers.load() if r.get("tell")))

    def test_a_clip_that_may_never_be_shown_gives_the_film_up_and_a_small_fault_does_not(self):
        for problem, ends in (("a famous person is recognisable at 1 s", True), ("the lamp jumps at 3 s", False)):
            B = self.desk([]); B.cfg["bought_from"] = ""; B.build = dict(readers=["clip_viewer"]); self.film = dict(slot="ig-01", tries=1, idea=dict(title="t")); p = self.painter(B); (self.home / "ig-01/desk").mkdir(parents=True, exist_ok=True); (p.desk / "clips-seen.json").unlink(missing_ok=True)
            p.kit = dict(look="anime", place="a lawn", cast=[]); p.shots = [C.shot(1), C.shot(2)]; p.unseen = set()
            for n in (1, 2): (p.desk / f"p-{n:02d}.mp4").write_bytes(b"x")
            p.change, p.alive = (lambda faults: None), (lambda: [6.0, 6.0]); looked = []
            with patch.object(H, "look", lambda *a, **k: looked.append(a[6]) or (problem if a[6] == 2 else "")):
                if ends:
                    with self.assertRaisesRegex(J.Fault, "may not be shown"): p.watched([6.0, 6.0])
                else: self.assertEqual(p.watched([6.0, 6.0]), [6.0, 6.0]); self.assertEqual(B.rows[-1]["decision"], "keep")
            self.assertEqual((looked.count(1), looked.count(2)), (1, 3))

    def test_handed_in_needs_no_key_no_cost_and_no_limit_and_buying_needs_them_all(self):
        with TemporaryDirectory() as t:
            t = Path(t); (t / "brief.json").write_text(json.dumps(dict(brand="B")), encoding="utf-8"); base = dict(art_style="their words: anime", way="clips", look="anime")
            with patch.object(look_sample, "key", lambda: ""):
                batch_rules.settings(t, "r", dict(base, bought_from="files"), {}, "en"); batch_rules.settings(t, "r", dict(base, bought_from="files", maker="Kling 3.0"), {}, "en"); batch_rules.settings(t, "r", dict(art_style="3d glossy", grade="high"), {}, "en"); batch_rules.settings(t, "r", dict(base, art_style="3d glossy, not toon", look="3d glossy", bought_from="files"), {}, "en")
                for bad, why in ((dict(base), "cost_yes"), (dict(base, cost_yes="yes 20", spend_limit_usd=20), "key"), (dict(base, cost_yes="no, too expensive", spend_limit_usd=20), "cost_yes"), (dict(base, bought_from="friends"), "one other way"), (dict(base, bought_from="files", maker="Nobody"), "not in references"), (dict(base, bought_from="files", look=""), '"look"'),
                                 (dict(art_style="their words: anime", bought_from="files"), "but not"), (dict(base, art_style="plain 3D in three.js", bought_from="files"), "instead"), (dict(base, look="ghibli style", bought_from="files"), "plain words"),
                                 (dict(base, cost_yes="yes 20", spend_limit_usd=float("nan")), "plain number"), (dict(art_style="painted"), "never turns another look"), (dict(art_style="photos"), "never turns another look"), (dict(art_style="3d glossy"), "says glossy"), (dict(art_style="claymation"), "claymation")):
                    with self.assertRaisesRegex(ValueError, why): batch_rules.settings(t, "r", bad, {}, "en")

    def test_a_film_that_waits_keeps_its_place_and_stops_nobody(self):
        import batch, threading
        B = batch.Batch.__new__(batch.Batch); B.stop, B.save, B.lock = "", lambda: None, threading.RLock(); noted = []; B.note = lambda f, **k: noted.append(k); film = dict(slot="ig-01", state="build", title="t")
        def make(f): raise J.Waits("Waits for 1 file", [])
        B.make = make; B.lane(film); self.assertEqual((film["state"], film["waits"], noted[0]["decision"]), ("build", "Waits for 1 file", "waits"))
        B.make = lambda f: f.update(state="done"); B.lane(film); self.assertNotIn("waits", film)


if __name__ == "__main__":
    unittest.main()
