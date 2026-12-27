"""One big round, then one quick check (scripts/batch_round.py). No provider, no render."""
import safe
import json, sys, threading, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import batch_clear as C, batch_film as F, batch_jobs as J, batch_judge as V, batch_remarks as M, batch_round as R

KEY = dict(questions=[dict(ask=f"q{i}", answer=f"a{i}", vital="yes") for i in range(4)], camera=["x", "y"])
BEATS = [dict(start_s=0, end_s=4, show="A man ties a rope", say="Look"), dict(start_s=4, end_s=5, show="He jumps", say="", written="Now")]


def marks(good=4, *remarks):
    return dict(marks={str(i): dict(got="yes" if i <= good else "no", instead="") for i in range(1, 5)}, remarks=list(remarks))


class Desk:
    def __init__(self, home, answers=()):
        self.root = home / "runs/r1"; self.root.mkdir(parents=True); self.jobs = self; self.answers = dict(answers); self.asked = []; self.notes = []

    def ask(self, role, film, prompt, need, **how):
        self.asked.append((role, prompt)); got = self.answers[role]
        if isinstance(got, Exception): raise got
        return got

    def folder(self, film): return self.root
    def note(self, file, **row): self.notes.append((file, row))


class Round(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory(); self.addCleanup(t.cleanup); self.home = Path(t.name)
        self.film = dict(slot="a", tries=1, key=KEY, idea=dict(turn="he dares"), beats=BEATS)

    def test_strangers_are_asked_together_and_one_that_fails_is_no_verdict(self):
        n, lock = [], threading.Lock()
        def ask():
            with lock: n.append(1); k = len(n)
            if k == 1: raise J.Fault("no answer")
            return k
        self.assertEqual(sorted(R.many(ask, 3)), [2, 3])
        def none(): raise J.Fault("nobody")
        with self.assertRaisesRegex(J.Fault, "nobody"): R.many(none, 2)
        def limit(): raise J.Limit("enough")
        with self.assertRaises(J.Limit): R.many(limit, 2)
        self.assertEqual((R.most([True, True, False]), R.most([True, False]), R.most([None, True]), R.most([])), (True, False, True, False))

    def test_one_list_by_cause_and_no_remark_is_ever_lost(self):
        b = Desk(self.home, {"one list": dict(causes=[dict(remarks=[3], where="5 s", cause="too short", do="hold it", habit=""), dict(remarks="1 and 2", where="beat 1", cause="the rope looks like a snake", do="show it on the hook", habit="A thing looks like another thing"), dict(remarks=[1, 99], cause="twice", do=""), "rubbish"])})
        got = R.one_list(b, self.film, [["The viewer, unclear: a snake"], ["Picture fault at 2 s: a worm", "Picture fault at 5 s: gone"], ["The viewer, dull: slow"]], "film")
        self.assertTrue(got[0].startswith(C.AGAIN + " (2 of 3 saw it): the rope looks like a snake") and "Do: show it on the hook" in got[0])
        self.assertTrue(got[1].startswith("Picture fault at 5 s: too short")); self.assertEqual(got[2:], ["The viewer, dull: slow"], "what the list forgot is told as it was said")
        self.assertTrue(V.weighty(got)); self.assertFalse(V.broken(got), "advice stays advice, however many said it")
        rows = [json.loads(x) for x in (self.home / "state/stumbles.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["kind"], r["habit"]) for r in rows], [("film", "A thing looks like another thing")], "only what two of them met is learned")
        b.answers["one list"] = J.Fault("broken"); self.assertEqual(R.one_list(b, self.film, [["x"], ["y"]], "film"), ["x", "y"])
        n = len(b.asked); self.assertEqual((R.one_list(b, self.film, [["x"]], "film"), R.one_list(b, self.film, [[], []], "film")), (["x"], [])); self.assertEqual(len(b.asked), n, "one stranger needs no list")

    def test_one_who_did_not_get_it_does_not_break_what_the_others_got(self):
        b = Desk(self.home, {"one list": dict(causes=[])})
        one = lambda good, stop=False, sent=True, **k: dict(marks=marks(good), stopped=stop, sent=sent, **k)
        share, found, sent = R.verdict(b, self.film, [one(4), one(0, True, False), one(4)], .7, "film")
        self.assertEqual((share, sent), (1, True)); self.assertFalse(V.broken(found))
        share, found, sent = R.verdict(b, self.film, [one(0, True, False), one(0, True, False), one(4)], .7, "film", ["Never allowed, x: y"])
        self.assertEqual((share, sent), (0, False)); told = M.texts(found); self.assertEqual(told[0], "Never allowed, x: y"); self.assertTrue(told[1].startswith(C.LOST) and "felt stopped" in told[2]); self.assertEqual([x["said_by"] for x in found[:3]], [None, 2, 2])

    def test_what_strangers_stumble_over_again_is_told_as_advice(self):
        b = Desk(self.home)
        with patch.object(J, "HOME", self.home):  # without the skill's own list
            self.assertEqual(R.often(b, "film"), "")
            R.learn(b, self.film, ["A thing is too small"], "film"); self.assertEqual(R.habits(b, "film"), [], "once is chance")
            R.learn(b, dict(self.film, slot="b"), ["A thing is too small"], "film"); self.assertEqual((R.habits(b, "film"), R.habits(b, "script")), (["A thing is too small"], []))
            self.assertIn("Advice, not law", R.often(b, "film"))
        own = json.loads((J.HOME / "references/stumbles.json").read_text(encoding="utf-8")); self.assertEqual(sorted(own), ["film", "script"]); self.assertTrue(R.habits(b, "script"))

    def test_strangers_look_at_stills_without_words_before_anything_is_rendered(self):
        b = Desk(self.home, {"eyes": dict(opened="yes", pictures={"2.0s": dict(see="a snake")}), "eyes marker": dict(faults=[dict(second=2.0, meant="a rope", taken_for="a snake", people=2), dict(second=1, taken_for=""), 7])})
        asked = []
        with patch.object(F, "bare", lambda *a, **how: asked.append(how) or ["still-1.jpg"]):
            got = R.eyes(b, self.film, self.home, 150, BEATS)
            self.assertEqual(got, ["at 2.0 s: a snake (it should be: a rope) Both of them."]); self.assertEqual([r for r, _ in b.asked], ["eyes", "eyes", "eyes marker"])
            self.assertNotIn("A man ties a rope", b.asked[0][1], "who looks is told nothing"); self.assertIn("still-1.jpg", b.asked[0][1]); self.assertIn('"Now"', b.asked[-1][1])
            b.answers["eyes"] = J.Fault("nobody"); self.assertEqual(R.eyes(b, self.film, self.home, 150, BEATS), []); self.assertIn("goes on", b.notes[-1][1]["fault"])
            b.answers["eyes"] = J.Limit("enough")
            with self.assertRaises(J.Limit): R.eyes(b, self.film, self.home, 150, BEATS)
        self.assertTrue(asked and all(how == dict(plain=True) for how in asked), "who says what each thing is sees the setting as it was made, not through the film's look")
        at = R.moments(BEATS, 150); self.assertTrue(all(0 <= x < 150 for x in at) and len(at) == 4); self.assertEqual(len(R.moments([dict(start_s=i, end_s=i + 1) for i in range(60)], 1800)), 32)
        self.assertEqual(R.stood_out([]), "")

    def test_stills_lose_the_captions_and_the_film_keeps_them(self):
        (self.home / "src").mkdir(); voice = self.home / "src/voice.json"; voice.write_text(json.dumps(dict(caps=[dict(a=1)], lines=[])), encoding="utf-8"); before = voice.read_bytes(); seen = []
        with patch.object(F, "run", lambda *a, **k: (seen.append(json.loads(voice.read_text(encoding="utf-8"))["caps"]), (1, "broke"))[1]):
            with self.assertRaisesRegex(J.Fault, "broke"): F.bare(self.home, "a", [3], self.home)
        self.assertEqual((seen, voice.read_bytes()), ([[]], before))

    def test_after_a_mending_the_computer_says_which_seconds_changed(self):
        b = Desk(self.home); film = dict(self.film, seen=[dict(video="v.mp4", frames=150)]); (b.root / "v.mp4").write_bytes(b"x")
        with patch.object(R, "differs", lambda *a: [2.0, 3.5]):
            self.assertIn("at second 2.0, 3.5", R.kept(b, film, self.home, [1], 150)); self.assertEqual(R.kept(b, film, self.home, [1], 160), "", "another length cannot be compared")
            self.assertEqual(R.kept(b, self.film, self.home, [1], 150), "", "a first version has nothing before it")

    def test_versions_watched_by_a_different_number_are_compared_by_what_is_broken(self):
        old = dict(found=["Picture fault at 1 s: a", "Picture fault at 2 s: b"], sent=True, viewers=3); new = dict(found=["Picture fault at 1 s: a"] * 3, sent=False, viewers=1)
        self.assertIs(V.best([old, new]), new); self.assertIs(V.best([old, dict(new, found=["Never allowed, x: y"])]), old)


if __name__ == "__main__":
    unittest.main()
