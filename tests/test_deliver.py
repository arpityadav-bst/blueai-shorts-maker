"""The last step: the screen, the team's list, upload or cancel. No network, no real list, a stand-in for the upload script."""
import safe
import io, json, sys, unittest
sys.dont_write_bytecode = True
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import deliver, order

from types import SimpleNamespace as NS


def stand_in(cmd, **how):
    """git says "no git folder here", the upload script is played by these few lines: the suite starts no program."""
    if cmd[0] == "git":
        return NS(returncode=1, stdout="", stderr="not a git folder")
    manifest = cmd[4]
    m = json.loads(Path(manifest).read_text(encoding="utf-8"))
    if "--go" in cmd:
        with open(manifest + ".log.jsonl", "a", encoding="utf-8") as out:
            for v in m["videos"]:
                out.write(json.dumps(dict(key=v["key"], asset_id="asset-" + v["key"][-5:], state="ready")) + "\n")
        return NS(returncode=0, stdout="", stderr="")
    if "--verify" in cmd:
        return NS(returncode=0, stdout="2/2 match\n", stderr="")
    clean = "broken" not in m["campaign"]
    return NS(returncode=0 if clean else 1, stdout="dry run clean: ready\n" if clean else "1 need fixing, nothing uploaded\n", stderr="")


class Deliver(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); self.home = Path(temp.name)
        run = self.home / "runs/r1"; (run / "films").mkdir(parents=True); (run / "batch").mkdir()
        (run / "brief.json").write_text(json.dumps(dict(brand="Sunny Stays Goa")), encoding="utf-8")
        films = {}
        for slot, platform in (("ig-01", "instagram"), ("yt-01", "youtube")):
            (run / slot).mkdir(); (run / slot / "slot.json").write_text(json.dumps(dict(direction=dict(fresh="same-nag"))), encoding="utf-8")
            (run / "films" / f"{slot}.film").write_bytes(b"film")  # the suite never touches a video file
            films[slot] = dict(title="Papa Ka Plan", idea=dict(subject="Papa", turn="He gives in"), beats=[dict(say="Papa kahan gaye?")], state="done", platform=platform, seconds=24,
                               post=dict(title="Papa kahan gaye?", description="Har trip pe yahi hota hai", hashtags=["#a", "#b", "#c", "#d"]))
        (run / "batch/state.json").write_text(json.dumps(dict(films=films)), encoding="utf-8")
        self.list = self.home / "videos.jsonl"; self.list.write_text(json.dumps(dict(id="old-1", status="shared")) + "\n", encoding="utf-8")
        self.tool = self.home / "up.py"
        self.note = dict(made_by="asha", uploader=str(self.tool), campaign="Sunny_Camp", campaign_id="c1", niche="travel")
        for target, name, value in ((deliver, "ROOT", self.home), (deliver.paths, "REGISTRY", self.list), (deliver.subprocess, "run", stand_in), (deliver, "VIDEO", ".film"), (deliver, "SETTLE", 0)):
            p = patch.object(target, name, value, create=True); p.start(); self.addCleanup(p.stop)
        p = patch.object(order, "noted", lambda brand, word: dict(self.note) if word == "deliver" else {}); p.start(); self.addCleanup(p.stop)

    def call(self, *args):
        said = io.StringIO()
        with redirect_stdout(said):
            code = deliver.main(list(args))
        return code, json.loads(said.getvalue())

    def go(self, *args, words="go, upload both"):
        """As the user does it: the screen first, then the yes."""
        self.call("r1", *args); return self.call("r1", *args, "--upload", "--yes", words)

    def rows(self):
        return [json.loads(x) for x in self.list.read_text(encoding="utf-8").splitlines()]

    def test_people_who_look_filmed_are_declared(self):
        import deliver, core
        with TemporaryDirectory() as t, patch.object(deliver, "ROOT", Path(t)):
            for look, way, want in (("real footage, a phone video of real people", "clips", True), ("anime", "clips", False), ("3D high fidelity, real light", "", False)):
                core.write_json(Path(t) / "runs/r/batch.json", dict(look=look, way=way), replace=True); self.assertEqual(deliver.lifelike("r"), want, look)
        self.assertFalse(deliver.lifelike("no-such-run"))

    def test_the_screen_changes_nothing_and_a_reel_carries_one_text(self):
        code, got = self.call("r1")
        self.assertEqual((code, got["status"], len(got["films"]), got["upload_to"]), (0, "SCREEN", 2, "Sunny_Camp"))
        reel, short = got["films"]
        self.assertEqual(reel["goes_out_as"], "Papa kahan gaye? Har trip pe yahi hota hai #a #b #c"); self.assertNotIn("description", reel)  # three hashtags at most, one text
        self.assertEqual((short["goes_out_as"], short["description"]), ("Papa kahan gaye?", "Har trip pe yahi hota hai #a #b #c"))
        self.assertEqual(len(self.rows()), 1)

    def test_claim_then_cancel_leaves_the_rows_marked_dropped_never_deleted(self):
        self.assertEqual(self.call("r1", "--claim")[1]["status"], "HOLD", "a claim goes into other people's list: it needs the user's words")
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.call("r1", "r1", "--claim", "--yes", "claim them")[1]["status"], "CLAIMED")
        made = [r for r in self.rows() if r["id"] != "old-1"]
        self.assertEqual([(r["status"], r["made_by"], r["template"]) for r in made], [("built", "asha", "other:same-nag")] * 2, "a run named twice is taken once")
        self.note["claim"] = True
        self.assertEqual(self.call("r1", "--claim")[1]["status"], "HOLD", "a line in the brand's notes is not the user's word")
        for words in ("ok whatever", "no", "claim them tomorrow"): self.assertEqual(self.call("r1", "--claim", "--yes", words)[1]["status"], "HOLD", words)
        self.call("r1", "--claim", "--yes", "yes claim them"); self.assertEqual(len(self.rows()), 3, "claiming twice adds nothing")
        for more in ((), ("--yes", "go"), ("--yes", "don't cancel"), ("--yes", "should we cancel?"), ("--yes", "cancel the second one")):
            self.assertEqual(self.call("r1", "--cancel", *more)[1]["status"], "HOLD", more)
        self.assertEqual({r["status"] for r in self.rows() if r["id"] != "old-1"}, {"built"}, "nothing is dropped without words that cancel")
        code, got = self.call("r1", "--cancel", "--yes", "yes, cancel them")
        self.assertEqual((got["status"], got["uploaded"]), ("CANCELLED", 0))
        self.assertEqual({r["status"] for r in self.rows() if r["id"] != "old-1"}, {"dropped"}); self.assertEqual(len(self.rows()), 3)
        self.assertIn("already says so", self.call("r1", "--cancel", "--yes", "cancel it")[1]["team_list"], "cancelling twice changes nothing")
        code, got = self.go(words="go after all")  # cancelled, then uploaded after all: the list may not go on saying dropped for films that are out
        self.assertEqual((got["status"], {r["status"] for r in self.rows() if r["id"] != "old-1"}), ("UPLOADED", {"shared"}))
        self.assertTrue(all("asset" in r["notes"] for r in self.rows() if r["id"] != "old-1"))

    def test_a_film_finished_a_moment_ago_is_waited_for(self):
        slept = []
        with patch.object(deliver, "SETTLE", 300), patch.object(deliver.time, "sleep", slept.append):
            code, got = self.go()  # the upload script refuses a file younger than five minutes: the step waits, it does not fail
        self.assertEqual(got["status"], "UPLOADED", got); self.assertTrue(len(slept) == 1 and 290 < slept[0] <= 302, slept)

    def test_an_upload_needs_the_users_words_a_clean_dry_run_and_marks_what_went_up(self):
        said = io.StringIO()
        with redirect_stdout(said):
            self.assertEqual(deliver.main(["r1", "--upload"]), 1, "no words from the user, nothing uploaded")
            self.assertEqual(deliver.main(["r1", "--yes", "--upload"]), 2, "a flag is never taken for the user's words")
        self.assertFalse((self.home / "runs/r1/films/upload.json").exists())
        self.note["campaign"] = "broken"
        self.assertEqual(self.go()[1]["status"], "PARTLY")
        self.assertEqual(len(self.rows()), 1, "a dry run that is not clean uploads nothing and writes no row")
        self.note["campaign"] = "Sunny_Camp"
        code, got = self.go()
        self.assertEqual((code, got["status"], got["uploaded"], got["not_uploaded"]), (0, "UPLOADED", 2, []))
        shared = [r for r in self.rows() if r["id"] != "old-1"]
        self.assertEqual({r["status"] for r in shared}, {"shared"}); self.assertTrue(all("asset-" in r["notes"] and "Sunny_Camp" in r["notes"] for r in shared))
        self.assertEqual(json.loads((self.home / "runs/r1/films/upload.json").read_text(encoding="utf-8"))["approved_by"], "go, upload both")
        for flag, words in (("--cancel", "cancel it"), ("--claim", "claim them")):  # what went out stays out: never set back to dropped or built, its asset id kept
            self.assertNotEqual(self.call("r1", flag, "--yes", words)[1]["status"], "HOLD")
            again = [r for r in self.rows() if r["id"] != "old-1"]
            self.assertEqual({r["status"] for r in again}, {"shared"}); self.assertTrue(all("asset-" in r["notes"] for r in again))
        code, again = self.go()  # asked twice: nothing is sent a second time
        self.assertEqual((again["status"], again["uploaded"]), ("UPLOADED", 2)); self.assertIn("already uploaded", again["read_back"][0])
        self.note.pop("uploader")
        self.assertIn("nowhere", self.call("r1")[1]["upload_to"])

    def test_only_finished_films_and_only_our_own_rows(self):
        state = self.home / "runs/r1/batch/state.json"
        made = json.loads(state.read_text(encoding="utf-8")); made["films"]["ig-01"]["state"] = "script"
        state.write_text(json.dumps(made), encoding="utf-8")
        code, got = self.call("r1")
        self.assertEqual((code, got["status"], len(got["films"])), (0, "SCREEN", 1)); self.assertIn("r1/ig-01", got["not_finished"][0])  # a film sent back to its writer still has an old file lying there: it is left out, by name
        made["films"]["ig-01"]["state"] = "done"; state.write_text(json.dumps(made), encoding="utf-8")
        self.list.write_text(json.dumps(dict(id="sunny-stays-goa-r1-ig-01", status="built", made_by="someone else")) + "\n", encoding="utf-8")
        got = self.call("r1", "--claim", "--yes", "claim them")[1]
        self.assertIn("belongs to someone else", got["team_list"])
        self.assertEqual(json.loads(self.list.read_text(encoding="utf-8").split("\n")[0])["made_by"], "someone else")

    def test_only_a_plain_yes_to_what_was_shown_uploads(self):
        self.assertIn("did not show film 1, 2", self.call("r1", "--upload", "--yes", "go")[1]["reason"], "no screen was ever shown")
        self.call("r1")
        for words in ("no, cancel it", "wait", "abhi nahi", "can we upload?", "don't upload yet"):
            self.assertEqual(self.call("r1", "--upload", "--yes", words)[1]["status"], "HOLD", words)
        (self.home / "runs/r1/films/yt-01.film").write_bytes(b"another film")  # swapped after the user looked
        self.assertIn("did not show film 2", self.call("r1", "--upload", "--yes", "go")[1]["reason"])
        self.assertFalse((self.home / "runs/r1/films/upload.json").exists())

    def test_a_yes_is_for_the_last_screen_and_for_the_place_it_named(self):
        self.call("r1"); self.call("r1", "--only", "1")
        self.assertIn("did not show film 2", self.call("r1", "--upload", "--yes", "yes upload")[1]["reason"])
        self.call("r1"); self.note["campaign_id"] = "c2"
        self.assertIn("changed after", self.call("r1", "--upload", "--yes", "go")[1]["reason"]); self.assertFalse((self.home / "runs/r1/films/upload.json").exists())

    def test_a_film_keeps_its_number(self):
        state = self.home / "runs/r1/batch/state.json"; made = json.loads(state.read_text(encoding="utf-8")); made["films"]["ig-01"]["state"] = "build"; state.write_text(json.dumps(made), encoding="utf-8")
        self.assertEqual([f["film"] for f in self.call("r1")[1]["films"]], ["r1/yt-01"])
        made["films"]["ig-01"]["state"] = "done"; state.write_text(json.dumps(made), encoding="utf-8")  # finished since: it must not push the others along
        code, got = self.call("r1", "--only", "1", "--upload", "--yes", "go"); self.assertEqual(got["uploaded"], 1)
        self.assertEqual([v["key"] for v in json.loads((self.home / "runs/r1/films/upload.json").read_text(encoding="utf-8"))["videos"]], ["sunny-stays-goa-r1-yt-01"])

    def test_runs_named_in_another_order_are_the_same_screen(self):
        import shutil
        shutil.copytree(self.home / "runs/r1", self.home / "runs/r2"); first = {f["n"]: f["film"] for f in self.call("r1", "r2")[1]["films"]}
        self.assertEqual({f["n"]: f["film"] for f in self.call("r2", "r1")[1]["films"]}, first)
        self.assertEqual(self.call("r1", "--upload", "--yes", "go")[1]["status"], "HOLD", "the last screen was one of both runs")
        self.assertEqual(self.call("r1", "r2", "--upload", "--yes", "go")[1]["uploaded"], 4)

    def test_a_damaged_upload_record_never_sends_a_film_twice(self):
        self.call("r1"); (self.home / "runs/r1/films/upload.json.log.jsonl").write_text('{"key": "sunny-stays-goa-r1-ig-01", "asset_', encoding="utf-8")
        got = self.call("r1", "--upload", "--yes", "go")[1]; self.assertEqual((got["status"], got["not_uploaded"]), ("PARTLY", ["r1/ig-01"])); self.assertIn("may be up already", got["problems"][0])

    def test_a_yes_that_names_some_films_needs_their_numbers(self):
        self.call("r1"); self.assertIn("--only", self.call("r1", "--upload", "--yes", "upload only 1")[1]["reason"])
        self.assertEqual(self.call("r1", "--upload", "--yes", "go, all 2 for Sunny Stays Goa")[1]["uploaded"], 2)

    def test_a_record_cut_off_inside_a_name_sends_nothing_more(self):
        self.call("r1"); (self.home / "runs/r1/films/upload.json.log.jsonl").write_text('{"key": "sunny-stays-goa-r1-ig-0', encoding="utf-8")
        got = self.call("r1", "--upload", "--yes", "go")[1]; self.assertEqual((got["uploaded"], len(got["not_uploaded"])), (0, 2)); self.assertIn("cut off", got["problems"][0])

    def test_without_git_it_still_works(self):
        real = deliver.subprocess.run
        def none(cmd, **how):
            if cmd[0] == "git": raise FileNotFoundError("git")
            return real(cmd, **how)
        self.note.pop("made_by")
        with patch.object(deliver.subprocess, "run", none): self.assertEqual(self.go()[1]["status"], "UPLOADED")

    def test_only_a_plain_yes_is_a_yes(self):
        import core
        for x in "abhi nhi|rehne do|nah|na|mt karo|रुकिए|रहने दो|अभी नही|cannot go out yet|we can't upload these|they aren't ready|hang on|let me think|skip it|change the title of 2 first|don't touch them|no worries, leave it|no problem, forget it|again|can we upload?|band karo|band kar do|delete kar do|reject karo|रद्द कर दो|कैंसल कर दो|बंद करो|abort, ok|ok pause|kal karo|post it tomorrow|ok give me 5 minutes|go back|title theek karo|caption sahi karo|make it shorter|film 2 is bad, make a new one|send me a preview|great, show me the captions again|no|yes but not 2".split("|"): self.assertFalse(core.plain_yes(x), x)
        for x in "मैं सहमत हूँ, अपलोड करो|yes, can't wait!|no objections, upload|upload no. 1 and 3|yes, no more changes needed|haan kar do na|theek hai|हाँ अपलोड कर दो|👍|go, upload all 50|abhi kar do|haan abhi|bilkul|looks good, upload|ok|kar do|send them|go ahead and upload both films please|हाँ|ठीक है, भेज दो".split("|"): self.assertTrue(core.plain_yes(x), x)

    def test_words_that_agree_to_a_cost(self):
        import core
        chris = "The owner, 23 Dec 2026: H-Chris-his-opening-lines.mp3 this one is the one"
        anime = 'AC ki jung looks good to me, go with anime and 3d both, to: 5 to 8 US dollars for this one film in anime | Raised from 8 to 11: asked "can the anime limit go from 8 to 11 dollars?", answered "Sure"'
        for x in (chris, anime, "yes, 7 dollars is fine", "go with the good one", "yes but not more than 5 dollars"): self.assertTrue(core.agrees(x), x)
        for x in ("", "ok whatever", "whatever", "no", "wait", "let me think", "not sure", "maybe later", "no, too expensive", "ok, how much?"): self.assertFalse(core.agrees(x), x)
        self.assertTrue(core.agrees("Jessica please", "Jessica")); self.assertFalse(core.agrees("not Jessica", "Jessica"))
        for x in ("cancel", "cancel it", "yes, cancel them", "no, stop", "drop them all"): self.assertTrue(core.cancels(x), x)

    def test_one_film_can_be_left_out_or_renamed(self):
        screen = self.call("r1", "--title", "1", "Papa gayab", "--caption", "1", "Dhoondo unhe")[1]["films"]
        self.assertEqual((screen[0]["goes_out_as"], screen[1]["goes_out_as"]), ("Papa gayab Dhoondo unhe #a #b #c", "Papa kahan gaye?"))
        code, got = self.call("r1", "--only", "1", "--upload", "--yes", "yes, only the first")
        self.assertEqual((got["status"], got["uploaded"]), ("UPLOADED", 1)); self.assertEqual([r["title"] for r in self.rows() if r["id"] != "old-1"], ["Papa gayab Dhoondo unhe #a #b #c"])
        (self.home / "runs/r1/films/ig-01.film").write_bytes(b"made again")
        self.assertIn("kahan gaye", self.call("r1")[1]["films"][0]["goes_out_as"], "words the user wrote for one film never stick to another")
        self.assertEqual(self.call("r1", "--only", "9")[1]["status"], "HOLD")

    def test_a_broken_line_in_the_list_never_hides_an_upload(self):
        self.list.write_text("{broken\n[1]\n" + json.dumps(dict(status="shared")) + "\n", encoding="utf-8")
        self.assertEqual(self.go()[1]["status"], "UPLOADED")
        self.assertTrue(self.list.read_text(encoding="utf-8").startswith("{broken\n[1]\n"), "other people's lines stay as they are")
        with patch.object(deliver, "record", side_effect=OSError("disk full")):
            code, got = self.go()
        self.assertEqual((code, got["status"], got["uploaded"]), (1, "PARTLY", 2)); self.assertIn("NOT WRITTEN", got["team_list"])

    def test_unfinished_films_are_never_called_uploaded(self):
        state = self.home / "runs/r1/batch/state.json"; made = json.loads(state.read_text(encoding="utf-8")); made["films"]["yt-01"]["state"] = "build"; state.write_text(json.dumps(made), encoding="utf-8")
        got = self.go()[1]; self.assertEqual((got["status"], got["uploaded"]), ("PARTLY", 1)); self.assertIn("r1/yt-01", got["not_finished"][0])

    def test_a_film_that_went_up_under_an_older_name_is_not_sent_again(self):
        (self.home / "runs/r1/films/upload.json.log.jsonl").write_text(json.dumps(dict(key="sunny-r1-ig-01", asset_id="a", state="ready")) + "\n", encoding="utf-8")
        self.go(); sent = json.loads((self.home / "runs/r1/films/upload.json").read_text(encoding="utf-8"))["videos"]
        self.assertEqual([v["key"] for v in sent], ["sunny-stays-goa-r1-yt-01"])

    def test_every_brand_finds_its_own_rows(self):
        import batch_past
        for brand in ("Blue AI", "Nike Run Club", "Audi Q9", "H&M", "मंडू"):
            self.list.write_text("\n".join(json.dumps(dict(id=x, concept="c", status="built")) for x in (batch_past.mark(brand) + "-r1-ig-01", "other-r1-ig-01")) + "\n", encoding="utf-8")
            with patch.object(batch_past.paths, "REGISTRY", self.list):
                self.assertEqual(len(batch_past.team(brand)), 1, brand)


if __name__ == "__main__":
    unittest.main()
