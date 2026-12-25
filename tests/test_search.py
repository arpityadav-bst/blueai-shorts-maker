"""The search is honest: every hunt speaks, numbers are numbers, one clip and a past date are marked, and three pickers may disagree."""
import test_order as T
from support import *
import batch_digest, batch_jobs, batch_past, choices_auto, scout_marks as H, selection, trial, wishes

OLD = "2026-12-20T10:00:00+05:30"


class Search(Base):
    def setUp(self):
        super().setUp(); p = patch.object(order, "REQUIRED", True); p.start(); self.addCleanup(p.stop); self.home = self.d.parents[1]
        p = patch.object(batch_past, "fresh", lambda: None); p.start(); self.addCleanup(p.stop)

    advise, ask, brief, scout, seen, yes = T.Order.advise, T.Order.ask, T.Order.brief, T.Order.scout, T.Order.seen, T.Order.yes

    def ready(self, codes="ABC", films=6, formats=2):
        self.ask(brand="B", said="s", videos=dict(instagram=films), market="m", look="l", product="p", formats_from="fresh", formats=formats, decide="you decide", decide_covers=["all"]); self.brief("job", "B"); self.scout("job", "instagram", codes)
        return self.home / "runs/job/fresh.json"

    def edit(self, path, change):
        doc = read(path); change(doc); put(path, doc); return core.Run("job")

    def begun(self, when):
        path = self.home / "runs/job/request.json"; req = read(path); req["research_started"] = when; put(path, req)

    def test_every_hunt_that_gave_nothing_is_named_in_one_answer(self):
        path = self.ready()
        run = self.edit(path, lambda d: [r.pop("none_because", None) for r in d["coverage"]["instagram"].values()])
        with self.assertRaises(ValueError) as stop: scout.collect(run)
        for hunt in ("indirect", "adjacent", "wildcard", "breakout"): self.assertIn(hunt, str(stop.exception))
        self.assertNotIn("direct,", str(stop.exception).replace("indirect,", ""))

    def test_a_scout_from_before_keeps_its_seal_whatever_is_added(self):
        path = self.ready(); self.begun(OLD); now = datetime.now().astimezone()
        run = self.edit(path, lambda d: [r.pop("none_because", None) for r in d["coverage"]["instagram"].values()])
        self.assertFalse(H.begun(run)); was = digest(scout.collect(run))
        def more(d):
            for r in d["coverage"]["instagram"].values(): r["none_because"] = "later"
            for f in d["formats"]["instagram"].values():
                for e in f["examples"]: e.update(likes=5, shares="not readable")
        scout.collect.cache_clear(); self.assertEqual(digest(scout.collect(self.edit(path, more))), was)

    def test_numbers_are_numbers_or_said_to_be_unreadable(self):
        path = self.ready()
        def some(d): d["formats"]["instagram"]["A"]["examples"][0].update(likes=1000, shares=500, comments=9, followers=100); d["formats"]["instagram"]["A"]["examples"][1].update(likes="not readable")
        run = self.edit(path, some); seen = scout.collect(run)["instagram"]["fresh"]["formats"]["A"]["examples"]
        self.assertEqual((seen[0]["likes"], seen[1]["likes"], H.odds(seen[0])), (1000, "not readable", dict(shares_for_each_like=.5, likes_for_each_follower=10.0)))
        self.advise("job"); told = " ".join(scout.recommend(core.Run("job"))["notes"]); self.assertIn("mA2 (likes, shares, comments, followers)", told); self.assertNotIn("mA1", told); self.assertIn("Nobody may call it a small account", told)
        scout.collect.cache_clear()
        with self.assertRaisesRegex(ValueError, '"likes" is a number'): scout.collect(self.edit(path, lambda d: d["formats"]["instagram"]["A"]["examples"][0].update(likes="1.4M")))

    def test_one_clip_only_is_marked_and_nudged(self):
        path = self.ready(); self.edit(path, lambda d: d["formats"]["instagram"]["A"]["examples"].pop()); self.advise("job")
        told = scout.recommend(core.Run("job"))["notes"]; one = [x for x in told if "one clip only" in x]
        self.assertEqual(len(one), 1); self.assertIn("look for a second clip", one[0]); self.assertIn("Format A", one[0])

    def test_a_format_whose_date_has_passed_is_named_last_until_films_stand_on_it(self):
        self.ready(); self.advise("job"); path = self.home / "runs/job/recommendations.json"; rec = read(path)
        rec["platforms"]["instagram"]["fresh"]["A"]["rides_on"] = dict(what="Christmas", until="2026-12-01"); put(path, rec); run = core.Run("job")
        got = scout.recommend(run); self.assertEqual([r["format"] for r in got["platforms"]["instagram"]["fresh"]], ["B", "C", "A"]); self.assertTrue(any("That date has passed" in x and "named last" in x for x in got["notes"]))
        put(run.root / "binding.json", {}); scout.recommend.cache_clear(); self.assertEqual([r["format"] for r in scout.recommend(core.Run("job"))["platforms"]["instagram"]["fresh"]][0], "A")
        odd = dict(rides_on=dict(what="x", until="26 Dec 2026")); self.assertIsNone(H.passed(odd)); self.assertIn("cannot be read", H.marks([], odd)["rides_on"])
        self.assertTrue(H.passed({}, dict(rides_on=dict(what="x", until="2026-12-01")))); self.assertEqual(H.clips_watched([dict(url=u, creator="not noted") for u in "ab"], lambda i: True, str), (2, 2))

    def test_as_many_formats_as_wanted_is_said_and_the_shelf_is_in_the_plan(self):
        rows = dict(instagram=dict(fresh=[1, 2, 3], reference=[1])); self.assertIn("3 recommended, 3 wanted", H.nothing_to_drop(rows, dict(instagram=3))); self.assertEqual(H.nothing_to_drop(rows, dict(instagram=2, youtube=2)), "")
        have = dict(ready=[dict(name="Papa's world", platform="instagram", days=2, own=True), dict(name="Shipped", platform="instagram", days=2)], before=[], results=None, others=[], scenes=False, new=False)
        o = dict(brand="B", videos=dict(instagram=6), formats=3, formats_from="fresh", market="India, Hinglish", product="p", references=[], stop="films")
        told = " ".join(wishes.lines(o, have, dict(instagram=["fresh"] * 6))); self.assertIn("Already watched and strong for B: Papa's world.", told); self.assertNotIn("Shipped", told)
        asked = next(q for q in wishes.questions(dict(o, formats_from=None), have) if q["field"] == "formats_from"); self.assertEqual(asked["options"][0]["value"], "known+fresh")

    def test_three_pickers(self):
        full = [dict(id=f"f{n}", rank=n) for n in (1, 2, 3, 4)]; say = lambda *o: dict(order=list(o), who=o[0])
        final, equal, near = trial.together([say("f3", "f1", "f2", "f4"), say("f3", "f2", "f1", "f4"), say("f1", "f2", "f3", "f4")], full)
        self.assertEqual((final, equal, near["who"]), (["f3", "f1", "f2", "f4"], [], "f3"))
        final, equal, near = trial.together([say("f3", "f1"), say("f2", "f3"), say("f1", "f3")], full); self.assertEqual((final[:3], equal), (["f1", "f2", "f3"], ["f1", "f2", "f3"])); self.assertEqual(final[3], "f4")
        self.assertEqual(trial.together([say("f4", "zz")], full)[0], ["f4", "f1", "f2", "f3"]); self.assertEqual(trial.together([dict(order=None)], full)[0][0], "f1")
        final, equal, near = trial.together([dict(order=[]), say("f3", "f2"), dict(order=[{"id": "f1"}]), say("f3", "f1")], full); self.assertEqual((final[0], equal), ("f3", []), "an empty answer is no vote")

    def desk(self, orders, asked, reminds="nothing", mark="first"):
        import batch_story; fact = next(iter(self.b["facts"])); turn = iter(orders)
        class Desk:
            def ask(self, role, who, prompt, need, **how):
                asked.append((role, prompt))
                if role == "ideas": return dict(ideas=[dict(id="1", title=f"Story {who[-1]} {mark}", subject="s", fact=fact, turn="t", **{k: "two words" for k in batch_story.FORM if k not in ("subject", "turn", "fact")})])
                if role == "meaning": return dict(reminds=reminds, unkind="yes")
                got = next(turn)
                if got is None: raise batch_jobs.Fault("no answer")
                return dict(ideas={}, formats={f"f{n}": dict(best="", why=f"why {n}", against=f"against {n}") for n in (1, 2, 3)}, order=got)
        return Desk()

    def test_the_whole_trial_with_three_pickers_a_strange_meaning_and_a_second_start(self):
        import batch
        self.ready(); self.advise("job"); (self.home / "runs/job/trial.json").unlink(); (self.home / "references").mkdir(exist_ok=True); (self.home / "references/taste.md").write_text("Warm.", encoding="utf-8")
        put(self.home / "runs/job/batch.json", dict(build=dict(readers=["pickers3", "meaning"]))); run = core.Run("job"); asked = []
        with patch.object(core, "HOME", self.home), patch.object(batch, "HOME", self.home):
            got = trial.trial(run, self.desk([["f3"], ["f2"], ["f1"]], asked, "a cruel meme"))
            self.assertEqual([r.get("about_equal") for r in got["platforms"]["instagram"]], [True] * 3); self.assertEqual([a[0] for a in asked].count("picker"), 3); self.assertEqual(got["formats_from_each_hunt"], dict(instagram=dict(direct=3)))
            self.assertTrue(all("a cruel meme (unkind" in p for r, p in asked if r == "picker")); first = {i["title"] for r in core.read(run.root / "trial.json")["platforms"]["instagram"] for i in r["ideas"]}
            asked.clear(); got = trial.trial(run, self.desk([["f3"], None, ["f3"]], asked, mark="second")); self.assertEqual(got["platforms"]["instagram"][0]["format"], "C"); self.assertEqual(len(got["readers_lost"]), 1)
            self.assertTrue(all(t in next(p for r, p in asked if r == "picker") for t in first), "the ideas of the first trial stay in the pool"); self.assertTrue(first < {i["title"] for r in core.read(run.root / "trial.json")["platforms"]["instagram"] for i in r["ideas"]})

    def test_a_format_left_out_gets_its_true_reason_and_a_film_departs_from_the_trial(self):
        self.ready(formats=1); self.advise("job"); path = self.home / "runs/job/trial.json"; doc = read(path); rows = doc["platforms"]["instagram"]
        for r in rows: r.update(name="Format " + r["format"], against="too slow" if r["format"] == "A" else "")
        doc["platforms"]["instagram"] = [next(r for r in rows if r["format"] == c) for c in "CAB"]; put(path, doc)
        run = core.Run("job"); advice = dict(scout.recommend(run), strong_formats=dict(instagram=dict(a=dict(name="Format A"), b=dict(name="Format B"), z=dict(name="Never seen"))))
        choices_auto.write(run, digest(scout.collect(run)), advice); left = read(run.root / "choices.json")["passed_over"]["instagram"]
        self.assertNotIn("Format C", left)
        self.assertIn("too slow", left["Format A"]); self.assertIn("Its best story was", left["Format B"]); self.assertIn("Not tried", left["Never seen"])
        slots = read(run.root / "choices.json")["slots"]; self.assertEqual({r["fresh"] for r in slots.values()}, {"C"}); self.assertFalse(any("departure" in r for r in slots.values()))

    def test_binding_departs_from_the_order_of_the_trial(self):
        self.ready(formats=2); self.advise("job"); path = self.home / "runs/job/trial.json"; doc = read(path)
        doc["platforms"]["instagram"] = [next(r for r in doc["platforms"]["instagram"] if r["format"] == c) for c in "CAB"]; put(path, doc)
        run = core.Run("job"); choices_auto.write(run, digest(scout.collect(run)), scout.recommend(run)); put(run.root / "choices.json", dict(read(run.root / "choices.json"), slots={k: dict(r, by="delegated") for k, r in read(run.root / "choices.json")["slots"].items()}))
        made = selection.bind(core.Run("job")); self.assertEqual(len(made), 6)
        doc = read(run.root / "choices.json"); second = next(k for k, r in doc["slots"].items() if r["fresh"] == "A"); self.assertIn("number 2", doc["slots"][second]["departure"])
        del doc["slots"][second]["departure"]; self.assertEqual(scout.recommend(run)["platforms"]["instagram"]["fresh"][0]["format"], "A")
        (run.root / "binding.json").unlink(); put(run.root / "choices.json", doc)
        with self.assertRaisesRegex(ValueError, "departure"): selection.bind(core.Run("job"))

    def test_the_map_of_what_exists_is_made_once_and_holds_the_other_parts_word_for_word(self):
        rows = [f"Already made by the team (b-{i}): hook {i} | concept {i}" for i in range(50)]; asked, told = [], []
        class Jobs:
            def ask(self, role, who, prompt, need, **how): asked.append(prompt); return dict(lines=["friends who cancel (30): a, b", "a price compared (20): c"])
        with patch.object(core, "HOME", self.home), patch.object(batch_past, "team", lambda b: list(rows)), patch.object(batch_past, "own", lambda b, home=None: []):
            past = rows + ["In another part of this order (x): T: s"]
            for _ in range(2): got = batch_digest.lines("B", past, Jobs(), told.append)
            self.assertEqual(len(asked), 1); self.assertIn("concept 0", asked[0]); self.assertEqual(got[-1], past[-1]); self.assertEqual(len(got), 3); self.assertIn("friends who cancel", got[0])
            rows.append("Already made by the team (b-50): new"); batch_digest.lines("B", past, Jobs(), told.append); self.assertEqual(len(asked), 2)
            class Broken:
                def ask(self, *a, **k): raise batch_jobs.Fault("no answer")
            rows.append("one more"); self.assertIsNone(batch_digest.lines("B", past, Broken(), told.append)); self.assertEqual(len(told), 1)
            del rows[20:]; self.assertIsNone(batch_digest.lines("B", past, Broken(), told.append)); self.assertEqual(len(told), 1)


if __name__ == "__main__":
    unittest.main()
