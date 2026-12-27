"""The switch "upstream": what is settled before anything is drawn. Off: every prompt is letter for letter what it was. No provider, player, video or real state."""
import hashlib, json, sys, unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import support
from support import core, put, read
import batch, batch_judge as V, batch_captions, batch_clear as C, batch_film as F, batch_jobs as J, batch_mend, batch_post, batch_remarks as M, batch_report, batch_story as S, batch_upstream as U, batch_view as W, trial, voice

BRIEF = dict(brand="Fresh", product_kind="toothpaste", product_action="Brush twice a day", audience="people who drink coffee", language="Hinglish", takeaway="It tastes of ginger", campaign_goal="comments",
             timely_hook="wedding weeks", no_go=["dentists in white coats"], facts=dict(f1=dict(statement="It tastes of ginger"), f2=dict(statement="A winter box")), assets=dict(tube=dict(type="clip", shows="the real tube")))
CARD = dict(platform="instagram", seconds=20, format=dict(hook="h", payoff="p"))
IDEA = dict(id="a", title="T", subject="s", want="a man wants tea", turn="t", ending="he smiles again", brand_job="it is the prize", fact="f1", kind="choice", words="told", comment="team chai", first_picture="a tube on a throne", lands_on="tube", only_here="o1")
BEATS = [dict(say="Ek", voice="एक", show="one"), dict(say="", written="Two words here", show="two"), dict(say="Do", voice="दो", show="three"), dict(say="", show="four")]
KEY = dict(questions=[dict(ask="q", answer="a", vital="yes")], camera=["one", "two", "three", "four"])
# The prompts as they were on 25 Dec 2026, before this switch existed (script: with the words of step 05 on what a film may land on; titles and posts: since step 09 they name the titles of the brand, not only of the order; ideas and script: since step 15 only what hurts is called a hard line). A change that is meant changes these too, and says so in its step.
OLD = dict(ideas="2a1988dc98f6d408", pick="c3c5df189928cef3", script="1bb8bbe11eab30d9", truth="04420276cb8f8b3b", together="9bdb6f8ea726bbf8", titles="db45c96053765a4d", posts="8d2c30e8a31ee4da", ask="5df4fda2e09d584c")


def prompts(up=None):
    more = dict(up=up) if up else {}
    return dict(ideas=S.ideas(CARD, BRIEF, "TASTE", 4, [], "WORLD", lessons="L", **more), pick=S.pick(CARD, [IDEA], "TASTE", 1, **more), together=S.together(dict(g=(CARD, 1, [IDEA])), "TASTE", ["x"], **more),
                script=J.script(CARD, IDEA, BRIEF, "TASTE", "N", "WORLD", "hi", clips=dict(tube=dict(shows="the real tube")), **more), truth=J.truth([dict(id="a")], "Careful.", **more),
                titles=J.titles([dict(id="a")], BRIEF, ["x"], **more), posts=J.posts([dict(id="a")], BRIEF, ["x"], **more), ask=C.ask(KEY))


class Prompts(support.Base):
    def setUp(self):
        super().setUp(); self.root = self.d.parents[1] / "runs/up"; self.root.mkdir(parents=True)
        put(self.root / "brief-more.json", dict(only_here=[dict(id="o1", what="the ginger bite", shown_by="tube"), dict(what="the red cap", shown_by="nothing"), dict(id="x")], weeks=dict(f2={"from": "11-01", "to": "02-15", "why": "the box is sold"}, f9={"from": "1", "to": "2"})))
        self.up = U.Up(self.root, BRIEF, dict(instagram=dict(tube=dict(shows="the real tube"))), today=date(2026, 12, 25))

    def test_with_the_switch_off_every_prompt_is_letter_for_letter_what_it_was(self):
        self.assertEqual({k: hashlib.sha256(v.encode()).hexdigest()[:16] for k, v in prompts().items()} | dict(script=hashlib.sha256(prompts()["script"].replace(J.SPOKEN, "").replace(J.SPREAD, "").replace(J.POINT, "").encode()).hexdigest()[:16]), OLD, "only three lines are new: the narrator says every line, the real clips are spread, and the one thing a film lives from gets its room")

    def test_the_goal_the_takeaway_and_the_one_thing_reach_the_three_writers(self):
        got = prompts(self.up)
        for name in ("ideas", "pick", "script"):
            for word in ("comments: people write under it", "It tastes of ginger", "the ginger bite", "a real shot shows it: tube"): self.assertIn(word, got[name], name)
        self.assertIn("wedding weeks", got["ideas"]); self.assertIn("It holds now", got["ideas"]); self.assertIn("dentists in white coats", got["truth"])
        self.assertIn('What only this brand has and this film carries: the ginger bite', got["script"]); self.assertIn('"touches":[]', got["script"]); self.assertIn("Put the nearest rival in its place", got["script"])
        self.assertFalse([k for k in got if "{" + "up" in got[k]])

    def test_the_new_lines_of_an_idea_are_asked_for_and_reach_every_reader(self):
        got = prompts(self.up); form = got["ideas"].split("Shape:")[-1]
        for word in ('"first_picture"', '"lands_on"', '"only_here"', '"names"', "letter for letter"): self.assertIn(word, form)
        self.assertIn('"stop":0,"write":"","rival"', got["pick"]); self.assertIn("a tube on a throne", got["together"]); self.assertIn("team chai", got["together"]); self.assertIn("A habit, not a rule", got["together"]); self.assertNotIn("a tube on a throne", prompts()["together"])
        self.assertFalse(S.missing({k: v for k, v in IDEA.items() if k not in ("first_picture", "lands_on", "comment", "only_here")}), "an idea is never dropped for an empty new line")
        for name in ("ideas", "pick", "script", "titles", "posts", "truth", "together"): self.assertNotIn(chr(0x2014), got[name])

    def test_a_slip_in_the_runs_own_page_is_told_and_stops_nothing(self):
        self.assertEqual([o["shown_by"] for o in self.up.only], ["tube", "no clip"]); self.assertEqual(len(self.up.wrong), 3); self.assertEqual(list(self.up.weeks), ["f2"])
        row = {"from": "11-01", "to": "02-15"}; self.assertEqual([U.now_true(row, date(2026, m, 1)) for m in (12, 2, 3, 10)], [True, True, False, False]); self.assertFalse(U.now_true({"from": "2025-11-01", "to": "2026-02-01"}, date(2026, 12, 1)))
        (self.root / "brief-more.json").unlink(); told = U.advice(self.root, BRIEF); self.assertIn("nothing waits for it", told["only_here"]); self.assertEqual(told["films_are_for"], dict(goal="comments", takeaway="It tastes of ginger")); self.assertEqual(U.Up(self.root, BRIEF).only, [])
        (self.root / "brief-more.json").write_text("{", encoding="utf-8"); self.assertIn("cannot be read", U.more(self.root, BRIEF)[1][0])

    def test_names_stay_with_a_setting_and_a_series_goes_on_from_its_film(self):
        home = self.root / "setting"; home.mkdir(); f = dict(slot="a", idea=dict(names={"the old man": "Bittu", "the cat": "Rani"})); put(home / "people.json", {"the old man": "Kaku"})
        b = NS(up=self.up, cfg=dict(purpose="test"), cards=dict(a=CARD), home=lambda card: home); U.keep_names(b, [f]); self.assertEqual(U.people(home), {"the old man": "Kaku"}, "a test names nobody")
        b.cfg = {}; U.keep_names(b, [f]); self.assertEqual(U.people(home), {"the old man": "Kaku", "the cat": "Rani"}); self.assertIn("the cat: Rani", S.ideas(CARD, BRIEF, "", 1, [], up=self.up, home=home))
        old = self.root.parent / "old"; put(old / "batch/state.json", dict(films={"ig-01": dict(idea=IDEA)})); put(old / "brief.json", BRIEF); cfg = dict(series_from="old/ig-01")
        with patch.object(batch, "cards", lambda root: {"ig-01": dict(name="kind")}):
            got = U.series(self.root.parents[1], cfg, "Fresh"); self.assertEqual((got["name"], got["idea"]["want"]), ("kind", "a man wants tea")); self.assertRaisesRegex(ValueError, "another brand", U.series, self.root.parents[1], cfg, "Other")
        self.assertRaisesRegex(ValueError, "RUN/SLOT", U.series, self.root.parents[1], dict(series_from="old/ig-07"), "Fresh"); self.up.series = got; self.assertIn("THESE FILMS ARE A SERIES", self.up.ideas("instagram"))
        with self.assertRaisesRegex(ValueError, "upstream"): U.of(NS(build=core.switches({}), cfg=cfg))
        self.assertIsNone(U.of(NS(build=core.switches({}), cfg={})))


class Strangers(unittest.TestCase):
    TIMED = [dict(b, n=i + 1, start_s=2.0 * i, end_s=2.0 * i + 2, feel="plain") for i, b in enumerate(BEATS)]

    def test_what_two_say_goes_to_the_mending_and_what_one_says_into_the_report(self):
        many, alone = U.length(self.TIMED, [dict(over="2", spare="3"), dict(over="picture 2", spare="3, 4"), dict(over="4", spare="none"), None])
        self.assertEqual([n for n, _ in many], [2, 2]); self.assertIn("already over after beat 2", many[0][1]); self.assertIn("would not miss this beat: \"Do\"", many[1][1]); self.assertEqual(alone, ["one of 4 would not miss 6 to 8 s"])
        one = M.record(many[0][1], self.TIMED, said_by=2); self.assertEqual((one["beat"], one["from_s"], one["said_by"]), (3, 4.0, 2)); import batch_judge as V; self.assertFalse(V.broken([one]))
        self.assertEqual(U.length(self.TIMED, [dict(over="1")]), ([], ["for one of 1 the story was over at 2 s of 8"])); self.assertEqual(U.length(self.TIMED, [{}, dict(over="all of it", spare="")]), ([], []))

    def told(self, readers, up, fixes=0):
        asked, marked = [], []
        class Desk:
            brief, lang, lanes, build = dict(BRIEF, language="English"), "en", 2, dict(readers=readers); every = J.Jobs.every
            def run(self, role, who, prompt, **k): asked.append(prompt); return "told", "s"
            def ask(self, role, who, prompt, need, **how):
                if role == "key": return dict(scripts=dict(a=KEY))
                if role == "truth": return dict(scripts=dict(a=dict(unsupported="no", banned="no", same="yes", problem="")))
                if role == "marker": marked.append(prompt); return dict(scripts={x: dict(marks={"1": dict(got="yes")}, remarks=[]) for x in who.split(",")})
                asked.append(prompt); return dict(answers={"1": "x", "finished": "yes", "send": "my brother", "comment": "ha", "over": "2", "spare": "none"})
        b = Desk(); b.jobs = b; b.up = up; film = dict(slot="a", fixes=fixes, idea=IDEA, beats=self.TIMED); return film, W.scripts(b, [film])["a"], asked, marked

    def test_one_of_three_gets_the_pictures_without_the_voice(self):
        film, got, asked, _ = self.told(["mute_retell"], None); first = [x for x in asked if "lying on your bed" in x]; mute = [x for x in first if "sound of your phone is off" in x]
        self.assertEqual((len(first), len(mute)), (3, 1)); self.assertNotIn("a voice says", mute[0]); self.assertIn("Two words here", mute[0]); self.assertEqual(film["muted"], dict(told="told", share=1.0)); self.assertEqual(got["found"], [])
        self.assertNotIn("muted", self.told([], None)[0]); self.assertNotIn("muted", self.told(["mute_retell"], None, fixes=1)[0])

    def test_strangers_say_where_it_was_over_only_with_the_switch_on(self):
        up = object.__new__(U.Up); up.brief = {}
        film, got, asked, marked = self.told([], up); self.assertEqual(sum("Where was the story over for you?" in x for x in asked), 3); self.assertIn("already over after beat 2", M.text(got["found"][0])); self.assertNotIn('"over"', marked[0]); self.assertEqual(film["alone"], [])
        film, got, asked, _ = self.told([], None); self.assertFalse([x for x in asked if "Where was the story over" in x]); self.assertEqual(got["found"], []); self.assertNotIn("alone", film)


class Rest(support.Base):
    def test_the_hook_reaches_whoever_draws_the_first_beat(self):
        got = U.handed(dict(hook="why is he hiding it", muted=dict(told="a man hides", share=.5))); self.assertIn("why is he hiding it", U.opening(got)); self.assertIn("a man hides", U.opening(got)); self.assertEqual((U.handed({}), U.opening({})), ({}, ""))

    def test_a_caption_keeps_a_phrase_whole_and_off_it_is_what_it_was(self):
        cut = lambda t, lang: [" ".join(t.split()[i] for i in g) for g in batch_captions.groups(t.split(), lang)]
        self.assertEqual(cut("So he put the whole kitchen into one small bag", "en"), ["So he put", "the whole kitchen", "into one small bag"]); self.assertEqual(cut("Papa ne poore ghar ka saaman jeep mein daal diya.", "hi"), ["Papa ne", "poore ghar ka saaman", "jeep mein daal diya."])
        self.assertIn("of Sunny The Garden", cut("The old man of Sunny The Garden never saw the sea before.", "en")); self.assertEqual(cut("Extraordinarily", "en"), ["Extraordinarily"])
        words = "So he put the whole kitchen into one small bag, and left.".split(); line = [(w, 0, 6) for w in words] + [("Later", 7, 8)]; times = [i * .5 for i in range(len(words))] + [7.0]
        new, old = voice.captions(line, times, "en"), voice.captions(line, times); self.assertEqual([w for c in new for w, _ in c["w"]], [w for c in old for w, _ in c["w"]]); self.assertNotEqual([len(c["w"]) for c in new], [len(c["w"]) for c in old])
        self.assertTrue(all(a["b"] <= b["a"] for a, b in zip(new, new[1:]))); self.assertEqual(new[-1]["w"], [["Later", 210]])

    def test_the_narrator_says_every_line_of_a_narrated_film(self):
        told = [dict(say="", written="photo lene wala kabhi photo mein nahi hota"), dict(say="Is trip pe")]
        self.assertIn("only written", V.unspoken(told)); self.assertEqual(V.unspoken(told[:1]), "", "a film without a narrator may write"); self.assertEqual(V.unspoken([dict(say="", written="Mummy ka cup"), told[1]]), "", "a name or a label may stand there")
        words = lambda w: J.script(CARD, dict(IDEA, words=w), BRIEF, "", "", "", "en"); self.assertIn(J.SPOKEN, words("told")); self.assertIn(J.SPOKEN, words("few")); self.assertNotIn(J.SPOKEN, words("none"))

    def test_written_words_stand_long_enough_to_be_read(self):
        beat = [dict(say="", show="x", written="one two three four five six", seconds=1), dict(say="", show="y", seconds=1)]
        self.assertEqual(F.timed(beat, [None, None])[0]["end_s"], 1.0); self.assertGreaterEqual(F.timed(beat, [None, None], True)[0]["end_s"], 2.2)
        timed = F.timed(beat, [None, None], True)
        for on in (False, True):
            F.voice(self.d, timed, [None, None], "x", "en", **(dict(sense=True) if on else {})); caps = read(self.d / "voice.json")["caps"]
            slow = all((c["b"] - c["a"]) / 30 >= len(c["w"]) / 3 - .07 for c in caps); self.assertEqual(slow, on, caps)

    def test_held_captions_change_only_the_written_lines_of_a_finished_film(self):
        import batch_tools as T
        beats = [dict(say="", written="one two three four five six", start_s=0, end_s=3), dict(say="hello", start_s=3, end_s=5)]; old = dict(caps=[dict(a=3, b=20, w=[["one", 3]], who="N"), dict(a=95, b=120, w=[["hello", 95]], who="N")], by="x")
        put(self.d / "voice.json", old); (self.d / "voice.wav").write_bytes(b"w"); room = self.d / "room"; room.mkdir(); T.held(self.d, room, beats, "en"); new = read(room / "voice.json")
        self.assertEqual(new["caps"][-1], old["caps"][-1]); self.assertEqual([w for c in new["caps"][:-1] for w, _ in c["w"]], "one two three four five six".split()); self.assertGreater(new["caps"][-2]["b"], 80); self.assertEqual(read(self.d / "voice.json"), old, "the film's own voice stays")
        with self.assertRaisesRegex(ValueError, "no written line"): T.held(self.d, room, beats[1:], "en")

    def test_the_posting_text_gets_a_cover_and_a_line_to_pin(self):
        film = dict(title="T", seconds=20, beats=[dict(show="s", say="", written="Kaun hai yeh", start_s=0, end_s=3)], hook="who is he"); row = dict(title="T", description="d", cover=dict(second="99", words="one two three four five six"), first_comment="Chai \u2014 or coffee?")
        got = batch_post.tidy(row, film, True); self.assertEqual((got["cover"], got["first_comment"]), (dict(second=19.9, words="one two three four five"), "Chai, or coffee?")); self.assertEqual(set(batch_post.tidy(row, film)), {"title", "description", "hashtags"})
        self.assertEqual(U.posted(dict(cover="x"), film), {}); self.assertEqual((U.to_post(film)["first_words"], U.to_post(film)["hook"]), ("Kaun hai yeh", "who is he"))

    def test_the_report_and_the_record_say_what_was_settled(self):
        doc = dict(seconds=11, spoken_words=0, first_picture="a kitten in a tree suit", scenes=[dict(spoken="none")]); film = dict(slot="a", seconds=35.0, beats=[dict(say="Ek do teen", show="a bus full of bags", end_s=35)], idea=IDEA, touches=["water"], alone=["one of 3 would not miss 2 to 4 s"])
        up = NS(only=[dict(id="o1", what="the ginger bite")], wrong=[]); b = NS(up=up, brief=BRIEF, cards=dict(a=dict(CARD, sources=["u"])))
        with patch.object(U, "seen", lambda url: doc):
            text = "\n".join(U.report(b, [film])); self.assertIn("35 s against 11, narrated against wordless, first picture: \"a bus full of bags\" against \"a kitten in a tree suit\"", text)
            for word in ("only here: the ginger bite", "touches: water", "would not miss", "comments. It tastes of ginger"): self.assertIn(word, text)
            self.assertEqual(U.engine("u"), dict(seconds=11, spoken_words=0, first_picture="a kitten in a tree suit"))
        self.assertEqual(U.record(b, film), dict(only_here="the ginger bite", touches=["water"])); b.up = None; self.assertEqual((U.record(b, film), U.report(b, [film])), ({}, []))
        self.assertEqual((U.spoken(dict(scenes=[dict(spoken="hello there"), dict(spoken="No speech")])), U.spoken({})), (2, None))


    def test_a_clip_watched_anew_tells_how_it_is_made_only_when_asked(self):
        import watch
        full = {k: "x" for k in watch.SHAPE["required"]}; full.update(by="x", seconds=9, rounds=1, speech="captions", scenes=[dict(spoken="hello dear friend"), dict(spoken="unclear")]); asked = []
        def reader(source, model, engine=False): asked.append(engine); return dict(full, **(dict(first_picture="a cat", sound_kind="music", camera="fixed") if engine else {}))
        with patch.object(watch, "OUT", self.d), patch.object(watch, "read_local", reader), patch.object(watch, "name", lambda s: s), patch.object(watch, "top_comment", lambda s: "me every monday"), patch.object(watch, "usual", lambda: False):
            watch.watch("one"); watch.watch("two", engine=True); one, two = read(self.d / "one.json"), read(self.d / "two.json")
            self.assertEqual(asked, [False, True]); self.assertNotIn("camera", one); self.assertNotIn("spoken_words", one); self.assertEqual((two["spoken_words"], two["first_picture"], two["top_comment"]), (3, "a cat", "me every monday"))
        self.assertEqual(watch.wanted(False), (watch.PROMPT, watch.SHAPE)); self.assertTrue(watch.wanted(True)[0].startswith(watch.PROMPT)); self.assertEqual(watch.wanted(True)[1]["required"], watch.SHAPE["required"], "an empty new field never makes a clip unwatched")


if __name__ == "__main__":
    unittest.main()
