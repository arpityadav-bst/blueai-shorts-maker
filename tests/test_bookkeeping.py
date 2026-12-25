"""What a batch writes down beside its films: the list of made films, the job guard, the line of a finished film, which batch is running, and a format that keeps its chance of a board.
No provider, player, video or real state."""
import json, sys, time, types, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_batch as TB
from test_batch import J, Stand, batch
import batch_judge as V, batch_play as P, batch_report as R, ledger


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


class Bookkeeping(unittest.TestCase):
    setUp, go = TB.BatchTest.setUp, TB.BatchTest.go

    def test_a_made_film_is_written_down_once_with_everything_later_steps_ask_for(self):
        b, out = self.go(Stand()); path = self.home / "state/made.jsonl"; rows = lines(path); self.assertEqual(len(rows), 3)
        film = b.s["films"][rows[0]["slot"]]; row = rows[0]
        self.assertEqual((row["id"], row["seconds"], row["format"], row["voice"], row["look"], row["landing_clip"], row["posted_id"], row["test"]), (f"t1/{film['slot']}/1", film["seconds"], b.cards[film["slot"]]["name"], "free", "3D plain", "", "", False))
        self.assertRegex(row["date"], r"^\d{4}-\d\d-\d\d$"); self.assertIn("kind", row)
        b.report(time.time()); film["seconds"] = 99; b.report(time.time()); self.assertEqual(lines(path), rows, "started again, or changed: still the same film")
        old = {k: rows[0][k] for k in ("brand", "run", "slot", "platform", "title", "subject", "turn", "ending")}; path.write_text(json.dumps(old) + "\nbroken\n", encoding="utf-8")
        R.kept(b, [film], path); self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 2, "a row from before these fields is the same film")
        path.write_text(json.dumps(old) + "\n", encoding="utf-8"); self.assertTrue(any(old["title"] in x for x in b.past()), "old rows still read")

    def test_the_number_of_an_idea_goes_on_when_its_slot_starts_again(self):
        b, out = self.go(Stand()); film = next(iter(b.s["films"].values())); self.assertEqual(film["idea_no"], 1)
        b.s["pool"][film["group"]] = [dict(film["idea"], title="another", id="x")]; film["tries"] = 0
        self.assertTrue(b.next_idea(film)); self.assertEqual((film["tries"], film["idea_no"]), (1, 2))

    def test_the_job_guard_follows_what_films_really_took(self):
        with TemporaryDirectory() as t:
            home = Path(t); self.assertEqual(R.guard(home, 3), 270)
            def run(name, films, jobs, state="done"):
                root = home / "runs" / name; (root / "films").mkdir(parents=True); (root / "batch").mkdir()
                for i in range(films): (root / "films" / f"ig-{i}.mp4").write_bytes(b"x")
                (root / "batch/state.json").write_text(json.dumps(dict(films={f"ig-{i}": dict(state=state) for i in range(films)})), encoding="utf-8"); (root / "batch/jobs.jsonl").write_text('{"role": "x"}\n' * jobs, encoding="utf-8")
            run("a", 2, 140); self.assertEqual((R.guard(home, 1), R.guard(home, 10)), (150, 1400), "seventy a film gives at least a hundred and forty a film")
            run("b", 1, 900, "build"); (home / "runs/c/batch").mkdir(parents=True); (home / "runs/c/batch/state.json").write_text("{broken", encoding="utf-8"); self.assertEqual(R.guard(home, 10), 1400, "a film that is not finished, or a broken file, says nothing")
            run("d", 8, 8); self.assertEqual(R.guard(home, 10), 690, "never under the old sum")

    def test_a_finished_film_is_told_at_once(self):
        b, out = self.go(Stand()); rows = lines(b.dir / "ready.jsonl"); self.assertEqual({r["slot"] for r in rows}, set(b.s["films"])); self.assertEqual(len(rows), 3)
        for r in rows: self.assertEqual((Path(r["file"]), r["title"]), (b.root / "films" / f"{r['slot']}.mp4", b.s["films"][r["slot"]]["title"])); self.assertTrue(r["when"])

    def test_only_a_lock_somebody_holds_means_a_batch_is_running(self):
        with TemporaryDirectory() as t, patch.object(ledger, "HOME", Path(t)):
            for name in ("one", "two"): (Path(t) / "runs" / name / "batch").mkdir(parents=True); (Path(t) / "runs" / name / "batch/batch.lock").write_bytes(b"1")
            self.assertEqual(ledger.running(), [])
            with ledger.exclusive(Path(t) / "runs/two/batch/batch.lock"): self.assertEqual(ledger.running(), ["two"])
            self.assertEqual(ledger.running(), []); self.assertEqual((Path(t) / "runs/one/batch/batch.lock").read_bytes(), b"1")

    def test_a_framing_fault_of_the_player_never_locks_a_format(self):
        with TemporaryDirectory() as t:
            home = Path(t) / "stage"; home.mkdir(); told, tried = [], []
            def batch_(): return types.SimpleNamespace(stop="", dir=Path(t), root=Path(t) / "run", unframed=set(), note=lambda file, **row: told.append(row), jobs=types.SimpleNamespace(run=lambda *a, **k: ("DONE", "s")))
            def parade(error):
                def run(*a): tried.append(1); raise error
                return run
            real = TB.batch.P.board if not hasattr(TB.batch.P.board, "mock_calls") else P.board
            with patch.object(P, "desk_of", lambda B, home, desk: desk.mkdir(parents=True)):
                b = batch_()
                with patch.object(P, "parade", parade(P.Framing("the head is out of the picture"))): real(b, home); real(b, home)
                self.assertEqual((len(tried), len(told), P.settled(home)), (1, 1, False), "tried once in a batch, and nothing is locked")
                with patch.object(P, "parade", parade(P.Framing("again"))): real(batch_(), home)
                self.assertEqual(len(tried), 2, "the next batch tries again")
                with patch.object(P, "parade", parade(ValueError("the board is wrong"))): real(batch_(), home)
                self.assertTrue((home / "board.failed").is_file(), "a fault of the board still says so")


if __name__ == "__main__":
    unittest.main(verbosity=2)
