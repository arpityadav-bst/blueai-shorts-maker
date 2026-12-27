"""A format's other films begin when its stage is open, not when its first film is finished (switch "stage_first"), and a new stage is seen by strangers
and mended once before any other film is drawn on it. 26 Dec 2026: seven of ten films waited two hours for three first films."""
import json, sys, threading, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T
from test_batch import Stand, batch
import batch_setting as BS


class Watch(Stand):
    """The first film is watched, and before its mending begins it waits a moment for another film to begin its drawing, and says whether one did."""

    def __init__(self, wait):
        super().__init__(bad_films=["ig-01"]); self.began, self.wait, self.saw = threading.Event(), wait, None

    def run(self, role, film, prompt, **how):
        if role == "scene on stage": self.began.set()
        if role == "scene redo" and self.saw is None: self.saw = self.began.wait(self.wait)  # the first film was watched and is about to be mended
        return super().run(role, film, prompt, **how)



class StageFirst(unittest.TestCase):
    setUp = T.BatchTest.setUp

    def go(self, first, wait):
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=dict(stage_first=first))), encoding="utf-8")
        T.machine(self); stand = Watch(wait); b = batch.Batch("t1", lanes=3, jobs=stand, only=["ig-01", "ig-02"]); stand.films = lambda: b.mine
        return b, b.go(), stand

    def test_the_second_film_is_drawn_while_the_first_is_still_being_mended(self):
        b, out, stand = self.go(True, 30)
        self.assertEqual((out["state"], out["made"]), ("DONE", 2))
        self.assertTrue(stand.saw, "the stage was open before the first film was finished")
        self.assertEqual((stand.calls.count("scene"), stand.calls.count("scene on stage")), (1, 1), "one film built the stage, the other was drawn on it")
        self.assertFalse(b.opening); self.assertTrue(all(not t.is_alive() for t in b.side))

    def test_without_the_switch_the_second_film_waits_for_the_first_as_before(self):
        b, out, stand = self.go(False, 1.5)
        self.assertEqual(out["made"], 2); self.assertFalse(stand.saw); self.assertEqual(b.side, [])

    def test_a_new_stage_is_seen_by_strangers_and_mended_once_before_it_opens(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); home = Path(temp.name) / "format-fine"; home.mkdir(); (home / "stage.tsx").write_text("x", encoding="utf-8")
        notes, done = [], []
        b = NS(lock=threading.RLock(), opens={}, opening=set(), fresh={home.name}, stop="", root=Path("runs/t1"), build=dict(stage_first=True, readers=[]), note=lambda *a, **k: notes.append(k))
        def board(batch, where): (where / "board.json").write_text("{}", encoding="utf-8")
        def mend(batch, where, first=False): done.append((first, BS.opened(batch, where)))
        with patch.object(BS.P, "board", board), patch.object(BS, "seen_parade", lambda batch, where: ["a stranger at frame 3: the son looks like a child"]), patch.object(BS, "mend", mend):
            BS.open_stage(b, home); BS.open_stage(b, home)
        self.assertEqual(done, [(True, False)], "mended once, in place, and closed to other films while that lasted")
        self.assertTrue(BS.opened(b, home)); self.assertEqual(notes, [])
        self.assertFalse((home / BS.OPENING).exists(), "the mark for other runs is gone when it is open")
        (home / BS.OPENING).write_text("another-run", encoding="utf-8")
        with patch.object(BS.batch_parts, "holder", lambda batch, where: "another-run"): self.assertFalse(BS.opened(b, home), "another run is still mending it")
        with patch.object(BS.batch_parts, "holder", lambda batch, where: ""): self.assertTrue(BS.opened(b, home), "a mark left by a crash holds nobody up")

    def test_the_first_mending_copies_a_stage_whose_lock_this_batch_holds(self):
        import ledger, batch_jobs as J
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); root = Path(temp.name); home = root / "stages/format-fine"; home.mkdir(parents=True)
        for name in ("stage.tsx", "board.tsx", "board.json", BS.OPENING): (home / name).write_text("{}", encoding="utf-8")
        held = ledger.grab(home / BS.batch_parts.LOCK); self.addCleanup(held.close); self.assertTrue(held)
        b = NS(dir=root / "batch", root=root / "runs/t1", cfg={}, lock=threading.RLock()); b.dir.mkdir()
        def parade(*a): raise J.Fault("the copy is made, the test ends here")
        with patch.object(BS, "remarks", lambda batch, where: ["the guide looks naked"]), patch.object(BS.P, "desk_of", lambda *a: None), patch.object(BS.shutil, "copyfile", lambda *a: None), patch.object(BS.P, "parade", parade):
            with self.assertRaises(J.Fault) as said: BS.mend(b, home, first=True)
        self.assertIn("the test ends here", str(said.exception), "the locked file did not stop the copy")
        trial = b.dir / "mend-format-fine/setting"
        self.assertEqual(sorted(p.name for p in trial.iterdir()), ["board.json", "board.tsx", "stage.tsx"], "the lock and the mark stay where they are")

    def test_a_mending_that_fails_never_costs_the_stage_and_nothing_is_mended_without_the_switch(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); home = Path(temp.name) / "format"; home.mkdir(); (home / "stage.tsx").write_text("x", encoding="utf-8")
        notes, seen = [], []
        b = NS(lock=threading.RLock(), opens={}, opening=set(), fresh={home.name}, stop="", root=Path("runs/t1"), build=dict(stage_first=True, readers=[]), note=lambda *a, **k: notes.append(k))
        def board(batch, where): (where / "board.json").write_text("{}", encoding="utf-8")
        def broke(batch, where, first=False): raise ValueError("the writer answered nothing")
        with patch.object(BS.P, "board", board), patch.object(BS, "seen_parade", lambda batch, where: ["x"]), patch.object(BS, "mend", broke):
            BS.open_stage(b, home)
        self.assertTrue(BS.opened(b, home)); self.assertIn("used as it is", notes[0]["fault"])
        (home / "board.json").unlink(); b.build = dict(stage_first=False, readers=[])
        with patch.object(BS.P, "board", board), patch.object(BS, "seen_parade", lambda batch, where: seen.append(1) or ["x"]), patch.object(BS, "mend", broke):
            BS.open_stage(b, home)
        self.assertEqual(seen, [], "as before: no stranger is asked unless the run names the reader"); self.assertTrue(BS.opened(b, home))
        (home / "board.json").unlink(); b.build = dict(stage_first=True, readers=[]); b.fresh = set(); done = []
        with patch.object(BS.P, "board", board), patch.object(BS, "seen_parade", lambda batch, where: ["x"]), patch.object(BS, "mend", lambda *a, **k: done.append(1)):
            BS.open_stage(b, home)
        self.assertEqual(done, [], "a stage an earlier batch left without a board may carry films: it is never mended where it stands")
        (home / BS.OPENING).write_text("t1", encoding="utf-8"); notes.clear()
        with patch.object(BS.batch_parts, "holder", lambda batch, where: ""): BS.open_stage(b, home)
        self.assertIn("cut off by a stop", notes[0]["fault"]); self.assertFalse((home / BS.OPENING).exists())


if __name__ == "__main__":
    unittest.main()
