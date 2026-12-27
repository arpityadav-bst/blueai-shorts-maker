"""Holes that two blind readers found on 25 Dec 2026, each closed and held closed here. No provider, no render."""
import json, subprocess, sys, threading, time, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch, batch_film as F, batch_jobs as J, batch_judge as V, batch_report, batch_round as R, batch_view as W, core, order, scout, support, trial
from test_round import BEATS, KEY, Desk, marks


class Loopholes(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory(); self.addCleanup(t.cleanup); self.home = Path(t.name)
        self.film = dict(slot="a", tries=1, title="T", key=KEY, idea=dict(turn="he dares"), beats=BEATS)

    def test_of_two_the_one_who_got_it_is_believed(self):
        b = Desk(self.home, {"one list": dict(causes=[])}); one = lambda good: dict(marks=marks(good), stopped=False, sent=True)
        share, found, _ = R.verdict(b, self.film, [one(0), one(4)], .7, "film")
        self.assertEqual(share, 1); self.assertFalse(V.broken(found))
        self.assertTrue(V.broken(R.verdict(b, self.film, [one(0), one(1)], .7, "film")[1]), "two who are lost are two")

    def test_a_worse_mending_does_not_win_because_fewer_people_watched_it(self):
        old = dict(video="1.film", found=[], sent=True, viewers=3); new = dict(video="2.film", found=["Picture fault at 1 s: a", "Picture fault at 2 s: b"], sent=False, viewers=1)
        for v in (old, new): (self.home / v["video"]).write_bytes(b"x")
        b = NS(folder=lambda film: self.home, jobs=None, note=lambda *a, **k: None, save=lambda: None); asked = []
        def look(batch, film, a, z): asked.append((a["video"], z["video"])); return a
        with patch.object(V, "side_by_side", look):
            self.assertIs(V.chosen(b, dict(seen=[old, new])), old); self.assertEqual(asked, [("1.film", "2.film")])
            self.assertIs(V.chosen(b, dict(seen=[dict(old, found=["Never allowed, x: y"]), new])), new, "a broken one never comes back")
            good = dict(new, found=[], sent=True); self.assertIs(V.chosen(b, dict(seen=[old, good])), good, "nothing left to say: no comparing needed")
        self.assertEqual(len(asked), 1); (self.home / "3.film").write_bytes(b"x")
        with patch.object(V, "side_by_side", lambda batch, film, a, z: a), patch("batch_ask.still", lambda *a, **k: ([], True)):  # the first drawing was looked at for what broke the newest, and does not hold it
            self.assertIs(V.chosen(b, dict(seen=[dict(old, found=["The viewer: x"]), new, dict(new, video="3.film")]))["video"], "1.film", "the first version is never out of the race")
            self.assertEqual(V.chosen(b, dict(seen=[dict(old, found=["The viewer: x"]), new, dict(new, video="3.film", found=["Never allowed, x: y"])]))["video"], "1.film", "also when the newest one is broken")

    def test_a_version_that_lost_side_by_side_does_not_come_back(self):
        rows = [dict(video=f"{n}.film", found=["The viewer: x"], sent=True, viewers=3 if n == 1 else 1) for n in (1, 2, 3)]; film = dict(seen=rows[:2]); asked = []
        for v in rows: (self.home / v["video"]).write_bytes(b"x")
        def look(batch, film, a, z): asked.append((a["video"], z["video"])); return z
        with patch.object(V, "side_by_side", look):
            b = NS(folder=lambda film: self.home); V.chosen(b, film); film["seen"] = rows; V.chosen(b, film)
        self.assertEqual(asked, [("1.film", "2.film"), ("2.film", "3.film")], "on 25 Dec 2026 a film went back to the version that had lost 3 to 0")

    def test_a_script_nobody_could_picture_is_asked_for_again(self):
        got = iter([dict(KEY, camera=dict(a="x", b="y")), KEY]); asked = []
        jobs = NS(every=lambda role, rows, prompt, **how: asked.append(role) or {"a": next(got)})
        film = dict(self.film, key=None, idea=dict(subject="s")); W.keys(NS(jobs=jobs), [film], True)
        self.assertEqual((len(asked), film["key"]["camera"]), (2, ["x", "y"])); self.assertFalse(W.seeable(dict(film, key=dict(KEY, camera=["x"]))))

    def test_a_mended_script_nobody_read_costs_only_itself(self):
        """25 Dec: it paused the whole batch before."""
        ask = lambda role, *a, **k: (_ for _ in ()).throw(J.Fault("silent"))
        jobs = NS(every=lambda role, rows, *a, **k: {r["id"]: dict(unsupported="no", banned="no") for r in rows}, run=ask, ask=ask)
        me = NS(jobs=jobs, lanes=2, brief=dict(brand="B", facts={}), lang="en", build=dict(readers=[]), up=None)
        out = W.scripts(me, [dict(self.film, slot="a", fixes=1, broken=[W.C.LOST + ": x"]), dict(self.film, slot="b", fixes=0)])
        self.assertTrue(V.broken(out["a"]["found"])); self.assertEqual(out["b"]["found"], [V.UNREAD])

    def test_a_reader_that_hangs_is_one_fault_and_not_the_end(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("claude", 5)), self.assertRaisesRegex(J.Fault, "no answer"):
            J.Jobs(self.home / "j.jsonl").call(str(self.home), "m", "p", "s")

    def test_never_more_than_fourteen_readers_at_once(self):
        now, most, lock = [0], [0], threading.Lock(); jobs = J.Jobs(self.home / "j.jsonl")
        def call(*a, **k):
            with lock: now[0] += 1; most[0] = max(most[0], now[0])
            time.sleep(.01)
            with lock: now[0] -= 1
            return dict(result="x", session_id="s")
        jobs.call = call; many = [threading.Thread(target=jobs.run, args=("stranger", "a", "p"), kwargs=dict(kind="reader")) for _ in range(40)]
        for t in many: t.start()
        for t in many: t.join()
        self.assertLessEqual(most[0], 14); self.assertGreater(most[0], 1)

    def test_a_viewer_names_the_kind_without_being_told(self):
        said = []; me = NS(brief=dict(kind_words=["resort", "hotel"]), jobs=NS(ask=lambda *a, **k: said.append(a) or dict(same="yes")))
        self.assertNotIn("resort", J.look_again(["clip-1.jpg"], []))
        self.assertTrue(W.same_kind(me, "a hill resort") and not W.same_kind(me, "nothing") and not said); self.assertTrue(W.same_kind(NS(brief=me.brief, jobs=NS(ask=lambda *a, **k: dict(same="no"))), "not a resort, a school") is False); self.assertTrue(W.same_kind(me, "a mountain lodge") and said)

    def test_a_thing_met_in_films_is_told_beside_the_lists_own(self):
        b = Desk(self.home); (self.home / "references").mkdir(); (self.home / "references/stumbles.json").write_text(json.dumps(dict(film=[f"Own {i}." for i in range(12)], script=[])), encoding="utf-8")
        with patch.object(J, "HOME", self.home):
            for slot in "ab": R.learn(b, dict(self.film, slot=slot), ["New thing"], "film")
            got = R.habits(b, "film"); self.assertEqual(len(got), 8); self.assertTrue(any("New thing" in x for x in got))
            R.learn(b, self.film, ["Own 3"], "film"); self.assertEqual(sum("Own 3" in x for x in R.habits(b, "film", 99, 1)), 1, "one mistake, one line")

    def test_a_film_drawn_longer_is_looked_at_to_its_end(self):
        at = R.moments(BEATS, 14 * F.FPS); self.assertGreater(max(at), 12 * F.FPS); self.assertLess(max(at), 14 * F.FPS)

    def test_a_borrowed_scout_brings_no_yes_to_money(self):
        src = self.home / "runs/old"; src.mkdir(parents=True); new = self.home / "runs/new"; new.mkdir()
        from datetime import datetime
        for name, what in (("fresh.json", {}), ("request.json", dict(brand="B", research_started=datetime.now().astimezone().isoformat())), ("batch.json", dict(voice="fal:x", voice_yes="this one", way="clips", cost_yes="yes 5", spend_limit_usd=5, until="scripts", purpose="test", purpose_lifted="ok", build=dict(life=1)))):
            (src / name).write_text(json.dumps(what), encoding="utf-8")
        with patch.object(core, "HOME", self.home): order.borrow(dict(scout_from="old", formats_from="fresh", brand="B"), new)
        late = self.home / "runs/late"; late.mkdir(parents=True); (late / "batch.json").write_text('{"build": {"life": 1}}', encoding="utf-8")
        with patch.object(core, "HOME", self.home): order.borrow(dict(scout_from="old", formats_from="fresh", brand="B"), late)
        self.assertEqual(json.loads((late / "batch.json").read_text(encoding="utf-8")), dict(json.loads((new / "batch.json").read_text(encoding="utf-8")), build=dict(life=1)), "a scout borrowed after the run began still brings the look and the voice")
        self.assertEqual(json.loads((new / "batch.json").read_text(encoding="utf-8")), dict(voice="fal:x", voice_yes="this one", way="clips"), "the look is taken over whole, so its cost is asked for again")

    def test_a_format_without_one_whole_story_gets_no_film(self):
        got = dict(platforms=dict(instagram=[dict(format="A", source="fresh", ideas=[]), dict(format="B", source="fresh", ideas=[1])]))
        self.assertEqual([trial.hollow(got, "instagram", "fresh", c) for c in "ABC"], [True, False, False]); self.assertFalse(trial.hollow(None, "instagram", "fresh", "A"))

    def test_the_breakout_hunt_is_really_made(self):
        row = support.breakout_row(); scout.breakout(row)
        with self.assertRaisesRegex(ValueError, "six different hits"): scout.breakout(dict(row, seen=[dict(x, url=row["seen"][0]["url"]) for x in row["seen"]]))
        with self.assertRaisesRegex(ValueError, "tried"): scout.breakout({k: v for k, v in dict(row, status="inaccessible").items() if k != "queries"})

    def test_a_bought_voice_without_an_agreed_amount_still_has_an_end(self):
        me = NS(cfg=dict(voice="fal:x"), total=1, dir=self.home, lang="en", spent=lambda: .1); me.money = lambda: batch.Batch.money(me); batch.Batch.afford(me, [dict(say="short")])
        with self.assertRaises(J.Limit): batch.Batch.afford(NS(**{**vars(me), "spent": lambda: .6}), [dict(say="short")])

    def test_a_list_that_could_not_be_refreshed_is_said(self):
        import batch_past
        with patch.object(batch_past.paths, "REGISTRY", self.home / "x", create=True), patch.object(batch_past, "team", lambda brand: []):
            said = batch_report.team_list(NS(brief=dict(brand="B"), s=dict(list_not_fresh="no network"))); self.assertIn("no network", said)
            self.assertNotIn("brought up to date", batch_report.team_list(NS(brief=dict(brand="B"), s={})))


if __name__ == "__main__":
    unittest.main()
