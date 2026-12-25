"""A film that is told anew has to win against the film it replaces, and whoever mends a film is told what carries it (26 Dec 2026)."""
import json, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import test_batch as TB, test_eyes as TE
import batch, batch_guard as G, batch_judge as V, batch_pair, batch_parts, batch_remarks as M, batch_report, batch_voice, core, deliver

sys.local_tools = True  # stand-in films are written here. No program is started
copy = lambda a, z: Path(z).write_bytes(Path(a).read_bytes() if Path(a).is_file() else b"{}")  # the voice is a stand-in that writes no file


def tree(a, z, **k):
    Path(z).mkdir(parents=True, exist_ok=True); [copy(p, Path(z) / p.name) for p in Path(a).iterdir() if p.is_file()]


class Stand(TB.Stand):
    forget, asked, dead = 0, None, ()

    def ask(self, role, film, prompt, need, **how):
        self.asked = [*(self.asked or []), (role, prompt)]
        if role in self.dead: raise V.J.Fault("nobody answered")
        if role == "heart check" and self.forget:
            self.forget -= 1; return dict(moment_there="no", before_there="none", missing="nobody sees it grow")
        return super().ask(role, film, prompt, need, **how)

    def told(self, role): return [p for r, p in self.asked or [] if r == role]


class Guard(unittest.TestCase):
    setUp = TE.Marks.setUp
    made = TE.Marks.made

    def anew(self, votes, wish="funnier", stand=None, had=None, **how):
        """A finished film is told anew and goes through the batch. votes: what the readers say who see both."""
        b, f, _ = self.made(); out = b.root / "films/ig-01.mp4"; out.parent.mkdir(exist_ok=True); out.write_bytes(b"the film from before"); (b.folder(f) / "desk").mkdir(parents=True, exist_ok=True); before = json.loads(json.dumps(f))
        for one in (patch.object(V.shutil, "copyfile", copy), patch.object(V.shutil, "copytree", tree), patch.object(V, "landed", lambda *a: None)): one.start(); self.addCleanup(one.stop)
        with patch.object(batch.J, "HOME", self.home): V.asked_for("t1", "ig-01", wish, **how)
        path = b.dir / "state.json"; state = core.read(path); state["films"]["ig-01"]["was"]["had"].update(had or {}); core.write_json(path, state, replace=True)
        stand = stand or Stand(); seen = []; stand.films = lambda: [state["films"]["ig-01"]]; again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"])
        def look(ask, films, **k):
            seen.append(films)
            if isinstance(votes, Exception): raise votes
            return [(v, "its joke is told") for v in votes]
        with patch.object(batch_pair, "compare", look): got = again.go()
        self.assertEqual(got["made"], 1, got); return again, again.s["films"]["ig-01"], out, seen, before, stand

    def test_a_remake_that_loses_or_draws_stays_in_the_drawer(self):
        for votes in ([0, 0, 1], [None, None, None], [0, 1, None]):
            with self.subTest(votes):
                TE.Marks.setUp(self); b, f, out, seen, before, _ = self.anew(votes, words=True)
                self.assertEqual((len(seen), out.read_bytes(), f["state"], f["beats"], f["title"]), (1, b"the film from before", "done", before["beats"], before["title"]))
                kept = b.folder(f) / f["remake"]["folder"] / "film.mp4"; self.assertEqual(kept.read_bytes(), b"drawn"); self.assertNotIn("was", f)
                line = next(x for x in f["remarks"] if M.starts(x, G.KEPT)); self.assertIn("You asked: funnier", M.text(line)); self.assertIn("shorts.py other t1 ig-01", M.text(line))
                self.assertTrue(batch_report.watched_whole(f)); self.assertEqual(deliver.group(dict(said=f["remarks"], seats=[], moved=[], template="x", viewing=None), set()), deliver.BEFORE)

    def test_a_remake_that_wins_goes_out(self):
        b, f, out, seen, _, _ = self.anew([1, 1, 0], words=True); self.assertEqual((len(seen), out.read_bytes(), "remake" in f, "was" in f), (1, b"drawn", False, False))
        self.assertFalse(any(M.starts(x, G.KEPT) for x in f["remarks"]))

    def test_the_person_can_take_the_other_one_and_turn_it_round_again(self):
        b, f, out, *_ = self.anew([0, 0, 0], words=True)
        with patch.object(batch, "Batch", lambda *a, **k: b):
            got = G.take("t1", "ig-01"); self.assertEqual((got["state"], out.read_bytes()), ("TAKEN", b"drawn")); self.assertFalse(any(M.starts(x, G.KEPT) for x in f["remarks"])); self.assertIn("batch t1", got["next"], "its title is still to be written")
            G.take("t1", "ig-01"); self.assertEqual(out.read_bytes(), b"the film from before"); G.take("t1", "ig-01"); self.assertEqual(out.read_bytes(), b"drawn")
        f.pop("remake")
        with patch.object(batch, "Batch", lambda *a, **k: b), self.assertRaisesRegex(ValueError, "no other version"): G.take("t1", "ig-01")

    def test_nobody_compares_what_a_reader_cannot_judge_or_what_may_not_stay(self):
        for name, how, had in (("only drawn again", {}, {}), ("another voice", dict(words=True, voice="none"), {}), ("another pace", dict(speed=1.2), {}), ("broken before", dict(words=True), dict(remarks=["Untrue: it promises a prize"]))):
            with self.subTest(name), patch.object(V, "broken", lambda rows, real=V.broken: [x for x in rows if M.starts(x, "Untrue")] or real(rows)):
                TE.Marks.setUp(self); _, f, out, seen, *_ = self.anew([0, 0, 0], had=had, **how); self.assertEqual((seen, out.read_bytes()), ([], b"drawn"))
        TE.Marks.setUp(self)
        with patch.object(batch_parts, "moved", lambda *a: ["f1 changed"]): self.assertEqual(self.anew([0, 0, 0], words=True)[3], [])

    def test_a_comparison_that_fails_costs_nothing_and_is_said(self):
        for votes in (V.J.Fault("no picture"), []):
            TE.Marks.setUp(self); _, f, out, *_ = self.anew(votes, words=True); self.assertEqual(out.read_bytes(), b"drawn"); self.assertTrue(any("Nobody could look at this film beside" in x for x in M.texts(f["remarks"])))

    def test_new_words_for_a_whole_run_are_compared_too_but_not_a_new_voice(self):
        for voice, heard in (("", False), ("local:other", True)):
            with self.subTest(voice), patch.object(batch_voice, "ROOT", self.home):
                TE.Marks.setUp(self); b, f, _ = self.made(); (b.root / "films/ig-01.mp4").write_bytes(b"old")
                with patch.object(batch_voice, "ROOT", self.home): batch_voice.revoice("t1", voice, note="funnier")
                was = core.read(b.dir / "state.json")["films"]["ig-01"]["was"]; self.assertEqual((was["retold"], was["heard"]), (True, heard))

    def test_what_carries_the_film_reaches_its_writer_and_a_script_without_it_goes_back_once(self):
        stand = Stand(); stand.forget = 9; _, f, _, _, _, stand = self.anew([1, 1, 1], words=True, stand=stand)
        self.assertEqual((len(stand.told("heart")), len(stand.told("heart check"))), (1, 1), "named once, asked once"); first, second = stand.told("script")[:2]
        self.assertIn("the log grows until it touches the sky", first); self.assertIn("he lifts a small log", first); self.assertIn("lost what carries this film", second); self.assertIn("nobody sees it grow", second)
        self.assertIn("THE PERSON THIS FILM IS FOR WANTS: funnier", stand.told("heart check")[0])

    def test_a_reader_who_does_not_answer_costs_nothing(self):
        for dead in (("heart",), ("heart check",)):
            TE.Marks.setUp(self); stand = Stand(); stand.dead = dead; _, f, out, *_ = self.anew([1, 1, 1], words=True, stand=stand); self.assertEqual((f["state"], out.read_bytes()), ("done", b"drawn"))

    def test_it_stands_in_the_list_and_in_the_redraw_and_a_first_script_needs_none_of_it(self):
        stand = Stand(); film = dict(slot="ig-01", idea=dict(title="x"), beats=[dict(show="He lifts a log", say="Look")]); b = NS(jobs=stand, note=lambda *a, **k: None)
        self.assertIn("Never take it out", G.keep(b, film)); G.keep(b, film); self.assertEqual(len(stand.told("heart")), 1); self.assertEqual(G.keep(b, dict(slot="ig-02", idea={}, beats=[])), "")
        TB.machine(self); stand = Stand(); stand.bad_films = {"ig-01"}; b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; b.go()
        self.assertNotIn("WHAT CARRIES THIS FILM", stand.told("script")[0]); self.assertTrue(stand.told("one list")); self.assertTrue(all("WHAT CARRIES THIS FILM" in x for x in stand.told("one list")))


if __name__ == "__main__":
    unittest.main()
