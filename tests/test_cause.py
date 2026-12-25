"""Where the cause of a remark sits, and who mends it ("build": {"route": true}). The remarks are real ones of the photo film and the tea film, and made-up ones about products."""
import json, shutil, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0, str(Path(__file__).resolve().parent))
import support
from support import core, put, read
import batch_cause as W, batch_judge as V, batch_landing as L, batch_play as P, batch_remarks as M, batch_round as R

BEATS = [dict(n=1, start_s=0, end_s=4, say="", written="photo lene wala kabhi photo mein nahi hota", show="a"), dict(n=2, start_s=4, end_s=7.6, say="Sab", show="b"), dict(n=3, start_s=7.6, end_s=13.5, say="Bas", show="c"),
         dict(n=4, start_s=13.5, end_s=19, say="", show="d"), dict(n=5, start_s=19, end_s=25, say="Is", show="e"), dict(n=6, start_s=25, end_s=31.8, say="Aur", show="f")]
A = M.C.AGAIN
REAL = [
    ("figures", f"{A} (3 of 3 saw it): The holding hand is built from separate flat rounded strips and a loose thumb on a straight tube, so it never closes around the phone or joins a body. Where: Beats 2 and 3, phone close-ups, 3.5 to 11 s. Do: Redraw it as one joined hand with a single outline, palm behind the phone"),
    ("staging", f"{A} (3 of 3 saw it): When the view widens, the phone and its long arm rise from the bottom edge with no visible owner, beside and partly over the bearded man. Where: Beat 3, 11.5 to 12.5 s. Do: Keep the mother's shoulder"),
    ("caption", f"{A} (3 of 3 saw it): The opening sentence is shown in two pieces, the first gone within half a second, so the half that stays ('photo mein nahi hota') sits on screen before anyone knows who it is about. Where: Beat 1, opening caption, 0 to 4 s. Do: Cut the opening caption"),
    ("length", f"{A} (3 of 3 saw it): The wordless walk to the jeep runs long while the one new fact, that she is setting a timer, rests on a tiny tap, a tiny light and a soft beep. Where: Beat 4 into beat 5, 14 to 21 s. Do: Cut most of the walk"),
    ("figures", f"{A} (2 of 3 saw it): Everyone is built on the same smooth doll body and near the same size, so ages and family roles hang on hair colour and on what the voice says. Where: All beats with the family, 0 to 32 s. Do: Give the mother a little grey"),
    ("staging", "The viewer: The voice speaks of the people from outside and also speaks as one of them, with no face on screen visibly saying the words. Where: Spoken lines, 4 to 32 s. Do: Have one clearly single narrator"),
    ("staging", "The viewer: His shut eyes are small in a group of four and go with a wide smile, so they can pass for a happy squint and the line about them has no clear owner. Where: Beat 7, 25 to 32 s. Do: Draw his eyes as plainly shut"),
    ("staging", "The viewer: The sign lettering is large, flat and sharp compared with the scene and sits close above the heads, so it looks like a title pasted over the picture and crowds the people. Where: Beats 1, 5, 6 and 7, gate sign. Do: Make the lettering smaller"),
    ("caption", 'Picture fault, over before the viewer understood it, give it more time: The first words, "photo lene wala kabhi" at 0s, were gone before I caught them.'),
    ("figures", "Picture fault at 1.5 s: The three stacked, pointed bushes in the foreground look like three poop emoji heaps, and they stay there in most of the cabin shots up to 14.5s."),
    ("length", f"{A}, dull: Got a bit itchy during the story (at 15 s)"),
    ("join", f"{A}, other: At the end it suddenly turns into a real video of the resort, and only then did they see it was an ad (at end s)"),
    ("join", "The viewer, other: It suddenly turns from the cartoon into a real video of the resort, and only then did they see it was an ad"),
    ("join", "The viewer, leaves: Would swipe when the real shots came (at 31 s)"),
    ("staging", f"{A}, dull: Got a bit bored while the people were tiny and shuffling about (at 19 to 24 s)"),
    ("staging", f"{A}, unclear: Not sure who the man in the blue striped shirt and the woman in the yellow kurti are to him"),
    ("staging", "Picture fault at 2.5 s: His stretched-out hand lands on the chest of the woman, so it looks like he is touching her there (2 to 4 s)."),
    ("length", "Picture fault, over before the viewer understood it, give it more time: At 15 to 16.2s the man quietly tips his bad chai into the pot and I missed that joke completely."),
    ("figures", "The viewer, looks wrong: Her dress looks like it has holes (at 6 s)"), ("staging", "The viewer, unclear: I did not see who took the photo (at 12 s)"),
    ("figures", "Picture fault at 4.5 s: The big pointed bush beside him is stacked in rounded coils with a dark outline and looks like a giant poop emoji; the same bushes show from 0 to 8 s and again at 15 to 18.5 s."),
    ("staging", "Picture fault at 25.5 s: A very long, stretched green arm reaches across the framed photo and covers the faces, like rubber, with no clear reason."),
    ("staging", f"{A} (2 of 3 saw it): A giant hand with no visible owner fills the edge of the opening picture and looks like a random thumbs up. Where: Beat 1, 0 to 5 s. Do: Join the hand"),
    ("figures", f"{A} (2 of 3 saw it): Every hand is drawn as a smooth round ball without fingers, so it looks like a mitten or a blob. Where: Beat 1, 0 to 5 s. Do: Draw fingers"),
    ("staging", "Picture fault at 3 s: The man behind the table looks odd"),
    ("length", f"{A} (3 of 3 saw it): Waving in, standing and smiling run for several wordless seconds with little new happening. Where: Beat 4, 14 to 19 s. Do: Shorten it"),
    ("staging", f"{A} (3 of 3 saw it): The bushes swallow his body so fast that only a raised arm with a phone is left, which looks like a man sitting low on the grass. Where: Beat 2, 5 to 7 s. Do: Draw it wider"),
    ("staging", f"{A} (3 of 3 saw it): The first shot gives no sign that we are looking through his camera or whose hand it is, so the line about the one missing from the photo falls flat. Where: Beat 2, 4 to 5 s. Do: x"),
    ("caption", "The viewer, unclear: the words at the start were gone before I could read them"), ("join", "The viewer: it suddenly turns into live action (at 29 s)"), ("staging", "The viewer, unclear: At the end I still did not see who took the photo"),
    ("figures", "The viewer: three bushes read as something rude (at 1.5 s)"),
    ("figures", "Picture fault at 1.5 s: Three bushes at the side look like something rude"),
]
GOODS = [dict(n=1, start_s=0, end_s=3, say="", written="Two minutes left", show="a lid"), dict(n=2, start_s=3, end_s=6, say="", show="a lid is turned"), dict(n=3, start_s=6, end_s=9, say="It holds.", show="it hangs upside down")]
MADE_UP = [("caption", "The viewer, unclear: I could not read it in time (at 1 s)"), ("length", "The viewer, dull: Turning the lid took for so long that I scrolled on (at 4 s)"), ("staging", "The viewer, unclear: The bottle hides what is in the hand (at 7 s)"),
           ("join", "The viewer, other: Then there is a real clip of a kitchen, that felt like an advert"), ("staging", "The viewer, dull: So slow, get on with it (at 7 s)"), ("staging", "The wordless box with a single outline is confusing (at 4 s)")]


class Causes(unittest.TestCase):
    def test_each_real_remark_goes_where_its_cause_sits(self):
        for beats, rows, end, long in ((BEATS, REAL, 31.83, 34.9), (GOODS, MADE_UP, 9, 12)):
            for want, x in rows:
                with self.subTest(x[:90]): self.assertEqual(W.cause(x, beats, end, long), want)
        self.assertEqual(W.cause(REAL[11][1], BEATS), "staging", "a film that lands on nothing has no join"); self.assertEqual({x["sits_in"] for x in W.sort([REAL[3][1], REAL[0][1]], BEATS, drawer="stage")}, {"staging"}); self.assertEqual([x["sits_in"] for x in W.sort([REAL[3][1], REAL[0][1]], BEATS, drawer="scene")], ["staging", "figures"], "a coder may not touch a kept stage")

    def test_the_shot_writer_may_hand_a_remark_on(self):
        rows = W.sort(["The viewer, unclear: a (at 6 s)", "The viewer, unclear: b (at 15 s)"], BEATS)
        got = W.handed_on(rows, [dict(n=2, cause="length", answer="the beat is too short"), dict(n=1, answer="done"), dict(n=9, cause="join"), dict(n=1, cause="weather"), "x"])
        self.assertEqual([(M.text(x), x["sits_in"]) for x in got], [(M.text(rows[1]), "length")])


class Menders(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.home, True); (self.home / "runs").mkdir(); (self.home / "stage").mkdir(); self.asked, self.notes, self.spoken = [], [], []
        def ask(role, who, prompt, need, **k): self.asked.append(role); return dict(written="Photo mein nahi hota", fine="yes", problem="")
        self.b = NS(brief=dict(brand="B"), root=self.home / "runs", dir=self.home, cfg={}, up=None, build=core.switches(dict(build=dict(route=True))), clips=dict(instagram=dict(pool=1, lawn=1)), jobs=NS(ask=ask), note=lambda f, **k: self.notes.append(k), lock=__import__("threading").RLock())
        self.film = dict(slot="a", platform="instagram", title="T", beats=json.loads(json.dumps(BEATS)), landed=True, lands_on="lawn")

    def go(self, *rows, way=None):
        return W.mend(self.b, self.film, way, self.home / "stage", W.sort(rows, self.film["beats"], 31.83, 34.9), lambda: self.spoken.append(1))

    def test_words_that_went_too_soon_cost_no_drawing_job(self):
        self.assertEqual(self.go(REAL[8][1]), (True, {}, [])); self.assertEqual((self.asked, self.film["held"], len(self.spoken)), ([], True, 1))
        self.assertEqual(self.go(REAL[8][1]), (True, {}, [])); self.assertEqual((self.asked, self.film["beats"][0]["written"], len(self.spoken)), (["line again", "new line true"], "Photo mein nahi hota", 2))
        got = self.go(REAL[8][1]); self.assertEqual((got[:2], len(got[2])), ((False, {}), 1)); self.assertEqual(W.sort([REAL[8][1]], self.film["beats"], film=self.film)[0]["sits_in"], "staging", "after that a redraw may try"); self.assertIn("tried: the written words stand", self.film["why_left"][REAL[8][1]]); self.assertEqual(len(self.spoken), 2)

    def test_a_sudden_end_is_landed_the_softer_way_then_on_a_better_clip(self):
        put(self.home / "runs/brief-more.json", dict(clip_order=["pool", "lawn"])); self.assertEqual(L.way(self.b, self.film), "today")
        self.assertTrue(self.go(REAL[11][1])[0]); self.assertEqual(L.way(self.b, self.film), "lead"); self.assertFalse(self.go(REAL[11][1])[0], "one new landing")
        other = dict(self.film, landed="lead", turns={}, tried=[]); self.assertTrue(W.softer(self.b, other)); self.assertEqual(other["lands_on"], "pool"); self.assertFalse(W.softer(self.b, dict(other, turns={})), "the best one is on it")

    def test_a_dull_silent_beat_gets_another_length_once(self):
        way = NS(lengths=lambda fix, beats: {4: 3.2, 2: 9}); self.assertEqual(self.go(REAL[3][1], way=way), (False, {4: 3.2}, [])); self.assertIn("beat 4 from 5.5 to 3.2 s", self.film["tried"][0]["how"])
        self.assertEqual(self.go(REAL[3][1], way=way)[:2], (False, {})); self.assertIn("beat 4", self.film["why_left"][REAL[3][1]])
        self.assertIn("Tried already: beat 4", W.note(W.sort([REAL[3][1]], BEATS), self.film)[0])

    def test_two_dull_beats_and_one_new_length_leaves_no_remark_without_an_answer(self):
        self.film["beats"][4]["say"] = ""; other = "The viewer, dull: So slow (at 21 s)"; got = self.go(REAL[3][1], other, way=NS(lengths=lambda fix, beats: {4: 3.2})); self.assertEqual((got[1], [M.text(x) for x in got[2]]), ({4: 3.2}, [other]))
        self.assertIn("beat 4 from", self.film["why_left"][other]); self.assertEqual([(t["text"], t["what"][:6]) for t in self.film["trail"]], [(REAL[3][1], "beat 4"), (other, "left. ")])

    def test_what_a_setting_was_mended_for_can_be_said_again_and_lands_on_the_newest(self):
        (self.home / "stage/remarks.md").write_text(f"mended for:\n  * {REAL[4][1]}\n\nSaid since then:\n\n", encoding="utf-8"); W.mend(self.b, self.film, None, self.home / "stage@v1", W.sort([REAL[4][1]], BEATS), None)
        self.assertEqual((self.home / "stage/remarks.md").read_text(encoding="utf-8").count("same smooth doll body"), 2)

    def test_how_people_are_drawn_goes_on_the_settings_list_and_never_twice(self):
        self.assertEqual(self.go(REAL[4][1]), (False, {}, [])); self.go(REAL[4][1]); text = (self.home / "stage/remarks.md").read_text(encoding="utf-8"); self.assertEqual(text.count("same smooth doll body"), 1); self.assertIn("on that setting's list", self.film["why_left"][REAL[4][1]])
        self.b.cfg = dict(purpose="test"); self.go(REAL[9][1]); self.assertNotIn("bushes", (self.home / "stage/remarks.md").read_text(encoding="utf-8")); self.assertIn("bushes", (self.home / "remarks-stage.md").read_text(encoding="utf-8"))

    def test_a_film_that_goes_round_again_starts_its_counts_anew(self):
        self.go(REAL[8][1]); V.fresh(self.film); self.assertFalse({"turns", "tried", "acted"} & set(self.film)); self.assertTrue(self.film["held"])
        seen = [dict(video="video-0.bin")]; (self.home / "video-0.bin").write_bytes(b"x"); film = dict(seen=seen, redo=0); self.assertTrue(V.owed(film, self.home, True)); self.assertIsNone(V.owed(dict(film, acted=1), self.home, True), "mended without a redraw is mended too")


class Written(unittest.TestCase):
    def test_what_the_shot_writer_answered_stands_behind_each_remark(self):
        film = dict(seen=[1], redone=[2]); W.redrawn(film, [(1, "a"), (3, "c")], [dict(n=1, remark="a", answer="the crate is gone"), dict(n=2, answer="x")]); self.assertEqual([t["what"] for t in film["trail"]], ["redrawn, beat 2. Its maker: the crate is gone", "redrawn, beat 2"])
        film = dict(seen=[1], redone=[]); W.redrawn(film, [(1, "a")], [dict(n=1, answer="it belongs to the joke")]); self.assertIn("changed no beat for it. Its maker: it belongs", film["trail"][0]["what"])

    def test_a_mending_that_crashed_leaves_its_remarks_with_what_was_started(self):
        v = dict(video="v", found=["Picture fault at 3 s: x"], sent=True); film = dict(seen=[v], trail=[dict(text="Picture fault at 3 s: x", of=0, what="redrawn, beat 2")]); self.assertIn("a mending was started (redrawn, beat 2)", M.text(V.reasons(film, v)[0]))


class Compared(unittest.TestCase):
    def test_a_beat_is_held_against_the_same_beat(self):
        old = [dict(n=1, start_s=0, end_s=2), dict(n=2, start_s=2, end_s=6), dict(n=3, start_s=6, end_s=8)]; new = [dict(n=1, start_s=0, end_s=2), dict(n=2, start_s=2, end_s=4), dict(n=3, start_s=4, end_s=6)]
        self.assertEqual(R.same_moment(old, new, [10, 60, 90, 119, 120, 150, 500]), {10: 10, 60: 60, 90: 120, 119: 178, 120: 180, 150: 210}); self.assertEqual(R.same_moment(old, new[:1] + [dict(new[1], n=7)], [10, 60]), {10: 10})


if __name__ == "__main__":
    unittest.main()
