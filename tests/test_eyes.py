"""What the blind readers are shown when the switch "eyes" is on, and that nothing changes without it. No video is opened."""
import json, sys, types, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_batch as TB
from test_batch import Stand, batch
import batch_ask as A, batch_clear as C, batch_eyes as E, batch_facts as X, batch_judge as V, batch_pair as Q, batch_view, core, endcard


class Times(unittest.TestCase):
    def test_dense_at_the_start_and_around_the_join_and_nothing_left_out(self):
        for frames, end in ((1047, 955 / 30), (1692, 53.4), (300, 10.0), (95, 1.0), (40, 40 / 30)):
            for every in (1.0, .5):
                got = [n / 30 for n in E.wanted(30, frames, end, every)]; self.assertEqual((got[0], got[-1]), (0, (frames - 1) / 30)); self.assertEqual(got, sorted(set(got)))
                gaps = [(a, b - a) for a, b in zip(got, got[1:])]; self.assertLessEqual(max(g for _, g in gaps), every + .05)
                self.assertTrue(all(g <= .31 for a, g in gaps if a + g <= 2 or end - 2 + .05 < a < end + 1.7), (frames, end, gaps))

    def test_the_drawn_part_ends_where_its_own_version_says_or_before_the_clip(self):
        b = types.SimpleNamespace(card=None, clips=dict(instagram=dict(pool=dict(seconds=4))), cfg={}); film = dict(platform="instagram", lands_on="pool", landed=True, seen=[dict(video="video-0.mp4", frames=600)])
        with patch.object(E, "facts", lambda v: (30, 900, 30.0)):
            self.assertEqual(E.drawn(b, film, "x/video-0.mp4"), 20.0); self.assertEqual(E.drawn(b, film, "x/video-1.mp4"), 26.0, "the version before may have been shorter"); self.assertEqual(E.drawn(b, dict(film, landed=False, seen=[]), "x/video-1.mp4"), 30.0)


class Switch(unittest.TestCase):
    setUp, go = TB.BatchTest.setUp, TB.BatchTest.go

    def seen(self, **build):
        asked = []
        path = self.home / "runs/t1/batch.json"; path.write_text(json.dumps(dict(json.loads(path.read_text(encoding="utf-8")), build=build)), encoding="utf-8")
        TB.machine(self); stand = Stand(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        with patch.object(C, "glimpses", lambda *a, **k: asked.append(("glance", k)) or ["seen-1.jpg", "heard.md"]), patch.object(batch.F, "sheets", lambda *a, **k: asked.append(("slow", k)) or dict(clip=["clip-1.jpg"], buttons=[], loudness="", effects=0)), patch.object(E, "drawn", lambda *a: 12.5):
            self.assertEqual(b.go()["made"], 1)
        return asked

    def test_off_nothing_new_is_asked_for_and_on_both_looks_know_where_the_drawing_ends(self):
        off = self.seen(); self.assertEqual({w for w, _ in off}, {"glance", "slow"}); self.assertTrue(all(k == {} for _, k in off), off)

    def test_on_both_looks_get_the_true_times(self):
        on = self.seen(eyes=True); self.assertEqual({w for w, _ in on}, {"glance", "slow"}); self.assertTrue(all(k == dict(end=12.5) for _, k in on), on)


class Marks(unittest.TestCase):
    """Which file the last viewer saw, and the four places where a film still changes after that."""
    setUp = TB.BatchTest.setUp

    def made(self, order=None, clips=None, readers=()):
        path = self.home / "runs/t1/batch.json"; path.write_text(json.dumps(dict(json.loads(path.read_text(encoding="utf-8")), build=dict(readers=list(readers)))), encoding="utf-8")
        if order: (self.home / "runs/t1/request.json").write_text(json.dumps(dict(order=order)), encoding="utf-8")
        def film(folder, key, frames, video): video.parent.mkdir(parents=True, exist_ok=True); video.write_bytes(b"drawn"); return video
        TB.machine(self); p = patch.object(batch.F, "film", film); p.start(); self.addCleanup(p.stop); stand = Stand(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.assertEqual(b.go()["made"], 1); return b, b.s["films"]["ig-01"], stand

    def test_a_film_that_goes_out_as_it_was_seen_carries_the_mark_of_that_file(self):
        b, f, _ = self.made(); self.assertEqual(f["watched"], core.file_id(b.folder(f) / f["seen"][-1]["video"])); self.assertTrue(f["watched"])

    def test_an_end_card_empties_it(self):
        with patch.object(endcard, "add", lambda *a, **k: 20.0): b, f, _ = self.made(dict(end_card="yes"))
        self.assertEqual(f["watched"], "")

    def test_a_change_a_new_clip_and_a_new_voice_empty_it(self):
        import batch_voice
        b, f, _ = self.made(); path = b.dir / "state.json"; now = lambda: core.read(path)["films"]["ig-01"]; had = path.read_bytes(); (b.root / "films/ig-01.mp4").write_bytes(b"drawn"); (b.folder(f) / "desk").mkdir(parents=True, exist_ok=True)
        with patch.object(batch.J, "HOME", self.home): V.asked_for("t1", "ig-01", "a bigger duck")
        self.assertEqual((now()["watched"], now()["was"]["had"]["watched"]), ("", f["watched"])); path.write_bytes(had); (b.root / "films/ig-01.mp4").write_bytes(b"drawn"); real = batch.Batch
        def with_clip(*a, **k): got = real(*a, **k); got.clips = {p: dict(pool=dict(file="pool")) for p in got.photos}; return got
        with patch.object(batch, "Batch", with_clip), patch.object(endcard, "land", lambda *a, out=None, **k: Path(out).write_bytes(b"drawn and landed") and 30.0): V.land("t1", "ig-01", "pool")
        self.assertEqual(now()["watched"], ""); path.write_bytes(had)
        with patch.object(batch_voice, "ROOT", self.home): batch_voice.revoice("t1", "")
        self.assertEqual(now()["watched"], "")

    def test_somebody_looks_at_a_new_end_only_when_the_run_asks_and_then_it_was_seen(self):
        asked = []
        def ends(jobs, role, slot, prompt, need, **k): asked.append(role); return dict(opened="yes", happened="a card came", felt="two things put together", because="the sound stopped")
        old = Stand.ask
        def ask(stand, role, film, prompt, need, **how): return ends(stand, role, film, prompt, need) if role == "join viewer" else old(stand, role, film, prompt, need, **how)
        with patch.object(endcard, "add", lambda *a, **k: 20.0), patch.object(Stand, "ask", ask), patch.object(A, "seconds_of", lambda *a: ["seen-1.jpg", "heard.md"]), patch.object(core, "file_id", lambda p: "id of " + Path(p).name):
            b, f, _ = self.made(dict(end_card="yes"), readers=["join_viewer"])
        self.assertEqual(asked, ["join viewer"]); self.assertEqual(f["watched"], "id of ig-01.mp4"); self.assertTrue(any("two things put together" in x for x in batch.M.texts(f["remarks"])))

    def test_an_untrue_promise_is_a_broken_film_and_without_the_reader_nobody_is_asked(self):
        b, f, stand = self.made(); self.assertNotIn("promise", stand.calls); b.build = dict(b.build, readers=["promise"])
        with patch.object(A, "promise", lambda *a: ([dict(second="3", promise="every room has a pool")], "no room has a pool")): got = batch_view.untrue(b, f, Path("x.mp4"))
        self.assertTrue(V.broken(got) and "no room has a pool" in got[0]); self.assertEqual(f["promises"][0]["promise"], "every room has a pool")
        with patch.object(A, "promise", lambda *a: ([dict(second="3", promise="wooden cottages")], "")): self.assertEqual(batch_view.untrue(b, f, Path("x.mp4")), [])
        def drowned(jobs, film, *a): film["harm_seen"] = [dict(second="41", looks_like="clothes and glasses left by a still pool")]; return [], ""
        with patch.object(A, "promise", drowned): got = batch_view.untrue(b, f, Path("x.mp4"))  # 26 Dec 2026: a resort's own film let a guest vanish in its pool for a joke
        self.assertTrue(got[0].startswith("Picture fault at 41 s") and "clothes and glasses" in got[0]); self.assertTrue(V.weighty(got) and not V.broken(got), "mended once more, never a reason to throw the film away"); self.assertNotIn("harm_seen", f)


class Promises(unittest.TestCase):
    def ask(self, *verdicts):
        said, seen = list(verdicts), []
        def ask(role, slot, prompt, need, **how):
            if role == "promise": return dict(opened="yes", promises=[dict(second="3", promise="a pool in every room"), dict(second="5", promise="a red sky")])
            seen.append(prompt); return dict(promises=said.pop(0))
        with patch.object(A, "room_of", lambda *a: ["seen-1.jpg"]), patch.object(E, "facts", lambda v: (30, 300, 10.0)), patch.object(A.J, "facts_of", lambda b: []): return *A.promise(types.SimpleNamespace(ask=ask), dict(slot="ig-01", beats=[]), "x.mp4", dict(brand="B"), end=8.0), seen

    def test_two_checkers_must_agree_before_a_film_is_sent_back(self):
        cheated, fine = dict(zip("is why".split(), ("cheated", "no room has one"))), {"is": "harmless"}
        rows, wrong, seen = self.ask({"1": cheated, "2": fine}, {"1": cheated}); self.assertIn("a pool in every room", wrong); self.assertNotIn("a red sky", wrong); self.assertNotIn("a red sky", seen[1]); self.assertIn("From 8.0 s on", seen[0])
        rows, wrong, seen = self.ask({"1": cheated, "2": fine}, {"1": fine}); self.assertEqual((wrong, len(seen)), ("", 2)); rows, wrong, seen = self.ask({"1": fine, "2": fine}); self.assertEqual((wrong, len(seen)), ("", 1))


class Pairs(unittest.TestCase):
    def test_both_stand_first_equally_often_and_the_same_is_an_answer(self):
        seen, films = [], [dict(video="old", beats=[dict(start_s=0, end_s=1, say="x")], end=None), dict(video="new", beats=None, end=None)]
        def ask(prompt, need, **how): first = prompt.index("folder k") < prompt.index("folder m"); seen.append(first); return dict(opened="yes", better="same" if len(seen) > 8 else "A" if first else "B", why="w")
        with patch.object(Q, "where", lambda *a: ([0], [0])), patch.object(E, "sheet", lambda *a, **k: ["clip-1.jpg"]), patch.object(E, "facts", lambda v: (30, 30, 1.0)), patch.object(Q, "strips", lambda *a: ["moves-1.jpg"]), patch.object(Q, "ThreadPoolExecutor", InTurn): got = Q.compare(ask, films, 9)
        self.assertEqual((seen.count(True), seen.count(False)), (5, 4)); self.assertEqual([n for n, _ in got], [0] * 8 + [None]); self.assertEqual(Q.said(got)["verdict"], "the first one, 8 of 9")

    def test_the_count_claims_no_more_than_it_shows(self):
        self.assertEqual([Q.said([(x, "") for x in v])["verdict"] for v in ([None] * 5 + [0] * 4, [0, 1], [], [1, 1, None])], ["no difference seen", "no difference seen", "nobody answered", "the second one, 2 of 3"])


class InTurn:
    def __init__(self, *a): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def map(self, f, rows): return [f(x) for x in rows]


class Facts(unittest.TestCase):
    def test_the_report_says_them_in_words(self):
        got = X.in_words(dict(film=dict(still_share=.61, join=dict(after_last_word_db=-28, quietest_db=-36, clip_starts_db=-17)), play=dict(brand_seen_s=0.0),
                              script=dict(first_word_s=3.6, written=[dict(from_s=.1, seconds=.87)], lines=[dict(in_time=False, beat_ends_s=8.7), dict(in_time=True, beat_ends_s=9)])))
        for x in ("The first words are heard at 3.6 s.", "The opening words are on screen for 0.9 s.", "at 8.7 s", "In 61% of its pictures nothing moves.", "drops to -36 dB", "first seen at 0.0 s"): self.assertIn(x, got)
        self.assertEqual(X.in_words(dict(film={}, script=dict(first_word_s=None))), "Nobody speaks in it."); self.assertEqual(X.in_words({}), "")

    def test_written_words_and_a_line_that_runs_over(self):
        beats = [dict(n=1, start_s=0, end_s=2, say="", written="one two"), dict(n=2, start_s=2, end_s=4, say="three four")]; voice = dict(caps=[dict(a=3, b=33, w=[["one", 3], ["two", 10]]), dict(a=66, b=120, w=[["three", 66]])])
        with patch.object(X, "speech", lambda wav: [(2.2, 4.5)]), TemporaryDirectory() as t: wav = Path(t) / "voice.wav"; wav.write_bytes(b"x"); got = X.of_script(beats, voice, wav, 5.0)
        self.assertEqual((got["first_word_s"], got["written"][0]["words"], got["written"][0]["seconds"], len(got["written"]), got["lines"][0]["in_time"]), (2.2, "one two", 1.0, 1, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
