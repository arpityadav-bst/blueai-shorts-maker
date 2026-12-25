"""How fast a batch is: what a film cost, the wait for the 5 hour limit, scripts read as they come, several films drawn in one job, and a stop after the first drawing."""
import json, sys, tempfile, threading, unittest
sys.dont_write_bytecode = True
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import test_batch as TB, test_shots as TS
from test_batch import machine
import batch, batch_draw as D, batch_jobs as J, batch_pace as P, core

HOURS = "You've hit your 5-hour limit \u00b7 resets 9:50pm (Asia/Kolkata)"
INDIA = timezone(timedelta(hours=5, minutes=30))
row = lambda role, film, out, sec=60, when="2026-12-25T10:00:00", model="opus": dict(when=when, role=role, film=film, model=model, seconds=sec, tokens_out=out, tokens_in=0)


class Costs(unittest.TestCase):
    FILMS = {"ig-01": dict(group="g"), "ig-02": dict(group="g"), "ig-03": dict(group="h")}

    def test_shared_jobs_are_shared_out_and_thrown_work_stands_alone(self):
        jobs = [row("ideas", "g", 100), row("script", "ig-01", 50), row("shots", "ig-01", 400), row("script", "ig-01", 60), row("shots", "ig-01,ig-02", 300), row("viewer", "ig-01", 40, model="sonnet"), row("titles", "all", 90)]
        got = P.costs(jobs, self.FILMS); one, two = got["ig-01"], got["ig-02"]
        self.assertEqual((one["tokens"], one["drawn"], one["thrown"], one["writer"]), (50 + 50 + 400 + 60 + 150 + 40 + 30, 150 + 40, 460, 740))
        self.assertEqual((two["tokens"], two["drawn"], two["thrown"]), (50 + 150 + 30, 150, 0)); self.assertAlmostEqual(sum(c["tokens"] for c in got.values()), sum(j["tokens_out"] for j in jobs))

    def test_what_an_order_needs_leaves_tests_out_and_counts_a_copied_row_once(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            for name, more, out in (("real", {}, 1000), ("trial", dict(purpose="test"), 9000), ("copy", dict(purpose="test"), 1000)):
                r = home / "runs" / name; (r / "batch").mkdir(parents=True); (r / "films").mkdir(); (r / "films/ig-01.mp4").write_bytes(b"x")
                for file, what in (("brief.json", dict(brand="B")), ("batch.json", more), ("batch/state.json", dict(films={"ig-01": dict(state="done"), "ig-02": dict(state="short")}))): (r / file).write_text(json.dumps(what), encoding="utf-8")
                (r / "batch/jobs.jsonl").write_text(json.dumps(row("shots", "ig-01", out)) + "\n{cut off", encoding="utf-8")
            said = P.estimate(home, "B", 10); self.assertIn("10 films: about 10,000 tokens written and 10 job minutes", said); self.assertIn("five hours is 10,000", said)
            self.assertEqual((P.estimate(home, "other", 10), P.estimate(home, "B", 0)), ("", ""))


class Limits(unittest.TestCase):
    def test_only_the_five_hour_limit_with_an_hour_waits(self):
        now = datetime(2026, 12, 25, 21, 4, tzinfo=INDIA)
        self.assertEqual(P.reset(HOURS, now), datetime(2026, 12, 25, 21, 50, tzinfo=INDIA)); self.assertEqual(P.reset("5-hour limit, resets 1am", now.replace(hour=22)).hour, 1)
        self.assertEqual(P.reset(HOURS, now.replace(minute=52)), now.replace(minute=52), "just past: go on now"); self.assertIsNone(P.reset(HOURS, now.replace(hour=11)), "more than six hours")
        for said in ("You've hit your weekly limit \u00b7 resets 9:50pm", "You've hit your 5-hour limit", "Credit balance is too low", "rate limit, resets 9pm"): self.assertIsNone(P.reset(said, now), said)

    def test_each_limit_has_its_kind(self):
        for said, kind in ((HOURS, "hours"), ("You've hit your weekly limit \u00b7 resets 9:50pm", "plan"), ("quota exceeded", "plan"), ("5-hour limit reached", "plan"), ("5-hour limit reached, resets 9pm", "hours"), ("Not logged in, use /login", "sign")): self.assertEqual(J.trouble(said).kind, kind, said)

    def asleep(self, kind="hours", on=True, stop=False):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); root = Path(d.name); t = [datetime(2026, 12, 25, 21, 4, tzinfo=INDIA)]; naps = []
        def nap(s):
            naps.append(s); t[0] += timedelta(minutes=5)
            if stop: (root / "stop").write_text("")
        b = NS(dir=root, root=root, s={}, stop="x", paused=True, limited=J.Limit("The plan's usage limit was reached (" + HOURS + ")", kind), build=dict(wait_on_limit=on), save=lambda: None, note=lambda *a, **k: None, seen={1: 2}, woke_at=-1)
        return b, naps, lambda: P.sleeps(b, nap, lambda: t[0]), root

    def test_it_sleeps_once_and_goes_on(self):
        b, naps, sleeps, root = self.asleep()
        with patch("sys.stderr"): self.assertTrue(sleeps())
        self.assertEqual((len(naps), b.stop, b.paused, b.seen), (10, "", False, {})); self.assertNotIn("waits_until", b.s)
        b.paused, b.limited = True, J.Limit(HOURS, "hours"); self.assertFalse(sleeps(), "it woke and not one job was done since: it ends as today")
        (root / "jobs.jsonl").write_text("{}\n", encoding="utf-8"); b.woke_at = 0; self.assertFalse(P.reset(HOURS, datetime(2026, 12, 25, 12, 0, tzinfo=INDIA)))

    def test_a_stop_file_ends_the_sleep_and_other_kinds_never_sleep(self):
        b, naps, sleeps, _ = self.asleep(stop=True)
        with patch("sys.stderr"): self.assertFalse(sleeps())
        self.assertEqual((len(naps), b.paused), (1, True))
        for kind in ("plan", "money", "sign", "jobs", "away", "unread"): b, naps, sleeps, _ = self.asleep(kind); self.assertFalse(sleeps(), kind); self.assertEqual(naps, [])
        self.assertFalse(self.asleep(on=False)[2]())


class Fixed(unittest.TestCase):
    def test_long_passages_stand_in_a_file_and_the_message_points_there(self):
        with tempfile.TemporaryDirectory() as d:
            jobs = J.Jobs(Path(d) / "jobs.jsonl"); told = []
            jobs.call = lambda *a, **k: told.append((a, k)) or dict(result="ok", session_id="s", usage={})
            for resume in (None, "s"): jobs.run("script", "ig-01", "Do this. RULES TEXT Now." if not resume else "Again.", fixed={"THE RULES": "RULES TEXT"}, resume=resume, folder=d)
            pages = [Path(k["page"]).read_text(encoding="utf-8") for _, k in told]; self.assertEqual(pages[0], pages[1]); self.assertIn("RULES TEXT", pages[0]); self.assertIn(J.SYSTEM, pages[0])
            self.assertNotIn("RULES TEXT", told[0][0][2]); self.assertIn('"THE RULES"', told[0][0][2]); self.assertEqual(told[1][0][2], "Again.")
            self.assertEqual(len((Path(d) / "starts.jsonl").read_text(encoding="utf-8").splitlines()), 2)
            jobs.run("viewer", "ig-01", "x", folder=d); self.assertNotIn("page", told[2][1])


class Several(TS.Shooter):
    """Its writer answers for every film the job names; `drops` is one it forgets, `dies` a job that fails."""
    def __init__(self, drops="", dies=False, wrong=0): super().__init__(wrong=wrong); self.drops, self.dies, self.shared, self.sessions = drops, dies, [], []

    def run(self, role, film, prompt, **how):
        if role.startswith("shots"): self.sessions.append((role, film, how.get("resume")))
        if role == "shots" and "," in film:
            self.calls.append(role); self.shared.append((film, prompt))
            if self.dies: raise J.Fault("The reader failed: no")
            return json.dumps(dict(films={k: TS.SHOTS for k in film.split(",") if k != self.drops})), "shared"
        return super().run(role, film, prompt, **how)


class Drawing(unittest.TestCase):
    setUp, ready, timed = TB.BatchTest.setUp, TS.PlayedTest.ready, TS.PlayedTest.timed

    def go(self, stand, board=True, only=("ig-01", "ig-02"), **build):
        path = self.home / "runs/t1/batch.json"; cfg = dict(art_style="plain 3D, the user's words"); until = build.pop("until", None)
        path.write_text(json.dumps(dict(cfg, build=build, **({"until": until} if until else {}))), encoding="utf-8")
        b = batch.Batch("t1", lanes=2, jobs=stand, only=list(only)); stand.films = lambda: b.mine
        if board and not (b.stages / b.cards["ig-01"]["name"]).is_dir(): self.ready(b)
        return b, b.go()

    def test_films_of_one_setting_are_drawn_in_one_job_and_go_on_alone(self):
        machine(self); self.timed(); stand = Several(); b, out = self.go(stand, batch_draw=3)
        self.assertEqual((out["state"], out["made"], stand.calls.count("shots"), len(stand.shared)), ("DONE", 2, 1, 1)); self.assertIn("NOT ONE FILM BUT 2", stand.shared[0][1])
        self.assertTrue(all(b.folder(f).joinpath("desk/shots.json").is_file() for f in b.mine)); self.assertFalse([x for x in stand.sessions if x[2] == "shared"], "no film goes on in the shared session")

    def test_one_left_out_or_a_job_that_fails_is_drawn_alone(self):
        for stand, alone in ((Several(drops="ig-02"), 1), (Several(dies=True), 2)):
            self.doCleanups(); self.setUp(); machine(self); self.timed(); b, out = self.go(stand, batch_draw=2)
            self.assertEqual((out["made"], stand.calls.count("shots")), (2, 1 + alone)); self.assertEqual({f["tries"] for f in b.mine}, {1}, "no film lost its idea"); self.assertIn("drawn alone", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))

    def test_scripts_go_to_their_readers_as_they_come(self):
        machine(self); self.timed(); stand = Several(); stand.bad_scripts = ["ig-02"]
        with patch.object(P, "EAGER", 1): b, out = self.go(stand, eager_read=True)
        self.assertEqual((out["state"], out["made"]), ("DONE", 2)); self.assertEqual(stand.calls.count("script"), 3, "the one its readers stumbled over was written once more")

    def test_a_batch_that_ends_after_the_first_drawing(self):
        machine(self); self.timed(); drawn = []; p = patch.object(batch.F, "film", lambda folder, key, frames, video: drawn.append(video.name) or video); p.start(); self.addCleanup(p.stop)
        stand = Several(); b, out = self.go(stand, until="drawn", batch_draw=3)
        self.assertEqual((out["state"], drawn, {f["state"] for f in b.mine}), ("DRAWN", ["first-drawing.mp4"] * 2, {"drawn"})); self.assertFalse({"shots look", "stranger answers film", "viewer looks again", "titles"} & set(stand.calls)); self.assertFalse((b.root / "films/report.md").is_file())
        before = stand.calls.count("shots"); b, out = self.go(stand, batch_draw=3); self.assertEqual((out["made"], stand.calls.count("shots")), (2, before), "each goes on from its own list")

    def test_a_fault_in_a_first_drawing_costs_nothing_else(self):
        machine(self); self.timed(); p = patch.object(batch.F, "film", lambda *a: (_ for _ in ()).throw(J.Fault("The render fell over"))); p.start(); self.addCleanup(p.stop)
        stand = Several(); b, out = self.go(stand, until="drawn"); self.assertEqual({(f["state"], f["tries"]) for f in b.mine}, {("build", 1)}); self.assertIn("not drawn", str(out["films"]))

    def test_it_refuses_a_setting_without_a_board(self):
        machine(self); stand = Several(); b, out = self.go(stand, board=False, until="drawn"); self.assertEqual(out["state"], "STOPPED"); self.assertIn("a setting without a board", out["fault"]); self.assertEqual(stand.calls, [])

    def test_every_switch_of_new_orders_at_once(self):
        machine(self); self.timed(); usual = core.read(core.NEW_RUNS); usual["readers"] = []
        with patch.object(P, "EAGER", 1): b, out = self.go(Several(), **dict(usual, upstream=False, eyes=False, route=False, short_check=False, eager_read=True, wait_on_limit=True, batch_draw=3))
        self.assertEqual((out["state"], out["made"]), ("DONE", 2))


class Pauses(unittest.TestCase):
    setUp = TB.BatchTest.setUp

    def test_a_limit_at_the_titles_is_a_pause_and_they_are_read_later(self):
        machine(self)
        class Full(TB.Stand):
            def ask(self, role, film, prompt, need, **how):
                if role == "titles reader" and not getattr(self, "over", False): raise J.Limit("The plan's usage limit was reached (" + HOURS + ")", "hours")
                return super().ask(role, film, prompt, need, **how)
        stand = Full(); b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.mine; out = b.go()
        self.assertEqual((out["state"], out["made"]), ("PAUSED", 3)); self.assertFalse([f for f in b.mine if f.get("post")])
        stand.over = True; b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.mine; out = b.go(); self.assertEqual(out["state"], "DONE"); self.assertTrue(all(f.get("post") for f in b.mine) and stand.read_posts)

    def test_feeling_marks_are_counted_as_money_and_the_usual_limit_holds_for_films_side_by_side(self):
        beats = [dict(say="Look at this", feel="surprise", act="[gasps] Look at this")]; voice = "fal:eleven-v3:Chris"
        self.assertGreater(batch.F.price(beats, voice), len("Look at this") / 1000 * batch.F.VOICE_USD_PER_1000); self.assertEqual(batch.F.price(beats, "am_puck"), 0)
        b = NS(cfg=dict(voice=voice), total=2, dir="x", spent=lambda: .6, money=lambda: batch.Batch.money(b)); self.assertEqual(b.money(), (1.0, False)); from batch_paint import HELD, reserve
        self.addCleanup(HELD.pop, "x", None); reserve(b, .3)
        with self.assertRaises(J.Limit) as bad: reserve(b, .3)
        self.assertEqual(bad.exception.kind, "money")

    def test_a_job_that_left_no_answer_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            for name, rows in (("starts", [row("shots", "ig-01", 0), row("shots", "ig-02", 0)]), ("jobs", [row("shots", "ig-01", 5), row("shots", "ig-02", 5, when="2026-12-23T10:00:00")])): (Path(d) / f"{name}.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
            self.assertEqual(P.cut(NS(dir=Path(d))), ["- 1 times shots for ig-02"])


class Private(unittest.TestCase):
    def test_the_owners_words_to_the_session_reach_the_order_and_no_writer(self):
        users = [p.name for d in ("scripts", "adapters") for p in (Path(core.__file__).resolve().parents[1] / d).glob("*.py") if "for-the-session" in p.read_text(encoding="utf-8")]
        self.assertEqual(users, ["order.py"])


if __name__ == "__main__":
    unittest.main()
