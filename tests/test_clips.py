"""Films from bought moving clips: the money, the restarts and the fixes, with stand-ins for fal, the writers and the viewers. Nothing is bought."""
import safe
import io, json, sys, unittest, urllib.error
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import batch_paint as BP, batch_jobs as J, fal_media as M

WORDS = "Papa stands in the middle of the lawn with a heavy log in both hands while the aunt watches"
MOVES = "Papa slowly lowers the log and starts to laugh"


class Desk:
    """The little of a batch these steps need."""
    def __init__(self, home, answers=(), limit=5.0):
        self.dir, self.root, self.stop, self.cfg, self.answers, self.asked, self.rows = home / "batch", home, "", dict(look="anime", spend_limit_usd=limit), list(answers), [], []
        self.dir.mkdir(exist_ok=True); self.jobs = self; self.cards = {"ig-01": dict(name="nag", platform="instagram")}
        self.brief, self.photos = dict(brand="B", facts={}), dict(instagram={})
    def spent(self): return round(sum(r["usd"] for r in self.rows), 4)
    def note(self, file, **row): self.rows.append(row)
    def save(self): pass
    def ask(self, role, film, prompt, need, **how):
        self.asked.append((role, prompt)); return self.answers.pop(0)
    def run(self, role, film, prompt, **how):
        self.asked.append((role, prompt)); got = self.answers.pop(0)
        return (got if isinstance(got, str) else json.dumps(got)), "s"


def shot(n, picture=WORDS, motion=MOVES): return dict(n=n, picture=f"{picture}, moment {n}", motion=motion, sound="")
def fine(*beats): return dict(beats={str(n): dict(ok="yes") for n in beats})


class Clips(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory(); self.addCleanup(t.cleanup); self.home = Path(t.name); self.bought = []
        def still(prompt, refs, out, ticket, accepted): accepted(); self.bought.append(("picture", prompt)); Path(out).write_bytes(prompt.encode())
        def clip(image, prompt, out, ticket, accepted): accepted(); self.bought.append(("clip", prompt)); Path(out).write_bytes(b"clip " + prompt.encode())
        for target, name, new in ((M, "still", still), (M, "clip", clip), (M, "shape", lambda v: (512, 912, 6.0)), (BP.media_sheets, "grid", lambda *a: None)):
            p = patch.object(target, name, new); p.start(); self.addCleanup(p.stop)
        self.kit = self.home / "stage"; self.kit.mkdir()
        for n in ("cast.jpg", "place.jpg"): (self.kit / n).write_bytes(n.encode())
        (self.kit / "look.json").write_text(json.dumps(dict(look="anime", cast=[dict(name="Papa", looks="fifty")], place="a lawn")), encoding="utf-8")

    def painter(self, B, beats=3):
        script = dict(frames=60 * beats, beats=[dict(n=i, first_frame=60 * (i - 1), last_frame=60 * i - 1, say="x", show=f"shows {i}") for i in range(1, beats + 1)])
        film = getattr(self, "film", None) or dict(slot="ig-01", tries=1); self.film = film
        p = BP.Painter(B, film, self.kit, self.home / "desk", script); p.built = lambda: p.alive()
        return p

    def count(self, what): return sum(k == what for k, _ in self.bought)

    # ---- the money
    def test_a_job_fal_took_is_counted_once_and_picked_up_again(self):
        """The answer is lost after fal took the job: it is counted, and the next try asks for the same job and submits nothing."""
        posts, polls = [], []
        def line(ask, timeout=0):
            url = ask if isinstance(ask, str) else ask.full_url
            if not isinstance(ask, str) and ask.data: posts.append(url); return io.BytesIO(json.dumps(dict(request_id="r", status_url="https://q/status", response_url="https://q/result")).encode())
            if url.endswith("status"):
                polls.append(1)
                if len(polls) <= self.lost: raise urllib.error.URLError("the line is down")
                return io.BytesIO(b'{"status":"COMPLETED"}')
            if url.endswith("result"): return io.BytesIO(json.dumps(dict(video=dict(url="https://q/file"))).encode())
            return io.BytesIO(b"the clip")
        clock = iter(range(0, 10 ** 6, 400)); B = Desk(self.home); (self.home / "p.jpg").write_bytes(b"p"); self.lost = 3
        patch.stopall()
        with patch.object(M.urllib.request, "urlopen", line), patch.object(M.time, "sleep", lambda s: None), patch.object(M.time, "time", lambda: next(clock)), patch.object(M, "key", lambda: "k"), patch.object(M, "shape", lambda v: (512, 912, 6.0)):
            with self.assertRaisesRegex(J.Fault, "not bought again"): BP.animate(B, self.home / "p.jpg", MOVES, self.home / "o.mp4")
            self.assertEqual((len(posts), len(B.rows), len(list(B.dir.glob("pictures/*.job")))), (1, 1, 1))
            self.lost = 0; BP.animate(B, self.home / "p.jpg", MOVES, self.home / "o.mp4")
        self.assertEqual((len(posts), len(B.rows), (self.home / "o.mp4").read_bytes(), len(list(B.dir.glob("pictures/*.job")))), (1, 1, b"the clip", 0))
        self.assertEqual(BP.HELD[str(B.dir)], 0)

    def test_a_job_fal_refuses_outright_costs_nothing(self):
        def no(ask, timeout=0): raise urllib.error.HTTPError("u", 422, "no", {}, io.BytesIO(b"bad prompt"))
        patch.stopall(); B = Desk(self.home)
        with patch.object(M.urllib.request, "urlopen", no), patch.object(M, "key", lambda: "k"), self.assertRaisesRegex(J.Fault, "bad prompt"):
            BP.buy(B, "x", [], self.home / "o.jpg")
        self.assertEqual((B.rows, BP.HELD[str(B.dir)]), ([], 0))

    def test_another_maker_is_really_asked(self):
        B = Desk(self.home); (self.home / "p.jpg").write_bytes(b"p")
        BP.animate(B, self.home / "p.jpg", MOVES, self.home / "o.mp4"); BP.animate(B, self.home / "p.jpg", MOVES, self.home / "o.mp4")
        self.assertEqual(self.count("clip"), 1)
        with patch.object(M, "CLIP", ("another/maker", .02, 6)): BP.animate(B, self.home / "p.jpg", MOVES, self.home / "o.mp4")
        self.assertEqual(self.count("clip"), 2)

    def test_nothing_is_bought_once_the_batch_is_stopping(self):
        B = Desk(self.home); B.stop = "Stop the look cannot be made"
        with self.assertRaises(J.Stop): BP.buy(B, "x", [], self.home / "o.jpg")
        self.assertEqual(self.bought, [])

    # ---- the pictures before the clips
    def test_no_clip_for_a_picture_that_was_refused(self):
        young = dict(shots=[dict(shot(2), picture=WORDS + ", a boy beside him")])
        B = Desk(self.home, [dict(bed="warm", shots=[shot(1), shot(2), shot(3)]), dict(beats={**fine(1, 3)["beats"], "2": dict(ok="no", problem="looks under 18")}), young, dict(shots=[])])
        p = self.painter(B); p.start()
        with self.assertRaisesRegex(J.Fault, "did not change.*beats 2"): p.look(1)
        self.assertEqual(self.count("clip"), 0)

    def test_a_viewer_who_does_not_answer_is_not_a_yes(self):
        B = Desk(self.home, [dict(bed="warm", shots=[shot(1), shot(2), shot(3)]), fine(1), fine(1)])
        p = self.painter(B); p.start()
        with self.assertRaisesRegex(J.Fault, "did not answer for every beat"): p.look(1)
        self.assertEqual(self.count("clip"), 0)

    def test_the_made_again_picture_is_seen_again_and_only_that_one(self):
        B = Desk(self.home, ["not json", dict(bed="warm", shots=[shot(1), shot(2), shot(3)]), dict(beats=[dict(n=1, ok="yes"), dict(n=2, ok="no", problem="x"), dict(n=3, ok="yes")]), dict(shots=[dict(shot(2), n="2", picture=WORDS + ", seen close")]), fine(2)])
        p = self.painter(B); p.start(); p.look(1)  # the first answer was broken: asked for once more, the film goes on
        self.assertEqual((self.count("picture"), self.count("clip")), (4, 3))
        self.assertNotIn("1: shows", B.asked[-1][1]); self.assertIn("2: shows 2", B.asked[-1][1])

    def test_a_fix_of_the_movement_buys_one_clip_and_judges_nothing_again(self):
        B = Desk(self.home, [dict(bed="warm", shots=[shot(1), shot(2), shot(3)]), fine(1, 2, 3)])
        p = self.painter(B); p.start(); p.look(1); before = list(self.bought); B.answers = [dict(shots=[shot(1, motion="Papa turns round slowly and smiles at her")])]
        p.redo("he melts", "a man"); p.look(1)
        self.assertEqual([k for k, _ in self.bought[len(before):]], ["clip"]); self.assertFalse(B.answers)

    def test_a_restart_during_the_clips_buys_only_what_is_missing(self):
        B = Desk(self.home, [dict(bed="warm", shots=[shot(1), shot(2), shot(3)]), fine(1, 2, 3)], limit=3 * .0398 + .15)
        p = self.painter(B); p.start()
        with self.assertRaises(J.Limit): p.look(1)
        self.assertEqual((self.count("picture"), self.count("clip")), (3, 1))
        B.cfg["spend_limit_usd"] = 5; p = self.painter(B); p.start(); p.look(1)  # no writer and no viewer is asked again
        self.assertEqual((self.count("picture"), self.count("clip")), (3, 3))

    # ---- the two reference sheets
    def test_the_sheets_go_on_after_a_pause_where_they_stopped(self):
        (self.kit / "look.json").unlink(); ok = dict(under_18="no", wrong="no", words="no", cast_look="yes", place_look="yes")
        cast = [dict(name="Papa", looks="a man of fifty, no logo on his shirt"), dict(name="the aunt", looks="a woman of forty, not a teenager")]
        B = Desk(self.home, [dict(cast=cast, place="a lawn"), dict(ok, wrong="place.jpg: a blank band on top")])  # "no logo" is no logo; the pause comes at the second viewer
        with self.assertRaises(IndexError): BP.sheets(B, self.kit, B.cards["ig-01"])
        self.assertEqual(self.count("picture"), 3)  # the people passed: only the place was made again
        B.answers = [ok]; BP.sheets(B, self.kit, B.cards["ig-01"])
        self.assertEqual((self.count("picture"), [r for r, _ in B.asked].count("look sheets again")), (3, 0))

    def test_a_cast_with_a_child_is_sent_back_and_not_kept(self):
        (self.kit / "look.json").unlink(); bad = dict(cast=[dict(name="Papa", looks="x"), dict(name="the boy", looks="y")], place="a lawn")
        B = Desk(self.home, [bad, bad])
        with self.assertRaisesRegex(J.Stop, "without a child"): BP.sheets(B, self.kit, B.cards["ig-01"])
        self.assertFalse(list(B.dir.glob("sheets-*/asked.json"))); self.assertEqual(self.bought, [])

    def test_two_looks_never_share_their_people(self):
        self.assertNotEqual(BP.home_of("A warm hand painted watercolour"), BP.home_of("a warm hand painted water ink"))
        self.assertEqual(BP.home_of("Anime"), BP.home_of(" anime "))


if __name__ == "__main__":
    unittest.main()
