"""A bought voice speaks a script once, when it has passed its readers (switch "voice_once"). Its drafts are timed with the free voice.
26 Dec 2026: 32 purchases for 11 scripts, 20,768 letters bought for 7,797 that were used."""
import json, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T
from test_batch import Stand, batch

PAID = "fal:eleven-v3:Chris"


class VoiceOnce(unittest.TestCase):
    setUp = T.BatchTest.setUp

    def run_with(self, once, stand=None):
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", voice=PAID, voice_yes="this one", build=dict(voice_once=once))), encoding="utf-8")
        T.machine(self); spoke = []
        def speak(beats, voice, *a):
            spoke.append((voice, tuple(b["say"] for b in beats if b.get("say"))))
            return [range(int(T.F.RATE * (1.1 if voice else 1.4) * len(b["say"].split()))) if b.get("say") else None for b in beats]  # the free voice is slower: the times change when the real one speaks
        p = patch.object(T.F, "speak", speak); p.start(); self.addCleanup(p.stop)
        stand = stand or Stand(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        return b, b.go(), spoke

    def test_drafts_are_timed_free_and_the_chosen_voice_speaks_the_passed_script(self):
        b, out, spoke = self.run_with(True)
        self.assertEqual((out["state"], out["made"]), ("DONE", 1))
        film = b.mine[0]; words = tuple(x["say"] for x in film["beats"] if x.get("say"))
        paid = [w for v, w in spoke if v == PAID]; free = [w for v, w in spoke if not v]
        self.assertTrue(free, "every draft was timed with the free voice")
        self.assertEqual(set(paid), {words}, "the bought voice only ever spoke the script that went to the drawing")
        self.assertLess(spoke.index((None, free[0])), spoke.index((PAID, words)), "free first")
        self.assertNotIn("draft_voice", film, "the mark is gone once the real voice has spoken")
        said = next(x for x in film["beats"] if x.get("say"))
        self.assertAlmostEqual(said["end_s"] - said["say_at"] - T.F.TAIL, 1.1 * len(said["say"].split()), delta=.2, msg="the film is timed from the bought voice, not from the draft")

    def test_without_the_switch_every_draft_is_bought_as_before(self):
        b, out, spoke = self.run_with(False)
        self.assertEqual(out["made"], 1); self.assertTrue(all(v == PAID for v, _ in spoke)); self.assertFalse(b.drafts())

    def test_a_free_voice_has_no_drafts_and_a_limit_at_the_real_voice_pauses_the_batch(self):
        b, out, _ = self.run_with(True); film = dict(b.mine[0], draft_voice=True)
        b.cfg["voice"] = ""; self.assertFalse(b.drafts())
        b.cfg["voice"] = PAID; self.assertTrue(b.drafts())
        calls = []
        with patch.object(batch.batch_after, "timed", lambda *a: calls.append(1)):
            b.voiced(film); b.voiced(film)
        self.assertEqual(calls, [1], "spoken once, the second call finds nothing to do")
        def over(*a): raise T.J.Limit("too much", "money")
        late = dict(b.mine[0], draft_voice=True)
        with patch.object(batch.batch_after, "timed", over), self.assertRaises(T.J.Limit): b.voiced(late)
        self.assertTrue(late["draft_voice"], "what could not be bought is still owed: the next start buys it")


if __name__ == "__main__":
    unittest.main()
