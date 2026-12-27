"""What broke a later drawing is looked for in the earlier ones before one of them may go out (26 Dec 2026: films 5 and 7 of ten went out in their first drawing)."""
import safe
import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters")]
import batch_ask, batch_judge as V

TENTS = "Never allowed, a promise that is not true: at 29 s a viewer expects: tents to sleep in"


class Stand:
    def __init__(self, home): self.home, self.notes, self.saved = home, [], 0
    def folder(self, film): return self.home
    def note(self, name, **row): self.notes.append(row)
    def save(self): self.saved += 1
    jobs = None


class CarriedTest(unittest.TestCase):
    def film(self, home, *found):
        for n in range(len(found)): (home / f"video-{n}.mp4").write_bytes(b"x")
        return dict(slot="ig-07", title="T", beats=[], seen=[dict(video=f"video-{n}.mp4", found=list(f), sent=None, long=9) for n, f in enumerate(found)])

    def run_with(self, there, *found):
        home = Path(tempfile.mkdtemp()); b = Stand(home); film = self.film(home, *found); asked = []
        def still(jobs, film, video, beats, faults, end=None):
            asked.append((video.name, list(faults))); return (list(faults) if there or there is None else []), there is not None  # None: nobody could look, so nothing is taken away
        with patch.object(batch_ask, "still", still):
            batch_ask.carried(b, film, V.broken); batch_ask.carried(b, film, V.broken)
        return film, asked, b

    def test_the_first_drawing_cannot_go_out_with_what_its_later_one_was_refused_for(self):
        film, asked, b = self.run_with(True, ["small remark"], [TENTS], [])
        self.assertEqual(asked, [("video-0.mp4", [TENTS])], "asked once, about the one earlier drawing that could have gone out")
        self.assertEqual(V.best(film["seen"])["video"], "video-2.mp4", "the drawing without the tents")
        self.assertEqual(len(V.broken(film["seen"][0]["found"])), 1); self.assertEqual(b.notes[0]["about"], "an earlier version")

    def test_a_fault_that_a_mending_brought_in_does_not_cost_the_drawing_before_it(self):
        film, asked, _ = self.run_with(False, [], [TENTS])
        self.assertEqual(len(asked), 1); self.assertEqual(V.best(film["seen"])["video"], "video-0.mp4", "it was looked for and is not there")

    def test_nothing_is_asked_when_nothing_broke_or_the_earlier_one_is_broken_itself(self):
        self.assertEqual(self.run_with(True, ["a"], ["b"])[1], [])
        self.assertEqual(self.run_with(True, [TENTS], ["Never allowed, a character who looks under 18"])[1], [])

    def test_only_a_plain_no_takes_a_fault_away(self):
        class Jobs:
            def __init__(self, got): self.got = got
            def ask(self, *a, **how): return self.got
        home = Path(tempfile.mkdtemp()); video = home / "v.mp4"; video.write_bytes(b"x")
        with patch.object(batch_ask, "room_of", lambda *a, **k: ["1.jpg"]):
            ask = lambda got: batch_ask.still(Jobs(got), dict(slot="s"), video, [], ["a", "b"], 5)
            self.assertEqual(ask(dict(opened="yes", there={"1": {"is": "no"}, "2": {"is": "yes", "second": "3"}})), (["b"], True))
            self.assertEqual(ask(dict(opened="yes", there=[{"is": "No, looked"}, {}])), (["b"], True), "no answer for one is not a no")
            self.assertEqual(ask(dict(opened="yes", there={"1": {"is": "not sure"}, "2": {"is": "not clear, maybe at 4 s"}})), (["a", "b"], True), "a doubt is no plain no")
            self.assertEqual(ask(dict(opened="no", there={"1": {"is": "no"}, "2": {"is": "no"}})), (["a", "b"], False), "who did not look takes nothing away, and it is known that nobody looked")

    def test_a_reader_who_fails_holds_a_sound_drawing_back_once_and_never_for_good(self):
        film, asked, b = self.run_with(None, ["small remark"], [TENTS], [])  # nobody could look, both times
        self.assertEqual(len(asked), 2, "asked again at the next choice: nothing was written down as asked")
        self.assertEqual(film["seen"][0]["unlooked"], [TENTS]); self.assertNotIn("asked_for", film["seen"][0]); self.assertEqual(len(V.broken(film["seen"][0]["found"])), 1, "held back, not twice")
        with patch.object(batch_ask, "still", lambda *a, **k: ([], True)): batch_ask.carried(b, film, V.broken)
        self.assertEqual((V.broken(film["seen"][0]["found"]), V.best(film["seen"][:2])["video"]), ([], "video-0.mp4"), "a reader who looked cleared it")


if __name__ == "__main__":
    unittest.main()
