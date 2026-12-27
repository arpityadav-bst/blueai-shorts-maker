"""What makes a film worth sending: the story form, the few chosen out of many, the strangers who must understand it, advice that is followed or answered. No provider."""
import safe
import sys, threading, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import batch_jobs as J, batch_clear as C, batch_view as W, batch_story as S, core

put = lambda path, value: core.write_json(path, value, replace=True)


class Story(unittest.TestCase):
    def test_an_idea_without_a_whole_story_is_no_idea(self):
        whole = {k: "two words" for k in S.FORM}
        self.assertEqual(S.missing(whole), []); self.assertEqual(S.missing(dict(whole, loses="", brand_job="background")), ["brand_job"], "a shape of its own is no fault")

    def test_the_three_biggest_reels_of_this_month_would_all_get_through(self):
        """A cat that is beaten and rises, a kitten that lights up its friend, a choice with 7,300 comments: rules that would throw one of them out are wrong rules."""
        parts = {k: "two words" for k in S.BASE if k != "comment"}
        cat = dict(parts, id="cat", kind="rise", danger="a claw", worse="slammed down", loses="pinned down", strength="the rainy night")
        kitten, choice = dict(parts, id="kitten", kind="kindness"), dict(parts, id="choice", kind="choice", sides="train one, train two")
        for idea in (cat, kitten, choice): self.assertEqual(S.missing(idea), [], idea["id"])
        verdicts = dict(cat=dict(send=9, comment=6, brand=7, story="yes"), kitten=dict(send=9, comment=3, brand=6, story="yes"), choice=dict(send=4, comment=9, brand=7, story="yes"))
        self.assertEqual(len(S.chosen(dict(verdicts=verdicts, ranking=["choice", "cat", "kitten"]), dict(cat=cat, kitten=kitten, choice=choice), 3)), 3)

    def test_the_kind_of_the_watched_format_stays_the_kind_of_its_ideas(self):
        text = S.ideas(dict(platform="instagram", format={}), dict(brand="Sunny", facts={}), "taste", 5, [])
        self.assertIn("Most ideas keep it", text); self.assertIn("format_kind", text)

    def test_a_real_clip_is_offered_only_when_it_may_be_used_and_the_script_chooses_it(self):
        import batch_film as F, core
        with TemporaryDirectory() as t:
            clip = Path(t) / "lawn.mp4"; clip.write_bytes(b"clip"); good = dict(type="clip", file="lawn.mp4", sha256=core.file_id(clip), platforms=["instagram"], verified=True, permitted=True, cleared=True, expires=None, shows="the real lawn at night")
            brief = dict(brand="Sunny", facts={}, assets=dict(lawn=good, old=dict(good, expires="2020-01-01"), unsure=dict(good, cleared=False), other=dict(good, platforms=["youtube"]), changed=dict(good, sha256="0" * 64)))
            got = F.clips(brief, t, "instagram"); self.assertEqual(list(got), ["lawn"]); self.assertEqual(F.photos(brief, t, "instagram"), {})
            text = J.script(dict(platform="instagram", seconds=20, format={}), dict(kind="kindness", words="none"), brief, "taste", clips=got)
            self.assertIn("the real lawn at night", text); self.assertIn('"lands_on"', text)
        self.assertNotIn("lands_on", J.script(dict(platform="instagram", seconds=20, format={}), dict(kind="kindness", words="none"), brief, "taste"))

    def test_two_formats_never_make_the_same_film_and_a_choice_format_gets_a_choice(self):
        """24 Dec: three formats chose at the same time, two of them the woman nobody lets drive, and the format that lives from a choice got a film without one."""
        idea = lambda k, kind: dict(id=k, kind=kind, title=k)
        ideas = dict(key=idea("key", "rise"), door=idea("door", "choice")); good = dict(send=9, brand=8, story="yes")
        self.assertEqual(S.chosen(dict(verdicts={k: good for k in ideas}, ranking=["key", "door"]), ideas, 1, "choice")[0]["id"], "door")
        pools = dict(a=[idea("hen", "human"), idea("lamp", "kindness")], b=[idea("key", "rise"), idea("door", "choice")])
        left = S.sorted_out(dict(same=dict(hen="same as key"), order=dict(b=["door", "key"])), pools)
        self.assertEqual({g: [i["id"] for i in rows] for g, rows in left.items()}, dict(a=["lamp"], b=["door", "key"]))
        self.assertEqual(S.sorted_out({}, pools), pools)
        self.assertIn("lamp", S.together(dict(a=(dict(format={}), 1, pools["a"]), b=(dict(format={}), 1, pools["b"])), "taste"))

    def test_a_format_that_got_nothing_of_its_own_kind_is_asked_once_more_with_the_reasons(self):
        import batch
        asked = []
        class Jobs:
            def ask(self, role, group, prompt, need, **how):
                asked.append((role, group, prompt))
                if role == "ideas":
                    kinds = ["rise" if len(asked) > 2 else "human"] * 4
                    return dict(format_kind="rise", ideas=[dict({p: "two words" for p in {**S.BASE, **S.MORE}}, id=f"i{k}", title=f"T{len(asked)}{k}", subject="s", turn="t", fact="f1", kind=v) for k, v in enumerate(kinds)])
                return dict(verdicts={f"i{k}": dict(send=9, brand=8, story="yes", reason="nobody loses anything") for k in range(4)}, ranking=[f"i{k}" for k in range(4)])
        with TemporaryDirectory() as t:
            b = batch.Batch.__new__(batch.Batch); b.root = b.dir = Path(t); b.lock = threading.RLock(); b.refill = threading.Lock(); b.jobs = Jobs(); b.stop = ""; b.paint = None; b.cfg = {}; b.taste = ""; b.brief = dict(brand="Sunny", facts=dict(f1=dict(statement="it is a log"))); b.lanes = 1
            b.cards = dict(a=dict(group="g", platform="instagram", format={})); b.s = dict(pool={}, used=[], films=dict(a=dict(slot="a", group="g", state="idea", tries=0))); b.mine = list(b.s["films"].values())
            b.lessons, b.own, b.spare, b.seen, b.paused = {}, {}, {}, {}, False; b.home = lambda card: Path(t);  b.past = lambda: []; b.world = lambda card: ""; b.build = batch.core.switches({}); b.save = lambda: None; b.clean = lambda film: None
            b.ideas()
        self.assertEqual([r for r, _, _ in asked], ["ideas", "picker", "ideas", "picker"]); self.assertIn("nobody loses anything", asked[2][2])
        self.assertEqual(b.s["films"]["a"]["idea"]["kind"], "rise"); self.assertTrue(b.s["films"]["a"]["idea"]["id"].startswith("g."))

    def test_the_writer_is_told_why_people_act_on_the_format_and_what_the_brand_can_be_in_it(self):
        with TemporaryDirectory() as t:
            put(Path(t) / "fresh.json", dict(formats=dict(instagram=dict(A=dict(transfer=dict(driver="people take sides", job="what waits behind the door"), examples=[dict(url="u1")]))),
                coverage=dict(instagram=dict(breakout=dict(seen=[dict(url="u1", why="they write door two"), dict(url="u2", why="other")])))))
            got = S.people(Path(t), "instagram", [("fresh", "A"), ("saved", None)])
        self.assertEqual(got, dict(why_people_act_on_it="people take sides", what_the_brand_can_be_in_it="what waits behind the door", what_they_write_under_it="they write door two"))

    def test_a_large_order_is_held_against_its_other_parts(self):
        text = S.together(dict(g=(dict(format=dict(payoff="p")), 2, [dict(id="g.a", title="T")])), "taste", ["In another part of this order (kindness): Cold tea"])
        self.assertIn("(kindness): Cold tea", text); self.assertIn("more than half of the whole order", text); self.assertNotIn("OTHER PARTS", S.together(dict(g=(dict(format=dict(payoff="p")), 2, [])), "taste"))

    def test_a_film_without_words_still_gets_a_title_in_a_real_language(self):
        import batch_jobs as J
        self.assertEqual([J.written(dict(language=x)) for x in ("no words", "Hinglish", None)], ["English", "Hinglish", "English"])
        self.assertEqual([J.yes(x) for x in ("Yes, no loose ends", "yes, but it stops", "no", "Yes and no")], [True, False, False, False])

    def test_an_order_that_stops_at_the_ideas_needs_no_look_and_no_voice(self):
        import batch_rules
        with TemporaryDirectory() as t:
            put(Path(t) / "request.json", dict(stage="ideas")); cfg = {}; batch_rules.settings(Path(t), "x", cfg, {}, "en"); self.assertEqual(cfg, dict(until="ideas"))
            put(Path(t) / "request.json", dict(stage="scout"))
            with self.assertRaisesRegex(ValueError, "stops at the scout"): batch_rules.settings(Path(t), "x", {}, {}, "en")

    def test_a_set_is_never_one_kind_when_another_is_good_enough(self):
        ideas = {str(i): dict(id=str(i), kind="war" if i < 6 else "kindness") for i in range(8)}; good = dict(send=9, brand=8, story="yes")
        got = S.chosen(dict(verdicts={k: good for k in ideas}, ranking=list(ideas)), ideas, 4)
        self.assertEqual([i["kind"] for i in got].count("war"), 2)

    def test_one_in_four_is_made_and_the_picker_decides_not_a_number(self):
        ideas = {str(i): dict(id=str(i)) for i in range(20)}
        good = dict(send=9, brand=8, story="yes", repeat="new")
        verdicts = {k: dict(good) for k in ideas}
        self.assertEqual(len(S.chosen(dict(verdicts=verdicts, ranking=list(ideas)), ideas, 2)), 5)
        verdicts["0"]["send"] = 6; verdicts["1"]["brand"] = "3/10"; verdicts["2"]["story"] = "no"; verdicts["3"]["repeat"] = "repeat of 4"
        self.assertEqual([i["id"] for i in S.chosen(dict(verdicts=verdicts, ranking=list(ideas)), ideas, 2)][:3], ["0", "1", "4"])
        self.assertEqual(S.chosen(dict(verdicts={}, ranking=["1"]), ideas, 2), [], "no verdict is no yes")

    def test_the_best_story_under_the_bar_fills_a_gap_but_never_a_bad_one(self):
        ideas = {k: dict(id=k) for k in "abcd"}; row = dict(send=6, brand=7, story="yes", repeat="new")
        got = S.spare(dict(verdicts=dict(a=row, b=dict(row, send=6.5), c=dict(row, send=4), d=dict(row, story="no"))), ideas)
        self.assertEqual([i["id"] for i in got], ["b", "a", "c"], "low marks are notes: only a story that is none stays out")

    def test_the_writers_get_the_takeaway_the_ending_and_no_words_to_hide_behind(self):
        brief = dict(brand="B", facts={}, takeaway="Dinner by the fire tastes better")
        text = S.ideas(dict(platform="instagram", format=dict(how_it_works=[dict(ending="the roles flip")])), brief, "taste", 20, [])
        self.assertIn("Dinner by the fire", text); self.assertIn("the roles flip", text); self.assertIn("Write 20 ideas", text)
        self.assertIn("simple shapes", text)
        self.assertNotIn("simple shapes", S.ideas(dict(platform="instagram", format={}), brief, "taste", 5, [], drawn=False), "a bought look can show what shapes cannot")
        told = J.script(dict(platform="instagram", seconds=20, format={}), dict(kind="kindness", words="none"), brief, "taste", look="anime")
        self.assertIn("Its look: anime. Nobody speaks", told); self.assertIn("What HAPPENS is seen: want, ending", told); self.assertIn("only what others did: this story takes the time it needs", told)

    KEY = dict(questions=[dict(ask=f"q{i}", answer=f"a{i}", vital="yes" if i < 4 else "no") for i in range(1, 6)])
    LOOK = dict(watched="yes", remembered="the resort", only_words="no", too_fast="no", knows_kind="yes", faults=[], child="no", robot="no", other_brand="no", money_or_link="no", words_cut="no", name_lost="no")

    def test_nobody_marks_themself_and_every_remark_is_heard(self):
        """24 Dec: a film whose hero nobody recognised passed, because its viewer was asked "did you understand it?" and two remarks about a riddle in the first line were never passed on."""
        mark = lambda *got, **more: dict(marks={str(i): dict(got=g, instead="a tree trunk" if g == "no" else "") for i, g in enumerate(got, 1)}, **more)
        share, found = C.findings(self.KEY, mark("yes", "yes", "yes", "yes", "yes")); self.assertEqual((share, found), (1, []))
        share, found = C.findings(self.KEY, mark("no", "partly", "yes", "yes", "yes")); self.assertEqual(share, .5); self.assertTrue(found[0].startswith(C.LOST)); self.assertIn("a tree trunk", found[0])
        share, found = C.findings(self.KEY, mark("partly", "yes", "yes", "no", "yes")); self.assertEqual((round(share, 2), [x.startswith(C.PARTLY) for x in found]), (.83, [True, True]), "not broken, and still told")
        said = [dict(about="the first question", second="2", kind="unclear", again="yes"), dict(about="too slow", kind="dull", again="no"), "junk", dict(about="")]
        found = C.findings(self.KEY, mark(*["yes"] * 5, remarks=said))[1]
        self.assertEqual(found, [f"{C.AGAIN}, unclear: the first question (at 2 s)", "The viewer, dull: too slow"])
        self.assertFalse(C.marked(self.KEY, mark("yes", "yes")), "a question without a mark was not marked"); self.assertFalse(C.marked(self.KEY, None))
        import batch_judge as V
        self.assertTrue(V.broken([C.LOST + ": x"])); self.assertFalse(V.broken([C.PARTLY + ": x", C.AGAIN + ", unclear: x"]))

    def seen_by(self, looks):
        """Viewers who open the files or do not. Returns what each was told and what came out."""
        told, left = [], list(looks)
        class Desk:
            brief = {}
            def run(self, role, who, prompt, **k): told.append((prompt, k.get("folder"))); return f"viewer {len(told)}", "s"
            def ask(self, role, who, prompt, need, **how): return dict(answers={}) if role == "viewer answers" else left.pop(0)  # noqa: the stranger says nothing at all
        b = Desk(); b.jobs = b
        with TemporaryDirectory() as temp, patch.object(C, "glimpses", lambda *a, **k: ["seen-1.jpg", "heard.md"]):
            try: return told, W.stranger(b, dict(slot="a", key=self.KEY, beats=[]), "v", temp, dict(clip=["clip-1.jpg"], buttons=[]), "")
            except J.Fault as error: return told, error

    def test_an_empty_answer_never_counts_as_no(self):
        self.assertTrue(W.answered(self.LOOK)); self.assertFalse(W.answered(self.LOOK, "a photo"), "the place was asked and not answered")
        self.assertFalse(any(W.answered(x) for x in (dict(self.LOOK, child=""), dict(self.LOOK, robot=None), {k: v for k, v in self.LOOK.items() if k != "faults"}, None)))
        self.assertIn("asked twice", str(self.seen_by([dict(self.LOOK, child="")] * 2)[1]))

    def test_a_viewer_who_saw_nothing_gives_no_verdict_and_another_one_watches(self):
        blind = dict(self.LOOK, watched="no")
        told, got = self.seen_by([blind, self.LOOK]); self.assertEqual((len(told), got[0]), (2, "viewer 2")); self.assertIn("seen-1.jpg", told[0][0], "the files are named: a viewer cannot list a folder")
        self.assertNotIn("batch", str(told[0][1]), "the folder tells nothing about the film")
        self.assertIn("says nothing about the film", str(self.seen_by([blind, blind])[1]))

    def test_the_stranger_never_reads_what_the_script_calls_things(self):
        asked = []
        class Desk:
            brief, lang, lanes, build, up = dict(facts={}, language="Hinglish"), "hi", 2, dict(readers=[]), None; every, run = J.Jobs.every, lambda self, role, who, prompt, **k: asked.append(prompt) or ("told", "s")
            def ask(self, role, who, prompt, need, **how):
                if role == "key": return dict(scripts=dict(a=dict(TestKey, camera=["a brown block", "a grey ball"])))
                if role == "truth": return dict(scripts=dict(a=dict(unsupported="no", banned="no", same="yes", problem="")))
                if role == "marker": return dict(scripts={one: dict(marks={str(i): dict(got="yes") for i in range(1, 6)}, remarks=[]) for one in who.split(",")})
                asked.append(prompt); return dict(answers=dict(finished="yes", send="my brother", comment=""))
        TestKey = self.KEY; b = Desk(); b.jobs = b
        film = dict(slot="a", fixes=0, idea=dict(ending="e", subject="a promise on legs"), beats=[dict(say="Chalo", voice="x", show="PAKKA, the promise, stands up", feel="plain"), dict(say="", show="DEKHTE, the excuse, grows", feel="turn", written="Dekhte hain")])
        got = W.scripts(b, [film])["a"]
        self.assertEqual((got["found"], got["sent"], film["understood"]), ([], True, 1)); self.assertNotIn("PAKKA", "".join(asked)); self.assertNotIn("excuse", "".join(asked))
        self.assertTrue(all(x in asked[0] for x in ("a brown block", '"Chalo"', 'written over the picture: "Dekhte hain"')))

    def test_advice_is_mended_or_gets_a_reason(self):
        import batch_judge as V
        class Desk:
            taste, brief, build = "warm", {}, {}
            def ask(self, role, who, prompt, need, **how): self.prompt = prompt; return dict(mend=["2", "9"], left={"1": "the joke needs it"})
        b = Desk(); b.jobs = b; film = dict(slot="a", idea={}, answered=["did it"]); told = ["The viewer, dull: x", f"{C.AGAIN}, unclear: y"]
        self.assertEqual(V.weigh(b, film, told, True), told[1:]); self.assertEqual(film["why_left"], {told[0]: "the joke needs it"})
        self.assertEqual(V.weigh(b, film, told, False), []); self.assertIn("No reason was given", film["why_left"][told[1]])
        self.assertIn("WHY IT STAYED: the joke needs it", V.reasons(film, dict(found=told, sent=True))[0]["text"]); self.assertEqual(V.weigh(b, film, [], True), [])

    def test_a_story_nobody_gets_from_its_pictures_gets_a_narrator(self):
        import batch_judge as V
        b = SimpleNamespace(brief=dict(language="Hinglish"), note=lambda *a, **k: None)
        for fixes, found, words in ((0, [C.LOST], "none"), (1, [C.LOST], "told"), (1, [C.PARTLY], "none")):
            film = dict(slot="a", fixes=fixes, idea=dict(words="none", title="t")); V.give_a_voice(b, film, found); self.assertEqual(film["idea"]["words"], words)
        film = dict(slot="a", fixes=1, idea=dict(words="none", title="t")); V.give_a_voice(SimpleNamespace(brief=dict(language="no words"), note=b.note), film, [C.LOST]); self.assertEqual(film["idea"]["words"], "none")

    def test_a_question_nobody_answered_is_no_verdict(self):
        """24 Dec: strangers left out "did it finish?", the silence was read as no, and a good story was thrown away for it."""
        import batch_clear as C, batch_view as W, batch_judge as V
        k = dict(questions=[dict(ask="Who?", answer="A duck", vital="yes")]); asked = []
        self.assertIn('"finished":"..."', C.ask(k)); self.assertEqual(C.silent(k, {"1": "a duck", "finished": " "}), ["finished", "send", "comment"])
        class Desk:
            def ask(self, role, who, prompt, need, **how): asked.append(prompt); return dict(answers={"1": "a duck"} if len(asked) == 1 else {"1": "later", "finished": "yes", "send": "my cousin"})
        said = W.replies(SimpleNamespace(jobs=Desk()), "viewer answers", dict(slot="x", key=k)); self.assertEqual(said, {"1": "a duck", "finished": "yes", "send": "my cousin"}); self.assertIn("left these out", asked[1])
        self.assertEqual([W.stopped(x) for x in ({}, dict(finished=""), dict(finished="yes"), dict(finished="No, it just stops"), dict(finished="No idea"), dict(finished="not sure"))], [False, False, False, True, False, False])
        self.assertIsNone(W.sends({})); self.assertTrue(W.sends(dict(send="my cousin"))); self.assertFalse(W.sends(dict(send="nobody", comment="nothing")))
        self.assertEqual((V.heard([], None), V.heard([], True), V.heard([], False)), ([], [], [V.NOBODY]))

    def test_the_music_never_stops_under_a_word(self):
        sys.path.insert(0, str(ROOT / "studio-kit")); import numpy as np, sound
        voice = np.zeros(sound.SR * 10); voice[sound.SR * 2:sound.SR * 5] = .3
        self.assertEqual(sound.settled([["warm", 0], ["none", 4.5]], voice), [["warm", 0.0], ["none", 5.15]]); self.assertEqual(sound.settled([["warm", 0], ["none", 6]], voice)[1][1], 6.0)
        self.assertEqual(sound.settled("warm", voice), "warm")


if __name__ == "__main__":
    unittest.main()
