"""One test for each hole a blind attacker found in the chain on 25 Dec 2026: what slipped through then may never slip through again."""
import io, json, shutil, sys, tempfile, unittest, urllib.error
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import test_batch as TB, test_deliver as TD, test_eyes as TE, test_landing as TL, test_route as TR, test_cause as TC, test_order as TO, test_shots as TS
from support import put, read
import batch, batch_ask as A, batch_cause as W, batch_judge as V, batch_landing as L, batch_parts, batch_post, batch_rules, batch_setting as X, batch_view, batch_voice, core, deliver, order
import brand_clip, fal_media, batch_paint

sys.local_tools = True  # stand-in films are written here. No program is started: each one is a stand-in

copy = lambda a, z: Path(z).write_bytes(Path(a).read_bytes())


class Place(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.home, True); (self.home / "new.bin").write_bytes(b"new"); (self.home / "a.bin").write_bytes(b"old")

    def test_a_film_that_cannot_be_put_in_its_place_pauses_and_the_old_one_stays_whole(self):
        def shut(*a): raise PermissionError("open in a player")
        with patch.object(V, "WAIT", 0), patch.object(V.os, "replace", shut), self.assertRaises(V.J.Limit) as got: V.place(self.home / "new.bin", self.home / "a.bin")
        self.assertEqual(got.exception.kind, "file"); self.assertIn("close it", str(got.exception)); self.assertEqual((self.home / "a.bin").read_bytes(), b"old"); self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["a.bin", "new.bin"])
        V.place(self.home / "new.bin", self.home / "a.bin"); self.assertEqual((self.home / "a.bin").read_bytes(), b"new")

    def test_silent_beats_never_make_a_film_longer_than_the_platforms_take(self):
        beats = [dict(n=1, start_s=0, end_s=165, say="x"), dict(n=2, start_s=165, end_s=170), dict(n=3, start_s=170, end_s=173)]
        for longer, most in (({2: 9, 3: 9}, True), ({2: 6}, False)):
            film = dict(beats=json.loads(json.dumps(beats)))
            with patch.object(V.F, "timed", lambda b, t: b): V.retime(film, [], longer)
            total = sum(b["seconds"] for b in film["beats"]); self.assertLessEqual(total, V.MOST + .02); self.assertEqual(total > 174.9, most)


class Batch(unittest.TestCase):
    setUp, made = TE.Marks.setUp, TE.Marks.made

    def test_a_film_that_cannot_be_written_is_kept_and_the_batch_goes_on_from_there(self):
        path = self.home / "runs/t1/batch.json"; TB.machine(self); stand = TB.Stand(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        def shut(file, out): raise V.J.Limit("open in a player", "file")
        with patch.object(V, "place", shut): out = b.go()
        self.assertEqual((out["state"], out["made"]), ("PAUSED", 0)); film = b.s["films"]["ig-01"]; self.assertEqual(film["state"], "build"); self.assertTrue(film["seen"], "what was seen of it is kept"); title, had = film["title"], len(stand.calls); desk = b.folder(film) / "desk"; desk.mkdir(parents=True, exist_ok=True); (desk / "scene.tsx").write_text("drawn", encoding="utf-8")  # the stand-in drew nothing
        again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine; self.assertEqual(again.go()["made"], 1); self.assertEqual(again.s["films"]["ig-01"]["title"], title)
        self.assertFalse({"scene", "script", "ideas"} & set(stand.calls[had:]), "nothing is made anew")

    def test_a_new_voice_that_fails_gives_the_finished_film_back(self):
        b, f, _ = self.made(); out = b.root / "films/ig-01.mp4"; out.write_bytes(b"finished"); (b.folder(f) / "desk").mkdir(parents=True, exist_ok=True)
        with patch.object(batch_voice, "ROOT", self.home):
            batch_voice.revoice("t1", ""); self.assertFalse(out.is_file()); batch_voice.revoice("t1", "")
        again = batch.Batch("t1", lanes=1, jobs=TB.Stand(), only=["ig-01"]); film = again.s["films"]["ig-01"]; self.assertEqual(film["state"], "build")
        with patch.object(V, "place", copy), patch.object(V, "landed", lambda *a: None): self.assertTrue(V.rescue(again, film, "the builder fell over"))
        self.assertEqual((film["state"], out.read_bytes(), "was" in film, bool(film["post"])), ("done", b"finished", False, True))

    def test_new_words_that_cannot_be_written_give_the_finished_film_back(self):
        b, f, _ = self.made(); out = b.root / "films/ig-01.mp4"; out.write_bytes(b"finished"); desk = b.folder(f) / "desk"; desk.mkdir(parents=True, exist_ok=True); (desk / "shots.json").write_text("the drawing that won", encoding="utf-8"); idea = f["idea"]["id"]
        with patch.object(batch_voice, "ROOT", self.home): batch_voice.revoice("t1", "", note="funnier")
        path = b.dir / "state.json"; state = core.read(path); [state["films"]["ig-01"].pop(k, None) for k in ("sound",)]; core.write_json(path, state, replace=True); (desk / "shots.json").write_text("a later one", encoding="utf-8")
        again = batch.Batch("t1", lanes=1, jobs=TB.Stand(), only=["ig-01"]); film = again.s["films"]["ig-01"]
        with patch.object(V, "place", copy), patch.object(V, "landed", lambda *a: None), patch.object(V.shutil, "copytree", lambda a, z, **k: [Path(z).mkdir(parents=True, exist_ok=True), [copy(p, Path(z) / p.name) for p in Path(a).iterdir()]]): again.give_up(film, "three tries")
        self.assertEqual((film["state"], film["idea"]["id"], out.read_bytes(), (desk / "shots.json").read_text(encoding="utf-8")), ("done", idea, b"finished", "the drawing that won"))
        del film["beats"]; film["state"] = "script"; again.give_up(film, "no film before it"); self.assertNotEqual(film["idea"]["id"], idea, "any other film gets the next idea")

    def test_an_empty_account_while_a_voice_is_bought_is_a_pause_and_nothing_is_counted(self):
        import voice; F = batch.F; cache = self.home / "runs/t1/batch/voice-cache"; beats = [dict(say="Hello there my friend", start_s=0, end_s=2)]
        for said, kind in (("HTTPError HTTP Error 403: Forbidden exhausted balance", V.J.Limit), ("HTTPError HTTP Error 422: bad words", V.J.Fault)):
            def broke(*a, **k): raise SystemExit("The paid voice failed on the line: " + said)
            with self.subTest(said), patch.object(voice, "speak", broke), patch.object(F, "mark", lambda *a: None), self.assertRaises(kind) as got: F.speak(beats, "fal:eleven-v3:Chris", 1.1, cache)
            self.assertAlmostEqual(sum(json.loads(x)["usd"] for x in (cache.parent / "spend.jsonl").read_text(encoding="utf-8").splitlines()), 0)
            self.assertEqual(isinstance(got.exception, V.J.Limit), kind is V.J.Limit)

    def test_two_old_voices_are_two_files(self):
        b, f, _ = self.made(); path = b.dir / "state.json"; had = path.read_bytes(); out = b.root / "films/ig-01.mp4"
        with patch.object(batch_voice, "ROOT", self.home):
            for x in (b"first", b"second"): path.write_bytes(had); out.write_bytes(x); batch_voice.revoice("t1", "")
        self.assertEqual(sorted(p.read_bytes() for p in out.parent.glob("*.old-voice*.mp4")), [b"first", b"second"])

    def test_a_check_nobody_made_is_said_and_costs_no_redraw(self):
        b, f, _ = self.made(); b.build = dict(b.build, readers=["promise"])
        def none(*a): raise V.J.Fault("nobody checked this: a pool")
        with patch.object(A, "promise", none): self.assertEqual(batch_view.untrue(b, f, Path("x.mp4")), [])
        self.assertEqual(f["doubts"].count(A.UNCHECKED), 1)
        with patch.object(A, "promise", lambda *a: ([], "")): batch_view.untrue(b, f, Path("x.mp4"))
        self.assertNotIn(A.UNCHECKED, f["doubts"])

    def test_the_look_is_held_once_films_were_drawn(self):
        b, f, _ = self.made(); path = self.home / "runs/t1/batch.json"; cfg = core.read(path); self.assertEqual(b.s["dress"], ["", "", ""])
        with self.assertRaisesRegex(ValueError, "all look the same way"): batch_rules.settings(self.home / "runs/t1", "t1", dict(cfg, way="clips", bought_from="files", look="anime", art_style="anime"), b.s, "en")
        batch_rules.settings(self.home / "runs/t1", "t1", cfg, b.s, "en"); fresh = {}; batch_rules.settings(self.home / "runs/t1", "t1", cfg, fresh, "en"); self.assertEqual(fresh["dress"], ["", "", ""])


class Asked(unittest.TestCase):
    ask = TE.Promises.ask

    def test_an_answer_that_is_missing_is_asked_again_and_never_counts_as_true(self):
        lie, fine = dict(zip(("is", "why"), ("cheated", "no room has one"))), {"is": "harmless"}
        self.assertIn("a pool in every room", self.ask([lie, fine], [lie])[1], "a list is the same answer")
        rows, wrong, seen = self.ask({"2": fine}, {"1": fine}); self.assertEqual((wrong, len(seen)), ("", 2))
        for said in (({}, {}), ("maybe", None), ({"1": lie, "2": fine}, {})):
            with self.subTest(said), self.assertRaises(V.J.Fault): self.ask(*said)

    def test_a_reader_who_did_not_look_is_asked_once_more(self):
        said = [dict(opened="no", promises=[]), dict(opened="yes", promises=[])]; one = [dict(opened="no", promises=[])] * 2; go = lambda rows: A.promise(NS(ask=lambda *a, **k: rows.pop(0)), dict(slot="a", beats=[]), "x", dict(brand="B"), end=8.0)
        with patch.object(A, "room_of", lambda *a: ["seen-1.jpg"]):
            self.assertEqual(go(said), ([], ""))
            with self.assertRaises(V.J.Fault): go(one)

    def test_words_that_only_hope_lift_no_test(self):
        for x in ("waiting to be approved", "to be decided", "once it is good", "go and ask him", "the client will be asked", "ok for now", "good for us only"): self.assertTrue(core.is_test(dict(purpose="test", purpose_lifted=x)), x)
        for x in ("yes, upload these", "these two are good, put them up", "go", "approved, they can go live"): self.assertFalse(core.is_test(dict(purpose="test", purpose_lifted=x)), x)


class Clip(TL.Look):
    def test_only_a_plain_no_clears_a_clip(self):
        self.said["clips"] = dict(lawn=dict(TL.ROW, young="maybe, one looks about 16"), pool=dict(TL.ROW, face="No, only backs"), gate=dict(TL.ROW, others=""))
        b = self.batch("clip_viewer"); L.looked(b); self.assertEqual(list(b.clips["instagram"]), ["pool"]); self.assertEqual(sum(bool(r.get("unsure")) for r in read(self.home / "seen.json").values()), 2)
        with self.assertRaises(ValueError): L.usable(dict(file=self.home / "lawn.mp4"), "lawn")
        self.said["clips"] = dict(lawn=dict(face=False, young=False, others=False, where="", dull=False), gate=dict(TL.ROW, face=True)); b = self.batch("clip_viewer"); L.looked(b); self.assertEqual((len(self.asked), sorted(b.clips["instagram"])), (2, ["lawn", "pool"]), "only the doubts are asked again, and false is a no")

    def test_a_cut_that_is_refused_never_costs_the_clip_that_is_in_use(self):
        run = self.home / "runs/r"; (run / "assets").mkdir(parents=True); put(run / "brief.json", dict(brand="B")); (run / "assets/pool.mp4").write_bytes(b"in use"); (self.home / "raw.bin").write_bytes(b"x")
        def tool(cmd, **k):
            if cmd[0] == "ffmpeg": Path(cmd[-1]).write_bytes(b"new cut")
            return NS(returncode=0, stdout="1080,1920", stderr="")
        import claude_reviews
        go = lambda: brand_clip.main(["r", str(self.home / "raw.bin"), "--from", "1", "--seconds", "2", "--name", "pool", "--shows", "the pool in the morning light", "--may", "yes use it", "--look"])
        def broke(*a): raise RuntimeError("no answer")
        with patch.object(brand_clip, "ROOT", self.home), patch.object(brand_clip.subprocess, "run", tool), patch("builtins.print"):
            for look, error in ((lambda c, *a: {"pool": dict(TL.ROW, face=True, young=False, others=False, where="a guest")}, ValueError), (broke, RuntimeError)):
                with patch.object(L, "look", look), self.assertRaises(error): go()
                self.assertEqual([(p.name, p.read_bytes()) for p in (run / "assets").iterdir()], [("pool.mp4", b"in use")]); self.assertNotIn("assets", read(run / "brief.json"))
            with patch.object(L, "look", lambda c, *a: {"pool": dict(face=False, young=False, others=False, dull=False, where="")}): self.assertEqual(go(), 0)
        self.assertEqual((run / "assets/pool.mp4").read_bytes(), b"new cut"); self.assertEqual(read(run / "brief.json")["assets"]["pool"]["file"], "assets/pool.mp4")


class Money(unittest.TestCase):
    def test_an_empty_account_keeps_the_job_and_a_broken_order_counts(self):
        counted = []
        def answer(code): return lambda *a, **k: (_ for _ in ()).throw(urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b"no")))
        for code, kind, times in ((402, fal_media.Shut, 0), (403, fal_media.Shut, 0), (422, fal_media.Refused, 0), (502, ValueError, 1)):
            counted.clear()
            with self.subTest(code), patch.object(fal_media.urllib.request, "urlopen", answer(code)), self.assertRaises(kind) as got: fal_media.call("m", {}, "k", accepted=lambda: counted.append(1))
            self.assertEqual(len(counted), times)
        self.assertNotIsInstance(got.exception, (fal_media.Shut, fal_media.Refused))

    def test_a_shut_account_is_a_pause_for_the_owner_and_the_ticket_stays(self):
        home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, home, True); (home / "p.job").write_text("{}", encoding="utf-8")
        def make(*a): raise fal_media.Shut("no money on the account")
        p = patch.object(batch_paint.F, "STEPS", home / "steps.jsonl"); p.start(); self.addCleanup(p.stop)
        with self.assertRaises(V.J.Limit) as got: batch_paint.keeping(NS(stop=None, note=lambda *a, **k: None), home / "p.jpg", .1, "picture", make, home / "out.jpg")
        self.assertEqual(got.exception.kind, "money"); self.assertTrue((home / "p.job").is_file())


class Settings(TR.Settings):
    def swap(self):
        TS.machine(self); b = batch.Batch("t1", lanes=1, jobs=TB.Stand(), only=["ig-01"]); home = TS.PlayedTest.ready(self, b); put(home / "board.tsx", "old"); trial = b.dir / "trial"; trial.mkdir(parents=True)
        for x in ("stage.tsx", "board.tsx", "board.json"): (trial / x).write_text('{"new": 1}', encoding="utf-8")
        return b, home, trial

    def test_no_setting_changes_while_a_batch_runs(self):
        import ledger
        b, home, trial = self.swap(); old = (home / "stage.tsx").read_bytes()
        with patch.object(X.shutil, "copyfile", copy), patch.object(ledger, "running", lambda: ["other"]), self.assertRaisesRegex(ValueError, "started in the meantime"): X.kept(b, home, trial, ["a stranger: x"], "1. y", b.dir, [])
        self.assertEqual((home / "stage.tsx").read_bytes(), old); self.assertFalse(home.with_name(home.name + "@v1").exists())

    def test_a_swap_that_was_cut_off_is_taken_back(self):
        b, home, trial = self.swap(); old = (home / "stage.tsx").read_bytes(); shutil.copytree(home, home.with_name(home.name + "@v1")); (home / "stage.tsx").write_bytes(b"half new")
        with patch.object(X.shutil, "copyfile", copy):
            X.of(b, b.s["films"]["ig-01"]); self.assertEqual((home / "stage.tsx").read_bytes(), old); self.assertEqual(X.kept(b, home, trial, ["a stranger: x"], "1. y", b.dir, [])["version"], 2)


class Words(TC.Menders):
    def test_a_written_line_is_checked_like_a_spoken_one(self):
        said = TC.REAL[8][1]; old = self.film["beats"][0]["written"]
        for new, fine in (("Visit www.x.com", "yes"), ("Free nights for all", "no")):
            film = json.loads(json.dumps(dict(self.film, held=True, turns=dict(hold=1)))); asked = []
            def ask(role, who, prompt, need, **k): asked.append(role); return dict(written=new, fine=fine, problem="nothing is free")
            self.b.jobs = NS(ask=ask); W.caption(self.b, film, W.sort([said], film["beats"], 31.83, 34.9), True); self.assertEqual(film["beats"][0]["written"], old, new)

    def test_a_missing_head_at_a_named_second_is_that_shots_fault(self):
        for x in ("at 0:06 s", "at 0:06"): self.assertEqual(W.cause(f"Picture fault {x}: the man's head is missing", TC.BEATS, 31.83, 34.9), "staging")
        self.assertEqual(batch.M.place("Picture fault: odd from 1:02-1:05")[:2], (62.0, 65.0)); self.assertEqual(W.cause("Picture fault at 6 s: the man's head is missing", TC.BEATS, 31.83, 34.9), "staging"); self.assertEqual(W.cause(TC.REAL[4][1], TC.BEATS, 31.83, 34.9), TC.REAL[4][0])

    def test_two_films_of_one_go_never_share_a_title(self):
        self.assertEqual(list(batch_post.twice({"a": dict(title="Papa kahan gaye?"), "b": dict(title="Papa kahan gaye"), "c": dict(title="Else")}, [])), ["b"])


class Out(TD.Deliver):
    def bind(self):
        run = self.home / "runs/r1"; brief = dict(core.read(run / "brief.json"), facts=dict(a=dict(statement="12 cottages"), b=dict(statement="a pool")), no_go=[]); put(run / "brief.json", brief); put(run / "binding.json", dict(facts_id=batch_parts.facts_id(brief))); return run, brief

    def test_a_fact_that_changed_after_the_film_was_made_is_said_and_needs_a_new_look(self):
        run, brief = self.bind(); self.assertNotIn("facts_changed_since_it_was_made", self.call("r1")[1]["films"][0])
        brief["facts"]["c"] = dict(statement="new"); put(run / "brief.json", brief); self.assertEqual(batch_parts.moved(run, brief), [], "a new fact hurts no old film"); self.call("r1")
        brief["facts"]["a"] = dict(statement="10 cottages"); del brief["facts"]["b"]; put(run / "brief.json", brief)
        self.assertNotEqual(self.call("r1", "--upload", "--yes", "go, upload both")[1]["status"], "UPLOADED", "he has not seen that the facts changed")
        self.assertEqual(self.call("r1")[1]["films"][0]["facts_changed_since_it_was_made"], ["fact a changed", "fact b was taken out"])
        self.assertEqual(batch_parts.moved(run, brief, dict(sealed=batch_parts.facts_id(brief))), [], "a film made after the correction is not named")

    def test_a_film_that_got_only_a_place_is_named_and_never_sent_twice(self):
        first = json.loads(json.dumps(self.go()[1])); self.assertEqual(first["status"], "UPLOADED"); log = next((self.home / "runs/r1/films").glob("*.log.jsonl")); rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        log.write_text(json.dumps(dict(rows[0], state="slot")) + "\n" + json.dumps(rows[1]) + "\n", encoding="utf-8"); before = log.read_text(encoding="utf-8")
        got = self.go()[1]; self.assertEqual(got["status"], "PARTLY"); self.assertIn("NOT sent again", " ".join(got["problems"])); self.assertIn(rows[0]["asset_id"], " ".join(got["problems"])); self.assertEqual(log.read_text(encoding="utf-8"), before)

    def test_what_looks_filmed_is_declared_unless_a_drawn_style_is_named(self):
        for look, want in (("cinematic documentary", True), ("soft light, warm", True), ("anime, not real", False), ("3D glossy", False), ("realistic anime", True), ("not a cartoon, everyday people in a street", True), ("clay pots, 35mm lens, handheld", True), ("flat light, shot on an iPhone", True), ("flat colours", False), ("hand-painted storybook", False)):
            put(self.home / "runs/r1/batch.json", dict(way="clips", look=look)); self.assertEqual(deliver.lifelike("r1"), want, look)

    def test_a_script_nobody_read_comes_first(self):
        self.assertEqual(deliver.group(dict(said=[V.UNREAD]), []), deliver.FIRST); self.assertEqual(deliver.group(dict(said=[A.UNCHECKED]), []), deliver.FIRST); self.assertEqual(deliver.group(dict(said=[], moved=["fact a changed"]), []), deliver.FIRST)


class Notes(TO.Order):
    def test_a_look_in_the_brands_notes_is_not_lost_to_the_switches_of_today(self):
        put(self.home / "new.json", dict(route=True, readers=["promise"])); p = patch.object(core, "NEW_RUNS", self.home / "new.json"); p.start(); self.addCleanup(p.stop)
        with patch.object(order, "noted", lambda brand, word: dict(build=dict(look3d="clay", landing="none"), voice="v") if word == "batch" else {}): self.assertEqual(self.yes("n", brand="N", said="s", videos=dict(youtube=2), market="m", look="l", product="p", formats_from="fresh")["state"], "GO")
        card = read(self.home / "runs/n/batch.json"); self.assertEqual((card["build"], card["voice"]), (dict(route=True, readers=["promise"], look3d="clay", landing="none"), "v"))


def load_tests(loader, tests, pattern):
    """Only the tests written here: a borrowed class brings its own tests along, and they run in their own file."""
    suite = unittest.TestSuite()
    for k in (Place, Batch, Asked, Clip, Money, Settings, Words, Out, Notes): suite.addTests(k(n) for n in sorted(vars(k)) if n.startswith("test_"))
    return suite


if __name__ == "__main__":
    unittest.main()
