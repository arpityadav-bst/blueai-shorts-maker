"""The end of the chain: parts side by side, what "you decide" covers, facts that changed, mended titles, the end card, the deliver list of a large order. Everything outside is a stand-in."""
import json, sys, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters")); sys.path.insert(0, str(ROOT / "tests"))
import batch_ask, batch_judge as V, batch_parts as PT, batch_past, batch_post, batch_remarks as M, batch_report, core, ledger, wishes
import test_deliver
from test_deliver import deliver


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(value), encoding="utf-8")


class Side(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); self.runs = Path(temp.name) / "runs"; self.home = Path(temp.name) / "stages/x"
        p = patch.object(PT, "PAUSE", .01); p.start(); self.addCleanup(p.stop)

    def run_(self, name):
        root = self.runs / name; (root / "batch").mkdir(parents=True, exist_ok=True); b = NS(root=root, dir=root / "batch", stop="", said=[])
        b.note = lambda file, **k: b.said.append(k)
        def save():
            if (b.dir / "stop").is_file(): b.stop = "stopped"
        b.save = save; return b

    def test_a_setting_is_made_by_one_run_and_the_lock_frees_itself(self):
        a, b = self.run_("big-f01"), self.run_("big-f02")
        with PT.alone(a, self.home) as mine:
            self.assertTrue(mine); self.assertEqual((PT.holder(b, self.home), PT.holder(a, self.home)), ("big-f01", ""), "the others see who holds it, the holder itself is not held up")
            (b.dir / "stop").write_text("", encoding="utf-8")
            with PT.alone(b, self.home) as got: self.assertFalse(got, "kept while its run lives; a waiting batch still hears its stop file")
            self.assertIn("runs/big-f01", b.said[0]["reason"])
        self.assertEqual(PT.holder(b, self.home), "", "the name is still in the file, but nobody holds it: a batch that ended or died holds nothing")
        b.stop = ""; (b.dir / "stop").unlink()
        with PT.alone(b, self.home) as got: self.assertTrue(got); self.assertEqual(PT.holder(a, self.home), "big-f02")

    def test_a_part_reads_what_its_sister_picked_a_moment_ago(self):
        idea = dict(title="The last seat", subject="a bus", turn="he stands up", ending="she sits", kind="kindness")
        put(self.runs / "big-f01/batch/state.json", dict(pool={"g": [idea]}, films={"ig-01": dict(state="idea"), "ig-02": dict(state="short", idea=dict(idea, title="Given up"))}))
        rows = " ".join(batch_past.parts(self.runs / "big-f02")); self.assertIn("The last seat", rows); self.assertNotIn("Given up", rows)

    def test_running_and_the_probe_agree(self):
        lock = self.runs / "one/batch/batch.lock"; lock.parent.mkdir(parents=True)
        with ledger.exclusive(lock): self.assertTrue(ledger.busy(lock))
        self.assertFalse(ledger.busy(lock))

    def test_changed_facts_are_named_and_the_brief_is_checked_again(self):
        root, brief = self.runs / "r", dict(facts=dict(f1="a lake", f2="a camp"), no_go=["fire"], assets={}); put(root / "binding.json", dict(facts_id=PT.facts_id(brief)))
        self.assertEqual(PT.facts(root, dict(brief, assets=dict(clip="new"))), "", "a clip that was added changes no fact")
        checked = []
        with patch.object(core, "Run", lambda name: NS(bi=checked.append)):
            said = PT.facts(root, dict(brief, facts=dict(f1="a river", f3="a boat"), no_go=[])); self.assertEqual(checked, ["brief"])
        for x in ("fact f1 changed", "fact f2 was taken out", "fact f3 is new", "never-list changed"): self.assertIn(x, said)
        def bad(action): raise ValueError("a fact has no source")
        with patch.object(core, "Run", lambda name: NS(bi=bad)), self.assertRaisesRegex(ValueError, "fact f1 changed.*no source"): PT.facts(root, dict(brief, facts=dict(f1="x", f2="a camp")))
        put(root / "binding.json", {}); self.assertIn("not compared", PT.facts(root, brief))


class Decide(unittest.TestCase):
    def test_you_decide_covers_only_what_was_said(self):
        o = dict(decide="choose yourself if they need voice or not", decide_covers=["voice"])
        self.assertEqual([wishes.covers(o, x) for x in ("voice", "formats", "look", "all")], [True, False, False, False])
        self.assertTrue(wishes.covers(dict(decide="you decide"), "all"), "an order agreed before this existed keeps what it had"); self.assertFalse(wishes.covers({}, "all"))
        asked = [dict(field="product", options=[dict(value="p")]), dict(field="formats_from", options=[dict(value="fresh")])]
        with patch.object(wishes, "questions", lambda o, h: [q for q in asked if not o.get(q["field"])]):
            self.assertEqual(wishes.settle(dict(o), {}), o)
            self.assertEqual({k: v for k, v in wishes.settle(dict(decide="x", decide_covers=["formats"]), {}).items() if k in ("product", "formats_from")}, dict(formats_from="fresh"))
            self.assertEqual(wishes.settle(dict(decide="x", decide_covers=["all"]), {})["product"], "p")


class Titles(unittest.TestCase):
    def make(self, readers, second="no", title="Why is he late?"):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); root = Path(temp.name) / "runs/now"; self.asked = []
        for name, brand, more in (("before", "B", {}), ("other", "C", {}), ("trial", "B", dict(purpose="test"))):
            put(root.parent / name / "brief.json", dict(brand=brand)); put(root.parent / name / "batch.json", more)
            put(root.parent / name / "batch/state.json", dict(films={"ig-01": dict(post=dict(title=f"The old title of {name}"))}))
        film = dict(slot="ig-01", state="done", platform="instagram", title="T", retell="x", beats=[])
        def ask(role, slot, prompt, need, **how):
            self.asked.append((role, prompt))
            if role == "titles": return dict(films={"ig-01": dict(title=title, description="d", hashtags=[])})
            if role == "titles again": return dict(films={"ig-01": dict(title="Who took the seat?")})
            return dict(films={"ig-01": dict(problem_found=second if role == "titles read again" else "yes" if title.startswith("Why") else "no", problem=f"said by {role}")})
        b = NS(mine=[film], root=root, brief=dict(brand="B", facts=dict(f1=dict(statement="x")), language="English"), up=None, build=dict(readers=readers), jobs=NS(ask=ask), save=lambda: None, note=lambda *a, **k: None)
        with patch.object(batch_past, "team_rows", lambda brand: [dict(title="A title of the team")]): batch_post.titles(b)
        return film

    def test_a_mended_title_is_read_again_and_never_holds_a_film(self):
        film = self.make(["title_again"], second="yes"); self.assertEqual((film["post"]["title"], film["post_said"]), ("Who took the seat?", "said by titles read again"))
        self.assertNotIn("post_said", self.make(["title_again"])); self.assertEqual([r for r, _ in self.asked][-1], "titles read again")
        self.assertNotIn("post_said", self.make([], second="yes")); self.assertNotIn("titles read again", [r for r, _ in self.asked])
        first = self.asked[0][1]; self.assertIn("The old title of before", first); self.assertIn("A title of the team", first); self.assertNotIn("title of other", first); self.assertNotIn("title of trial", first)

    def test_the_same_title_twice_is_found_by_the_code(self):
        film = self.make([], title="the OLD title of before! #x"); self.assertEqual(film["post"]["title"], "Who took the seat?", "written again although the reader let it pass")


class Card(unittest.TestCase):
    def go(self, *answers, on=True):
        import endcard
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); t = Path(temp.name); (t / "plain").write_bytes(b"story"); self.how = []
        def add(video, brand, kind="", photo=None, **more): self.how.append(dict(photo=photo, **more)); Path(video).write_bytes(b"story+card"); return 12.0
        said = iter(answers); b = NS(brief=dict(brand="Sunny Camp", product_kind="a camp"), root=t, build=dict(readers=["card_viewer"] if on else []), jobs=NS(ask=lambda *a, **k: next(said)), note=lambda *a, **k: None)
        film = dict(slot="ig-01", watched="seen", remarks=[])
        with patch.object(endcard, "add", add), patch.object(endcard, "photo_of", lambda *a: "lake.jpg"), patch.object(batch_ask.batch_handed, "frame", lambda *a: None): self.assertEqual(batch_ask.card(b, film, t / "film", t / "plain"), 12.0)
        return film, t

    def test_a_card_is_seen_made_once_more_and_then_said(self):
        good = dict(opened="yes", reads="SUNNY CAMP a camp", name_cut="no", picture="a lake", picture_wrong="no"); cut = dict(good, reads="SUNNY CA"); wrong = dict(good, picture="a car", picture_wrong="yes")
        film, t = self.go(good); self.assertEqual((film["card_seen"], film["watched"], film["remarks"], len(self.how)), (True, core.file_id(t / "film"), [], 1))
        film, _ = self.go(cut, good); self.assertEqual((film["remarks"], self.how[1]), ([], dict(photo="lake.jpg", wide=.6)))
        film, _ = self.go(wrong, wrong); self.assertEqual((self.how[1]["photo"], len(self.how), film["watched"]), (None, 2, "")); self.assertTrue(M.starts(film["remarks"][0], V.CARD))
        film, _ = self.go(on=False); self.assertEqual((film["watched"], len(self.how)), ("", 1)); self.assertNotIn("card_seen", film)
        film, _ = self.go(dict(good, opened="no")); self.assertNotIn("card_seen", film)

    def test_the_report_says_whole_only_of_a_film_somebody_watched(self):
        seen = dict(seen=[dict(recap="x")]); said = batch_report.watched_whole
        self.assertTrue(said(dict(seen, remarks=["Unclear: who is he"]))); self.assertFalse(said(dict(remarks=[])))
        for x in (V.UNSEEN, V.BREAKS[0] + ": a child", V.CARD + ": cut"): self.assertFalse(said(dict(seen, remarks=[M.record(x)])), x)


class Large(unittest.TestCase):
    """The deliver step for an order of several parts."""
    setUp, call, rows = test_deliver.Deliver.setUp, test_deliver.Deliver.call, test_deliver.Deliver.rows

    def order(self, more=11):
        self.large = self.home / "runs/big"; pick = ["instagram", "fresh", "same-nag"]
        put(self.large / "parts.json", dict(parts=[dict(run=f"big-f0{i}", name=f"Format {i}", videos=more, pick=[*pick[:2], f"f{i}"]) for i in (1, 2, 3)]))
        put(self.large / "formats.json", dict(picks=[dict(platform="instagram", source="fresh", format=f"f{i}", **({"skip": "leave it out"} if i == 3 else {})) for i in (1, 2, 3)]))
        run = self.home / "runs/big-f01"; put(run / "brief.json", dict(brand="Sunny Stays Goa")); put(run / "request.json", dict(order=dict(part="big"))); films = {}
        for i in range(1, more + 1):
            k = f"ig-{i:02}"; put(run / k / "slot.json", dict(direction=dict(fresh="same-nag" if i < 9 else "other"))); (run / "films").mkdir(exist_ok=True); (run / f"films/{k}.film").write_bytes(b"film" + bytes([i]))
            films[k] = dict(title=f"T {i}", idea={}, beats=[], state="done", platform="instagram", seconds=20, post=dict(title=f"Title {i}"), watched=core.file_id(run / f"films/{k}.film"))
        films["ig-02"]["remarks"] = [M.record("Listen to the voice yourself: the speech check recognised 60% of the words")]
        films["ig-05"]["remarks"] = [M.record("Unclear: who is he", said_by=2)]; films["ig-07"]["remarks"] = [M.record(V.UNSEEN)]
        films["ig-04"]["seats"] = ["It puts a buyer off: too loud"]; films["ig-06"]["watched"] = ""
        put(run / "batch/state.json", dict(films=films)); put(run / "binding.json", dict(slots={**{k: "x" for k in films}, "ig-12": "x"}))

    def test_the_orders_name_stands_for_its_parts_and_names_what_is_missing(self):
        self.order(); code, got = self.call("big")
        self.assertEqual((code, len(got["films"])), (0, 11)); self.assertIn("big-f02 (Format 2, 11 films): its films were never started", got["not_finished"]); self.assertIn("big-f01/ig-12 (never started)", got["not_finished"])
        self.assertIn("big-f03", got["left_out_on_the_users_word"][0]); self.assertIn("big-f02", str(self.call("big-f01")[1]["not_finished"]), "a part named alone still says what its order lacks")
        code, got = self.call("big", "--upload", "--yes", "go, upload all"); self.assertEqual((got["status"], got["uploaded"]), ("PARTLY", 11), "an order with a part missing is never called uploaded")

    def test_a_long_list_comes_in_groups(self):
        self.order(); got = self.call("big")[1]; by = [(x["group"], x["film"][-5:]) for x in got["films"]]; G = deliver.GROUPS
        self.assertEqual(by[:7], [(G[0], "ig-07"), (G[1], "ig-05"), (G[2], "ig-04"), (G[3], "ig-06"), (G[4], "ig-02"), (G[5], "ig-01"), (G[5], "ig-09")]); self.assertEqual({g for g, _ in by[7:]}, {G[6]})
        self.assertIn("11 films", got["ask"]); self.assertNotIn("group", self.call("r1")[1]["films"][0], "up to ten: every film in its own order")

    def test_a_test_order_never_goes_out(self):
        self.order(); put(self.large / "batch.json", dict(purpose="test")); self.assertTrue(self.call("big")[1]["test"])
        self.call("big"); self.assertIn("tests the skill", self.call("big", "--upload", "--yes", "go, upload all")[1]["reason"]); self.assertEqual(len(self.rows()), 1)

    def test_films_without_a_format_are_named(self):
        self.order(); put(self.large / ".work/agreed.json", dict(order=dict(videos=dict(instagram=43)))); self.assertIn("10 films of big have no format yet", str(self.call("big")[1]["not_finished"]))

    def test_a_cancel_says_what_it_did_not_reach(self):
        self.order(); self.call("big"); got = self.call("big", "--cancel", "--yes", "cancel them all")[1]; self.assertEqual(got["status"], "CANCELLED"); self.assertIn("big-f02", str(got["not_finished"]))


class Careless(unittest.TestCase):
    """What a blind reader got past on 25 Dec 2026, playing a hurried user."""
    setUp, call, rows = test_deliver.Deliver.setUp, test_deliver.Deliver.call, test_deliver.Deliver.rows

    def test_na_says_no_unless_it_only_softens_a_yes(self):
        for x in ("na bhejo", "upload na karo", "na upload karo", "ना भेजो", "अपलोड ना करो", "ना करो", "upload na", "may be ok"): self.assertFalse(core.plain_yes(x), x)
        for x in ("haan kar do na", "कर दो ना", "upload karo na"): self.assertTrue(core.plain_yes(x), x)
        for x in ("ok whatev", "ok what ever", "ok i guess", "idk ok", "ok who cares", "ok hold", "yes but", "ok w/e", "ok up to you", "ok do what you want", "ok, as you like", "jo bhi, theek", "ok if you must"): self.assertFalse(core.agrees(x), x)

    def test_words_that_mean_some_films_need_their_numbers(self):
        many = [dict(platform="youtube" if i % 2 else "instagram") for i in range(30)]; self.assertFalse(deliver.names_some("upload the reels", [dict(platform="instagram")] * 9))
        for x in ("yes to all, no 3", "i love them all, only 2 is good", "all ok, only 1 and 2", "upload just two", "upload one", "yes this one", "send the youtube shorts", "i will upload them", "do bhejo", "dono bhejo", "upload this film", "upload the good films", "it can be good", "everything apart from the second", "upload the reels"): self.assertTrue(deliver.names_some(x, many), x)
        for x in ("upload all", "go", "yes, all 30", "haan sab bhejo", "go ahead, just upload", "haan kar do na", "looks good, upload", "yes, upload them all please", "send them", "ठीक है, भेज दो", "👍", "yes, no more changes needed"): self.assertFalse(deliver.names_some(x, many), x)
        self.assertFalse(deliver.names_some("upload both", many[:2])); self.assertFalse(deliver.names_some("yes this one", many[:1]))
        self.call("r1"); self.assertEqual(self.call("r1", "--upload", "--yes", "all ok, only 1")[1]["status"], "HOLD")

    def test_a_loose_test_mark_still_holds(self):
        for x in (dict(purpose="testing"), dict(Purpose="Test run"), dict(purpose="test", purpose_lifted="not yet"), dict(purpose="test", purpose_lifted="no"), dict(purpose="test", purpose_lifted="pending"), dict(purpose="test", purpose_lifted="ask first"), dict(purpose="test", purpose_lifted="false"), dict(test=True), dict(purpose="test", purpose_lifted="is it good?")): self.assertTrue(core.is_test(x), x)
        self.assertFalse(core.is_test(dict(purpose="test", purpose_lifted="these two are good, put them up")))

    def test_a_film_that_changes_while_another_run_goes_up_stays_here(self):
        import shutil
        shutil.copytree(self.home / "runs/r1", self.home / "runs/r2"); self.call("r1", "r2"); real = test_deliver.stand_in
        def slow(cmd, **how):
            if "--go" in cmd and "r1" in Path(cmd[4]).parts: (self.home / "runs/r2/films/ig-01.film").write_bytes(b"another film")
            return real(cmd, **how)
        with patch.object(deliver.subprocess, "run", slow): got = self.call("r1", "r2", "--upload", "--yes", "go, upload all")[1]
        self.assertEqual((got["status"], got["uploaded"]), ("PARTLY", 2)); self.assertIn("r2/ig-01 changed after the user saw the screen", str(got["problems"]))


if __name__ == "__main__":
    unittest.main()
