"""The last step: the screen, the team's list, upload or cancel. No network, no real list, a stand-in for the upload script."""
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
        for target, name, value in ((deliver, "ROOT", self.home), (deliver.paths, "REGISTRY", self.list), (deliver.subprocess, "run", stand_in), (deliver, "VIDEO", ".film")):
            p = patch.object(target, name, value, create=True); p.start(); self.addCleanup(p.stop)
        p = patch.object(order, "noted", lambda brand, word: dict(self.note) if word == "deliver" else {}); p.start(); self.addCleanup(p.stop)

    def call(self, *args):
        said = io.StringIO()
        with redirect_stdout(said):
            code = deliver.main(list(args))
        return code, json.loads(said.getvalue())

    def rows(self):
        return [json.loads(x) for x in self.list.read_text(encoding="utf-8").splitlines()]

    def test_the_screen_changes_nothing_and_a_reel_carries_one_text(self):
        code, got = self.call("r1")
        self.assertEqual((code, got["status"], len(got["films"]), got["upload_to"]), (0, "SCREEN", 2, "Sunny_Camp"))
        reel, short = got["films"]
        self.assertEqual(reel["goes_out_as"], "Papa kahan gaye? Har trip pe yahi hota hai #a #b #c"); self.assertNotIn("description", reel)  # three hashtags at most, one text
        self.assertEqual((short["goes_out_as"], short["description"]), ("Papa kahan gaye?", "Har trip pe yahi hota hai #a #b #c"))
        self.assertEqual(len(self.rows()), 1)

    def test_claim_then_cancel_leaves_the_rows_marked_dropped_never_deleted(self):
        self.assertEqual(self.call("r1", "--claim")[1]["status"], "HOLD", "a claim goes into other people's list: it needs the user's words or the standing note")
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.call("r1", "r1", "--claim", "--yes", "claim them")[1]["status"], "CLAIMED")
        made = [r for r in self.rows() if r["id"] != "old-1"]
        self.assertEqual([(r["status"], r["made_by"], r["template"]) for r in made], [("built", "asha", "other:same-nag")] * 2, "a run named twice is taken once")
        self.note["claim"] = True
        self.call("r1", "--claim"); self.assertEqual(len(self.rows()), 3, "claiming twice adds nothing")
        code, got = self.call("r1", "--cancel")
        self.assertEqual((got["status"], got["uploaded"]), ("CANCELLED", 0))
        self.assertEqual({r["status"] for r in self.rows() if r["id"] != "old-1"}, {"dropped"}); self.assertEqual(len(self.rows()), 3)
        self.assertIn("already says so", self.call("r1", "--cancel")[1]["team_list"], "cancelling twice changes nothing")

    def test_an_upload_needs_the_users_words_a_clean_dry_run_and_marks_what_went_up(self):
        said = io.StringIO()
        with redirect_stdout(said):
            self.assertEqual(deliver.main(["r1", "--upload"]), 1, "no words from the user, nothing uploaded")
            self.assertEqual(deliver.main(["r1", "--yes", "--upload"]), 2, "a flag is never taken for the user's words")
        self.assertFalse((self.home / "runs/r1/films/upload.json").exists())
        self.note["campaign"] = "broken"
        self.assertEqual(self.call("r1", "--upload", "--yes", "go, upload both")[1]["status"], "PARTLY")
        self.assertEqual(len(self.rows()), 1, "a dry run that is not clean uploads nothing and writes no row")
        self.note["campaign"] = "Sunny_Camp"
        code, got = self.call("r1", "--upload", "--yes", "go, upload both")
        self.assertEqual((code, got["status"], got["uploaded"], got["not_uploaded"]), (0, "UPLOADED", 2, []))
        shared = [r for r in self.rows() if r["id"] != "old-1"]
        self.assertEqual({r["status"] for r in shared}, {"shared"}); self.assertTrue(all("asset-" in r["notes"] and "Sunny_Camp" in r["notes"] for r in shared))
        self.assertEqual(json.loads((self.home / "runs/r1/films/upload.json").read_text(encoding="utf-8"))["approved_by"], "go, upload both")
        for flag in ("--cancel", "--claim"):  # what went out stays out: never set back to dropped or built, its asset id kept
            self.call("r1", flag)
            again = [r for r in self.rows() if r["id"] != "old-1"]
            self.assertEqual({r["status"] for r in again}, {"shared"}); self.assertTrue(all("asset-" in r["notes"] for r in again))
        code, again = self.call("r1", "--upload", "--yes", "go, upload both")  # asked twice: nothing is sent a second time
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
        self.list.write_text(json.dumps(dict(id="sunny-r1-ig-01", status="built", made_by="someone else")) + "\n", encoding="utf-8")
        got = self.call("r1", "--claim", "--yes", "claim them")[1]
        self.assertIn("belongs to someone else", got["team_list"])
        self.assertEqual(json.loads(self.list.read_text(encoding="utf-8").split("\n")[0])["made_by"], "someone else")


if __name__ == "__main__":
    unittest.main()
