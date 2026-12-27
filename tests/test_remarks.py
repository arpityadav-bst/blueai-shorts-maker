"""A remark as a record: what is read out of its words, and that the words themselves never change. No provider, player, video or real state."""
import safe
import json, sys, unittest

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import batch_clear as C, batch_judge as V, batch_remarks as M

BEATS = [dict(start_s=0, end_s=4), dict(start_s=4, end_s=14), dict(start_s=14, end_s=17.5), dict(start_s=17.5, end_s=30)]


def spot(x, **how):
    r = M.record(x, **how); return r["from_s"], r["to_s"], r["beat"]


class Remarks(unittest.TestCase):
    def test_seconds_and_beats_are_read_from_the_words(self):
        for said, want in {
            "The viewer, dull: slow (at 14 to 17 s)": (14, 17, None),
            "The viewer, leaves: would swipe (at 5 or 6 s)": (5, 6, None),
            "The viewer, unclear: who is that (at start s)": (0, 0, None),
            "The viewer, unclear: lost (at 0 to 2 s)": (0, 2, None),
            "The viewer, unclear: a lot at once (at first 5 or 6 seconds s)": (0, 6, None),
            "The viewer, unclear: the hat (the red one) is odd (at 12 s)": (12, 12, None),
            "Picture fault at 24.5 s: the screen goes dark until 26 s": (24.5, 24.5, None),
            "Picture fault, over before the viewer understood it, give it more time: At 4.5 to 6 s the white thing": (4.5, 6, None),
            "Picture fault, only the words told the viewer what it is: The box at 34.0 to 35.5s: luggage": (34, 35.5, None),
            "Picture fault, over before the viewer understood it, give it more time: from 99 to 1 underwater, 44 to 46 s, went by": (44, 46, None),
            f"{C.AGAIN} (3 of 3 saw it): The walk runs long. Where: Beat 4 into beat 5, 14 to 21 s. Do: Cut it to 3 s": (14, 21, 4),
            f"{C.AGAIN} (3 of 3 saw it): The arm has no owner. Where: Beats 1, 5 and 7, gate sign. Do: Cut 2 s": (None, None, 1),
            "The viewer: Two voices. Where: Spoken lines, 4 to 32 s. Do: one voice": (4, 32, None),
            "Picture fault at 5 s: too short. Do: hold it 3 s": (5, 5, None),
            "The viewer, unclear: who waves. WHY IT STAYED: it is shown again at 9 s": (None, None, None),
            f"{C.PARTLY}: Why does it jump? It should be: after 3 s it is wet": (None, None, None),
            "The viewer, unclear: how do the 4 of them end": (None, None, None)}.items():
            self.assertEqual(spot(said), want, said)

    def test_the_film_fills_in_what_the_words_leave_open(self):
        self.assertEqual(spot("The viewer, dull: x (at 14 to 17 s)", beats=BEATS), (14, 17, 3)); self.assertEqual(spot("The viewer, dull: x (at start s)", beats=BEATS), (0, 0, 1))
        self.assertEqual(spot("The viewer, other: an ad (at end s)"), (None, None, None)); self.assertEqual(spot("The viewer, other: an ad (at end s)", beats=BEATS, long=33), (33, 33, None), "the real clip at the end lies in no beat")
        self.assertEqual(spot("The viewer: x. Where: Beat 2, 15 s", beats=BEATS), (15, 15, 2), "the beat somebody named counts")

    def test_how_many_said_it(self):
        self.assertEqual([M.record(x)["said_by"] for x in (f"{C.AGAIN} (3 of 3 saw it): x", f"{C.AGAIN}, dull: x", "The viewer, dull: x", "Picture fault at 3 s: x", "Never allowed, money: x", V.MISSED)], [3, 2, 1, 1, None, None])
        self.assertEqual(M.record(V.MISSED, said_by=2)["said_by"], 2)

    def test_the_words_never_change_and_a_record_stays_what_it_is(self):
        for x in ("The viewer, dull: slow (at 14 s)", V.UNSEEN, "", "x. Where: . Do: "): self.assertEqual(M.text(json.loads(json.dumps(M.record(x)))), x)
        one = dict(M.record("The viewer, dull: slow (at 14 s)"), sits_in="length", beat=9, note="kept"); again = M.record(one, beats=BEATS)
        self.assertEqual(again, one); self.assertIsNot(again, one)
        stayed = M.more(one, M.STAYED + "the joke needs it"); self.assertEqual((stayed["text"], stayed["sits_in"]), (one["text"] + " WHY IT STAYED: the joke needs it", "length"))
        self.assertEqual(set(M.record("x")), {"text", "said_by", "from_s", "to_s", "beat", "sits_in"})

    def test_whoever_compares_remarks_sees_no_difference_between_old_and_new(self):
        rows = ["Never allowed, money: x", f"{C.LOST}: who?", "Picture fault at 3 s: y", f"{C.PARTLY}: z", V.MISSED, f"{C.AGAIN}, dull: x"]
        self.assertEqual(M.texts(V.broken(M.records(rows))), V.broken(rows)); self.assertEqual(V.weighty(M.records(rows[2:3])), V.weighty(rows[2:3])); self.assertFalse(V.weighty(M.records(["The viewer, dull: x"])))
        for one in (V.UNSEEN, V.UNREAD): self.assertEqual(V.go_on(M.records([one]), True, 0, 1, 2), "keep")
        self.assertTrue(M.has(M.records([V.UNSEEN]), V.UNSEEN) and M.has([V.UNSEEN], V.UNSEEN)); self.assertFalse(M.has(M.records(rows), V.UNSEEN))
        old = [dict(video="a", found=rows[:1], sent=True), dict(video="b", found=rows[2:], sent=True), dict(video="c", found=[V.UNSEEN], sent=True)]
        self.assertEqual(V.best([dict(v, found=M.records(v["found"])) for v in old])["video"], V.best(old)["video"])
        film = dict(why_left={rows[2]: "it is quick"}); self.assertEqual(V.reasons(film, dict(found=M.records(rows[2:3]), sent=True)), V.reasons(film, dict(found=rows[2:3], sent=True)))
        film = {}; V.script(film, M.records([V.UNREAD])); self.assertEqual(M.texts(film["doubts"]), [V.UNREAD])


if __name__ == "__main__":
    unittest.main(verbosity=2)
