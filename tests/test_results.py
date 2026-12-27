"""Step 14: what became of posted films comes back, is laid against the account's usual, and decides nothing by itself. All numbers here are made up."""
import safe
import json, shutil, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "adapters")]
import core, brand_report, batch_story as S, posted, results as R


def film(n, name="big-talk", platform="instagram", **more):
    return dict(id=f"r1/{'ig' if platform == 'instagram' else 'yt'}-{n:02d}/1", run="r1", slot=f"ig-{n:02d}", brand="Zorblat", platform=platform, format=name, title=f"Film number {n}", subject="A cousin", turn="gets caught", ending="eats", test=False, **more)


class Results(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()); (self.home / "state").mkdir(); self.made([film(n) for n in range(1, 8)] + [film(9, "quiet"), dict(film(10), test=True)])
        R.add("Zorblat", [dict(kind="account", platform="instagram", account="z", read_on="2026-12-20", followers=4000, usual_reach=1000, posts_a_week=5)], self.home)

    def tearDown(self): shutil.rmtree(self.home, ignore_errors=True)

    def made(self, rows): (self.home / "state/made.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def read(self, *lines): return R.readings("Zorblat", lines, "instagram", "z", self.home)

    def test_a_pasted_line_becomes_a_row_and_what_is_missing_is_said(self):
        got = self.read('Film number 1 | at 72h | reach 2.1k | sends 40 | out 2026-12-29T18:00 | others 1 | comment "so cute" | question "Where is this?" | mood good', "Somebody else's film | at 72h | reach 5", "Film number 2 | reach 9")
        row = posted.rows("Zorblat", self.home)[-1]; self.assertEqual((row["film"], row["reach"], row["sends"], row["saves"], row["others_that_day"], row["questions"]), ("r1/ig-01/1", 2100, 40, None, 1, ["Where is this?"]))
        self.assertEqual(got["written"], 1); self.assertIn("saves", got["still_empty"]["r1/ig-01/1"]); self.assertEqual(len(got["not_placed"]), 2); self.assertEqual(got["not_understood"], ["mood good"]); self.assertNotIn("usual_missing", got)

    def test_one_early_or_one_empty_reading_judges_nothing(self):
        self.read("Film number 1 | at 1h | reach 90000", "Film number 2 | at 72h | sends 900", "Film number 3 | at 24h | reach 1"); got = posted.by_format("Zorblat", self.home)[("instagram", "big-talk")]
        self.assertEqual((got["posted"], got["settled"], got["middle_times_usual"], got["best"]), (3, 0, None, None)); self.assertNotIn("winner", got); self.assertNotIn("tired", got); self.assertEqual(posted.series("Zorblat", "instagram", "big-talk", self.home), "")

    def test_without_the_accounts_usual_a_number_says_nothing(self):
        R.readings("Zorblat", ["Film number 1 | at 7d | reach 90000"], "instagram", "another", self.home); self.assertEqual(posted.standing(posted.rows("Zorblat", self.home)), {})

    def test_a_winner_is_offered_as_a_series_and_only_to_its_own_format(self):
        self.read("Film number 1 | at 72h | reach 2000", "Film number 2 | at 72h | reach 800"); got = posted.advice("Zorblat", self.home)["our_posted_films"]; said = got["formats"]["instagram"]["big-talk"]["said"]
        self.assertIn("2.0 times", said); self.assertIn("going on with", said); self.assertIn("one film", said); self.assertNotIn("offer_last", got); line = posted.series("Zorblat", "instagram", "big-talk", self.home); self.assertIn("Film number 1", line); self.assertIn("NEW want", line)
        self.assertEqual(posted.series("Zorblat", "instagram", "quiet", self.home), ""); self.assertEqual(posted.series("Zorblat", "youtube", "big-talk", self.home), "")

    def test_five_in_a_row_under_the_usual_are_named_last_and_stay_on_the_list(self):
        self.read(*[f"Film number {n} | at 7d | reach 500 | out 2026-12-2{n}" for n in range(1, 5)]); self.assertNotIn("offer_last", posted.advice("Zorblat", self.home)["our_posted_films"])
        self.read("Film number 5 | at 7d | reach 700 | out 2026-12-25", "Film number 9 | at 7d | reach 1000 | out 2026-12-25"); got = posted.advice("Zorblat", self.home)["our_posted_films"]
        self.assertEqual(got["offer_last"], ["instagram, big-talk"]); self.assertEqual(list(got["formats"]["instagram"]), ["quiet", "big-talk"])

    def test_the_latest_settled_reading_counts_and_the_same_row_is_written_once(self):
        self.read("Film number 1 | at 72h | reach 900"); self.read("Film number 1 | at 7d | reach 3000"); self.read("Film number 1 | at 7d | reach 3000")
        self.assertEqual(len(posted.rows("Zorblat", self.home)), 3); self.assertEqual(posted.standing(posted.rows("Zorblat", self.home))["r1/ig-01/1"]["times"], 3.0)

    def test_the_public_youtube_page_gives_reach_only_and_the_usual_without_our_films(self):
        self.made([film(1, platform="youtube")]); shorts = [dict(title="Film number 1", link="l", days=4, views=5000, seconds=30)] + [dict(title=f"x{n}", link="l", days=20, views=1000, seconds=30) for n in range(9)]
        got = R.from_youtube("Zorblat", "ch", shorts, self.home); self.assertEqual(got["ours_found"], 1); one = posted.standing(posted.rows("Zorblat", self.home))["r1/yt-01/1"]; self.assertEqual((one["times"], one["sends"], one["at"]), (5.0, None, "72h"))

    def test_older_uploads_are_mapped_by_file_or_id_and_nothing_is_guessed(self):
        (self.home / "runs/zo-dry").mkdir(parents=True); team = [dict(id="zorblat-sm-1", file="01.mp4", template="other:big-talk", title="Long title"), dict(id="zorblat-zo-dry-ig-01", template="x"), dict(id="zorblat-9", file="77.mp4", concept="Shorts Maker skill (3D)"), dict(id="zorblat-old", concept="by hand")]
        out, no = R.mapped("Zorblat", [dict(file="01.mp4", run="r1", film="ig-01", title="A")], team, self.home); self.assertEqual([r["film"] for r in out.values()], ["r1/ig-01/as-listed", "zo-dry/ig-01/as-listed"]); self.assertEqual(no, ["zorblat-9"])
        core.write_json(self.home / "runs/r1/batch/state.json", dict(films={"ig-01": dict(idea_no=2, idea=dict(title="A", subject="S"))}), replace=True); out, _ = R.mapped("Zorblat", [dict(file="01.mp4", run="r1", film="ig-01", title="A")], team[:1], self.home); self.assertEqual([(r["film"], r["subject"]) for r in out.values()], [("r1/ig-01/2", "S")])
        out, _ = R.mapped("Zorblat", [dict(file="01.mp4", run="r1", film="ig-01", title="The one before")], team[:1], self.home); self.assertEqual([(r["film"], r["subject"], r["title"]) for r in out.values()], [("r1/ig-01/as-listed", "", "The one before")])
        for brand, ident in (("Sunny Stays Goa", "sunny-stays-goa-zo-dry-ig-01"), ("Dr. Oats", "dr-zo-dry-ig-01"), ("Nanda's Kitchen", "nandas-zo-dry-ig-01")): self.assertEqual(len(R.mapped(brand, [], [dict(id=ident)], self.home)[0]), 1, ident)

    def test_the_idea_writer_is_told_only_when_there_is_a_winner(self):
        card = dict(platform="instagram", name="big-talk", format={}); brief = dict(brand="Zorblat", facts={}, language="English"); usual = S.ideas(card, brief, "", 3, []); self.assertIn("WINLINE", S.ideas(card, brief, "", 3, [], won="WINLINE")); self.assertEqual(usual, S.ideas(card, brief, "", 3, [], won=""))

    def test_a_film_is_found_under_the_title_and_the_id_it_went_out_with_until_its_slot_is_swapped(self):
        state = self.home / "runs/r1/batch/state.json"; core.write_json(state, dict(films={"ig-01": dict(idea_no=1, post=dict(title="A title for posting"))}), replace=True); known = posted.films("Zorblat", self.home)
        for name in ("A title for posting #fun", "zorblat-r1-ig-01", "Film number 1", "r1/ig-01/1"): self.assertEqual(R.which(name, known)["id"], "r1/ig-01/1")
        core.write_json(state, dict(films={"ig-01": dict(idea_no=2, post=dict(title="A title for posting"))}), replace=True); self.assertIsNone(R.which("A title for posting", posted.films("Zorblat", self.home)))

    def test_what_went_up_is_written_down_and_found_after_a_swap(self):
        state = self.home / "runs/r1/batch/state.json"; core.write_json(state, dict(films={"ig-01": dict(idea_no=1)}), replace=True); row = dict(run="r1", slot="ig-01", key="zorblat-r1-ig-01", title="The title it went out with"); self.assertEqual([posted.sent([row], "Zorblat", self.home) for _ in "ab"], [1, 0])
        core.write_json(state, dict(films={"ig-01": dict(idea_no=2)}), replace=True); known = posted.films("Zorblat", self.home); self.assertEqual({R.which(x, known)["id"] for x in ("The title it went out with #a", "zorblat-r1-ig-01")}, {"r1/ig-01/1"}); self.assertEqual(posted.sent([dict(run="gone")], "Zorblat", self.home), 0)

    def test_a_late_public_number_never_replaces_a_real_reading_and_a_number_can_be_put_back(self):
        self.read("Film number 1 | at 7d | reach 1000"); late = dict(posted.rows("Zorblat", self.home)[-1], reach=9000, days_out=60, read_on="2027-03-01"); R.add("Zorblat", [late], self.home); self.assertEqual(posted.standing(posted.rows("Zorblat", self.home))["r1/ig-01/1"]["times"], 1.0)
        for n in (900, 9000, 900): R.add("Zorblat", [dict(kind="account", platform="instagram", account="z", read_on="2026-12-21", usual_reach=n)], self.home)
        self.assertEqual(posted.usual(posted.rows("Zorblat", self.home), "instagram", "z"), 900)

    def test_odd_input_is_named_and_never_counted_wrongly(self):
        self.assertEqual([R.amount(x) for x in ("2,1k", "2.1k", "2,100", "1,2,3", "2.100", "21.5", "x")], [2100, 2100, 2100, None, None, 21.5, None])
        self.assertNotEqual(R.plain("\u0915\u0939\u093e\u0901 \u0939\u0948"), R.plain("\u0915\u0939\u0940\u0902 \u0939\u0948")); self.assertNotEqual(posted.slug("\u0915\u0932"), posted.slug("\u0916\u0932"))
        got = self.read(json.dumps(dict(film="Film number 1", at="72h", views="2100", questions="Where?")), json.dumps(dict(film="Film number 2", at=["7d"], reach=5)), "[1]", ""); row = posted.rows("Zorblat", self.home)[-1]
        self.assertEqual((row["reach"], row["questions"]), (2100, ["Where?"])); self.assertEqual(got["written"], 1); self.assertEqual(len(got["not_placed"]), 2)
        with (self.home / "state/made.jsonl").open("ab") as f: f.write(b'\xff\xfe\n{"id": "r1/ig-88/1", "brand": "Zorblat"}\n')
        self.assertIn("our_posted_films", posted.advice("Zorblat", self.home))

    def test_the_usual_is_the_last_one_written_and_is_never_borrowed_from_another_account(self):
        base = dict(kind="account", platform="instagram", read_on="2026-12-20", usual_reach=9000); R.add("Zorblat", [dict(base, account="z")], self.home); self.assertEqual(posted.usual(posted.rows("Zorblat", self.home), "instagram", "z"), 9000)
        self.assertEqual(posted.usual(posted.rows("Zorblat", self.home), "instagram", ""), 9000); R.add("Zorblat", [dict(base, account="y")], self.home); self.assertIsNone(posted.usual(posted.rows("Zorblat", self.home), "instagram", ""))

    def test_films_without_a_day_never_tire_a_format(self):
        self.read(*[f"Film number {n} | at 7d | reach 500" for n in range(1, 6)], "Film number 6 | at 7d | reach 9000 | out 2026-12-25"); self.assertNotIn("offer_last", posted.advice("Zorblat", self.home)["our_posted_films"])

    def test_a_guess_is_made_by_rule_from_the_last_viewers(self):
        self.assertIn("above", posted.guess(dict(seen=[dict(understood=1.0, sent=True, found=[])]))["guess"]["expects"]); self.assertIn("about", posted.guess(dict(seen=[dict(understood=1.0, sent=True, found=["it drags in the middle"])]))["guess"]["expects"])
        self.assertIn("under", posted.guess(dict(seen=[dict(understood=.9, sent=False, found=[])]))["guess"]["expects"]); self.assertEqual(posted.guess(dict(seen=[])), {})

    def test_the_brands_page_shows_no_bare_number_and_answers_nobody(self):
        core.write_json(self.home / "runs/r1/brief.json", dict(brand="Zorblat", campaign_goal="awareness", takeaway="It is in Goa", facts=dict(a=dict(statement="It stands in Goa"))), replace=True); core.write_json(self.home / "runs/r1/batch/state.json", dict(films={"ig-01": dict(said_back=dict(noticed=True, has="a slide"))}), replace=True)
        self.read('Film number 1 | at 72h | reach 2437 | sends 48 | question "Where is this?" | question "How much?"', "Film number 2 | at 1h | reach 7777"); jobs = NS(ask=lambda *a, **k: dict(answers={"1": "In Goa!", "2": ""}))
        got = brand_report.write("Zorblat", jobs, self.home); page = Path(got["page"]).read_text(encoding="utf-8")
        for x in ("2.44 times the usual", "20 of every 1,000", '"Where is this?"', "In Goa!", "ask the brand", "a slide", "only early readings", "proves nothing"): self.assertIn(x, page)
        for x in ("2437", "7777", " 48"): self.assertNotIn(x, page)
        self.assertEqual(brand_report.write("Nobody", jobs, self.home)["status"], "NOTHING")


if __name__ == "__main__":
    unittest.main()
