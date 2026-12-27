"""Pace (switch "pace", 27 Dec 2026): time that lies in the wrong place goes, and nothing the story needs goes with it. And the count of cuts, which holds for every film. No provider, no browser."""
import copy, shutil, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import support, test_route as TR, test_shots as TS
from support import core
import batch_after as A, batch_cause as W, batch_facts as X, batch_pair as PP, batch_upstream as U

SAY = "He looks at the first path and then he looks at the second path as well."
BEATS = [dict(n=1, say="Baba has written something in his hand tonight.", show="a fist", start_s=0, end_s=4), dict(n=2, say="", show="the lamp swings", start_s=4, end_s=9), dict(n=3, say=SAY, show="he turns his head", start_s=9, end_s=15),
         dict(n=4, say="So he walked all the way to Zorblat House that night.", show="the gate", start_s=15, end_s=19), dict(n=5, say="And there he fell asleep.", show="a bed", start_s=19, end_s=22)]
SLOW = "Said again by another viewer (2 of 3 saw it): He sits while the paths are looked at one by one, and nothing new happens. Where: Beat 3, 9 to 15 s. Do: Cut it."


class Script(unittest.TestCase):
    ANSWERS = [dict(over="5", spare="2, 3"), dict(over="5", spare="3"), dict(over="5", spare="none")]

    def test_what_two_would_not_miss_is_asked_to_go_or_to_be_defended_and_only_with_the_switch(self):
        self.assertEqual(U.spared(BEATS, self.ANSWERS), {3: 2}); off, on = (U.length(BEATS, self.ANSWERS, p)[0] for p in (False, True))
        self.assertNotIn("Do:", off[0][1]); self.assertIn("it stays: then say in", on[0][1]); self.assertEqual(off, U.length(BEATS, self.ANSWERS)[0])
        self.assertEqual(W.M.record(on[0][1], BEATS)["beat"], 3)

    def film(self, note="- one point"): return dict(spared=[dict(n=3, say=SAY, show="he turns his head")], note=note)

    def test_a_beat_that_stays_without_a_word_goes_back_once_and_one_that_went_or_was_answered_does_not(self):
        rest = [b for b in BEATS if b["n"] != 3]; note = "- one point\n- another\n- a third"
        self.assertIn(SAY[:40], U.unanswered(self.film(note), BEATS, [])); self.assertEqual(U.unanswered(self.film(note), rest, []), "")
        for fine in ([dict(remark="beat 3", answer="it sets up the joke")], [dict(remark="at the first path and then he", answer="stays"), dict(remark="beats 2 and 3", answer="stays")], [dict(remark="a", answer="b")] * 3): self.assertEqual(U.unanswered(self.film(note), BEATS, fine), "", fine)
        self.assertTrue(U.unanswered(self.film(note), BEATS, [dict(remark="the title", answer="now he looks at the moon")])); self.assertEqual(U.unanswered(dict(note=note), BEATS, []), ""); self.assertTrue(U.unanswered(self.film(note), BEATS, None))
        self.assertIn("Never the beat the story lives from", U.unanswered(self.film(note), BEATS, []))


class Line(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp, True); self.film = dict(slot="yt-01", title="T", name_on="the gate in beat 5", beats=[dict(b) for b in BEATS], seen=[{}], idea=dict(title="T"), heart=dict(moment="he opens his fist", before="the ink"))
        self.new, self.fine, self.asked = dict(say="He looks at both paths.", carries="no"), "yes", []; self.way = NS(lengths=1, desk=self.tmp)
        self.batch = NS(build=dict(pace=True), lang="en", brief=dict(brand="Zorblat House", facts=dict(a=dict(statement="A gate"))), note=lambda *a, **k: None, speed=lambda f: 1.1, jobs=NS(ask=self.answer),
                        speak=lambda beats, speed: [[0.0] * int(A.F.RATE * .35 * len(b["say"].split())) if b.get("say") else None for b in beats])

    def answer(self, role, slot, prompt, need, **how):
        self.asked.append((role, prompt)); return self.new if role == "new line" else dict(fine=self.fine, problem="nobody knows who he is")

    def wanted(self, *rows, **build): return A.wanted(NS(build=build or dict(pace=True), brief=self.batch.brief), self.film, self.way, list(rows), [])

    def test_a_spoken_line_two_viewers_found_slow_is_said_in_fewer_words_and_its_steps_come_sooner(self):
        cut = self.wanted(SLOW); self.assertEqual((cut["what"], cut["beat"], cut["slow"]), ("new line", 3, True)); self.assertIsNone(self.wanted(SLOW, new_line=True)); long = 6
        core.write_json(self.tmp / "shots.json", dict(bed=[["tense", 0], ["none", 16], ["warm", 20]], beats=[dict(n=2, cam=[], do=[dict(t=4)]), dict(n=3, cam=[dict(t=0), dict(t=3, len=1)], do=[dict(t="word"), dict(t=5, who="he"), dict(t="word+3"), dict(t="end-0.4")])])); self.assertTrue(A.cure(self.batch, self.film, self.way, cut))
        beat = self.film["beats"][2]; self.assertEqual(beat["say"], "He looks at both paths."); lead = beat["say_at"] - beat["start_s"]; share = (beat["end_s"] - beat["start_s"] - lead) / long; self.assertLess(share, .6); shots = core.read(self.tmp / "shots.json"); now = shots["beats"]; fourth = self.film["beats"][3]["start_s"]; self.assertAlmostEqual(shots["bed"][1][1], fourth + 1, 0); self.assertGreater(shots["bed"][1][1], fourth, "the quiet comes in the beat it was set for"); self.assertEqual(shots["bed"][0], ["tense", 0])
        self.assertEqual(now[0]["do"], [dict(t=4)]); self.assertEqual(now[1]["do"], [dict(t="word"), dict(t=round(lead + 5 * share, 2), who="he"), dict(t=f"word+{3 * share:.2f}"), dict(t=f"end-{.4 * share:.2f}")]); self.assertEqual(now[1]["cam"][1], dict(t=round(lead + 3 * share, 2), len=round(share, 2)))
        kept = dict(self.film); self.film.pop("list_cured"); A.squeeze(self.film, self.way, BEATS, BEATS[2], beat); self.assertEqual(core.read(self.tmp / "shots.json")["beats"], now, "a stop before the film was saved never makes it shorter twice")
        self.film.update(kept); theirs = dict(beats=[dict(n=3, cam=[], do=[dict(t=2, pose="as a person asked")])]); core.write_json(self.tmp / "shots.json", theirs, replace=True); A.squeeze(self.film, self.way, BEATS, dict(start_s=0, end_s=6, n=3), dict(start_s=0, end_s=3))
        self.assertEqual(core.read(self.tmp / "shots.json")["beats"][0]["do"], [dict(t=1.0, pose="as a person asked")], "a list that was changed since is never laid aside for an old one")
        self.assertIsNone(self.wanted(SLOW), "once a film"); self.assertTrue(self.film["tried"][-1]["pace"]); ask, true = (p for _, p in self.asked); self.assertIn("he opens his fist", ask); self.assertNotIn("about the same length", ask); self.assertIn("does somebody who hears the film once lose something", true); self.assertIn(SAY, true)

    def test_what_lies_before_the_first_word_stays_and_no_picture_is_pressed_out_of_the_film(self):
        was, now = dict(n=3, start_s=9, say_at=9.58, end_s=15), dict(n=3, start_s=9, say_at=9.58, end_s=12); cams = [dict(t=0), dict(t=.6, len=1), dict(t=1.1), dict(t="word+4")]
        core.write_json(self.tmp / "shots.json", dict(bed="warm", beats=[dict(n=3, cam=cams, do=[dict(t=.4, len=.1), dict(t=.7)])])); A.squeeze(self.film, self.way, BEATS, was, now); beat = core.read(self.tmp / "shots.json")["beats"][0]
        self.assertEqual(beat["do"][0], dict(t=.4, len=.1)); self.assertGreater(beat["do"][1]["t"], .58); self.assertEqual(beat["cam"][0], dict(t=0)); self.assertGreaterEqual(beat["cam"][1]["t"], .58); self.assertAlmostEqual(beat["cam"][2]["t"] - beat["cam"][1]["t"], A.SEEN, 2); self.assertEqual(beat["cam"][3]["t"], f"word+{4 * 2.42 / 5.42:.2f}")
        self.assertEqual(A.turning(dict(bed=[["war", 0], ["none", 5], ["warm", 8.5]]), [dict(n=1, start_s=0, end_s=4), dict(n=0, start_s=4, end_s=8), dict(n=2, start_s=8, end_s=12)], [dict(n=1, start_s=0, end_s=4), dict(n=2, start_s=4, end_s=8)])["bed"], [["war", 0], ["none", 4], ["warm", 4.5]], "a turn in a beat that went comes with the next one")

    def test_a_move_ends_where_the_next_begins_and_the_last_picture_is_still_seen(self):
        """What a third reader broke (27 Dec 2026): a walk from the first second ran on over the pose after it, and a face at the very end was left out."""
        was, now = dict(n=3, start_s=9, say_at=11.58, end_s=17), dict(n=3, start_s=9, say_at=11.58, end_s=14); self.film["beats"] = [dict(b, **({"end_s": 14} if b["n"] == 3 else {})) for b in BEATS]
        row = lambda cam, do, bed="warm": (core.write_json(self.tmp / "shots.json", dict(bed=bed, beats=[dict(n=3, cam=cam, do=do)]), replace=True), A.squeeze(self.film, self.way, [dict(b, **({"end_s": 17} if b["n"] == 3 else {})) for b in BEATS], was, now), core.read(self.tmp / "shots.json"))[2]
        got = row([dict(t=0, len=4), dict(t="end-0.4")], [dict(len=4), dict(t=4, pose="sits"), dict(t="word-0.3")], [["tense", 0], ["none", 11.58]]); beat = got["beats"][0]
        self.assertAlmostEqual(beat["do"][0]["len"], beat["do"][1]["t"], 2); self.assertLess(beat["do"][1]["t"], 4); self.assertEqual(beat["do"][2]["t"], "word-0.3"); self.assertAlmostEqual(beat["cam"][1]["t"], 5 - A.SEEN, 2); self.assertEqual(got["bed"][1], ["none", 11.58], "the music turns with the word it turned with")
        many = [s["t"] for s in row([dict(t=2.6 + .4 * i) for i in range(7)], [])["beats"][0]["cam"]]; self.assertEqual(many, sorted(many)); self.assertLessEqual(many[-1], 5 - A.SEEN + .001); self.assertTrue(all(b - a >= .3 for a, b in zip(many, many[1:])), many)

    def test_a_wait_whose_length_was_kept_on_purpose_is_not_taken_out_instead(self):
        dull = dict(A.M.record("Said again by another viewer (2 of 3 saw it): It is boring. Where: Beat 2, 4 to 9 s."), spent="length")
        for how, goes in (("the shot writer kept the length", False), ("beat 2 from 5.0 to 3.0 s", True)): self.film["tried"] = [dict(sits_in="length", how=how)]; self.assertEqual(bool(self.wanted(dull, drop_beat=True)), goes, how)

    def test_a_cure_that_fails_half_way_leaves_every_second_where_it_was(self):
        walk = "The walk is boring. Where: Beat 5, 19 to 22 s."; self.film["seen"] = [dict(found=[walk], long=22)]; (self.tmp / "shots.json").write_text("no list", encoding="utf-8")
        self.assertFalse(A.cure(self.batch, self.film, self.way, dict(what="new line", beat=3, rows=[SLOW], slow=True))); self.assertEqual(self.film["seen"][-1], dict(found=[walk], long=22)); self.assertEqual(self.film["beats"], BEATS)

    def test_never_the_brands_line_a_short_one_one_that_is_too_fast_or_what_one_viewer_said(self):
        at = lambda n, s, words="nothing new happens": f"Said again by another viewer (2 of 3 saw it): In it {words}. Where: Beat {n}, {s} s."
        self.assertIsNone(self.wanted(at(4, "15 to 19"))); self.assertIsNone(self.wanted(at(5, "19 to 22"))); self.assertIsNone(self.wanted(SLOW.replace("2 of 3", "1 of 3"))); self.assertIsNone(self.wanted(at(3, "9 to 15", "the face looks odd")))
        self.assertIsNone(self.wanted(SLOW, at(3, "9 to 15", "the look is over too fast"))); self.film["name_on"] = "the sign in beat 3"; self.assertIsNone(self.wanted(SLOW))

    def test_a_word_of_the_brands_name_in_the_line_keeps_it_whole(self):
        self.batch.brief["brand"] = "Zorvo The Hideout"; self.film["beats"][2]["say"] = "Phir hum sab Zorvo chale gaye, aur wahan bas baithe rahe."; self.assertIsNone(self.wanted(SLOW))
        self.film["beats"][2]["say"] = "Then he looks at the first path, and at the second."; self.assertTrue(self.wanted(SLOW), "a the is no name")

    def test_in_hindi_the_line_and_the_voice_both_get_shorter_and_the_checker_reads_both(self):
        self.batch.lang = "hi"; long = "वह पहले रास्ते को देखता है और फिर दूसरे रास्ते को भी देखता है"; [b.update(voice="वह वहाँ गया") for b in self.film["beats"] if b["say"]]; self.film["beats"][2].update(say="Woh pehle raaste ko dekhta hai aur phir doosre raaste ko bhi dekhta hai", voice=long)
        for voice, goes in ((long, False), ("वह दोनों रास्ते देखता है", True)):
            film = dict(self.film, turns={}); self.new = dict(say="Woh dono raaste dekhta hai", voice=voice, carries="no"); self.assertEqual(A.cure(self.batch, film, self.way, dict(what="new line", beat=3, rows=[SLOW], slow=True)), goes)
        self.assertIn("read aloud, and it has to say the same: \"वह दोनों", self.asked[-1][1])

    def test_what_was_said_of_a_later_wait_stays_with_that_wait(self):
        """A silent walk is dull, the wait beside it is a joke's: after the line before them became shorter the remark still means the walk."""
        beats = [dict(n=1, say=SAY, show="a", start_s=0, end_s=7), dict(n=2, say="", show="he walks", start_s=7, end_s=11), dict(n=3, say="", show="nobody moves", start_s=11, end_s=13.5), dict(n=4, say="Boo!", show="b", start_s=13.5, end_s=15)]
        walk = "Said again by another viewer (2 of 3 saw it): The slow walk is boring. Where: Beat 2, 7 to 11 s."; self.film.update(beats=beats, name_on="", seen=[dict(found=[walk], long=15)])
        self.assertTrue(A.cure(self.batch, self.film, self.way, dict(what="new line", beat=1, rows=[SLOW], slow=True))); last = self.film["seen"][-1]; rows = A.M.records(last["found"], self.film["beats"], last["long"])
        self.assertLess(self.film["beats"][2]["start_s"], 9); self.assertEqual(W.beat_of(rows[0], self.film["beats"])["n"], 2); self.assertEqual(W.beat_of(W.sort(rows, self.film["beats"], pace=True)[0], self.film["beats"])["n"], 2); self.assertEqual(rows[0]["from_s"], 7, "what they said stays as they said it"); self.assertAlmostEqual(last["long_now"], self.film["beats"][-1]["end_s"], 1)
        self.assertNotEqual(W.beat_of(walk, self.film["beats"])["n"], 2, "by its old seconds it would be another beat")

    def test_a_line_that_carries_the_film_or_cannot_be_shorter_or_loses_something_stays(self):
        for new, fine in ((dict(say="He looks at both.", carries="yes"), "yes"), (dict(say=SAY.replace("as well", "too"), carries="no"), "yes"), (dict(say=SAY, carries="no"), "yes"), (dict(say="He looks at both paths.", carries="no"), "no")):
            film = dict(self.film, turns={}); self.new, self.fine = new, fine; self.assertFalse(A.cure(self.batch, film, self.way, dict(what="new line", beat=3, rows=[SLOW], slow=True)), new); self.assertEqual(film["beats"][2]["say"], SAY); self.assertIn(SLOW, film["why_left"])

    def test_a_line_that_was_not_understood_goes_first_and_keeps_its_old_prompt(self):
        odd = "Said again by another viewer (2 of 3 saw it): I did not understand what the line means. Where: beat 1, 0 to 4 s."; cut = self.wanted(SLOW, odd, pace=True, new_line=True); self.assertEqual((cut["beat"], cut.get("slow")), (1, None))
        A.cure(self.batch, self.film, self.way, cut); self.assertIn("about the same length", self.asked[0][1]); self.assertNotIn("{more}", self.asked[1][1]); self.assertNotIn("loses", self.asked[1][1])


class Quiet(unittest.TestCase):
    def test_a_silent_moment_called_dull_in_other_words_is_found_only_with_the_switch(self):
        x = "Said again by another viewer (2 of 2 saw it): The picture stands almost still and wordless. Where: Beat 2, 4 to 9 s."
        self.assertEqual((W.cause(x, BEATS), W.cause(x, BEATS, pace=True)), ("staging", "length")); self.assertEqual(W.sort([x], BEATS, pace=True)[0]["sits_in"], "length"); self.assertEqual(W.cause(x.replace("Beat 2, 4 to 9", "Beat 3, 9 to 15"), BEATS, pace=True), "staging")
        for no in (x.replace("2 of 2", "1 of 2"), x.replace("The picture stands", "He stands in the air, and it stands"), "He stands still and says nothing until the door opens. Where: Beat 2, 4 to 9 s."): self.assertEqual(W.cause(no, BEATS, pace=True), "staging", no)
        rows = ["The look is over too fast", "He stands still"]; self.assertEqual((W.both_ways(rows, BEATS), W.both_ways(rows, BEATS, True)), (rows, rows[::-1]))
        said = []; way = NS(lengths=lambda fix, beats: said.append(fix) or {}); film = dict(beats=BEATS, heart=dict(moment="nobody moves before the lamp falls", before="")); row = dict(W.M.record(x, BEATS), sits_in="length")
        for pace in (True, False): W.mend(NS(build=dict(pace=pace), note=lambda *a, **k: None), dict(film), way, None, [dict(row)], None)
        self.assertIn("nobody moves before the lamp falls", said[0]); self.assertIn("a joke needs stays as long as it is", said[0]); self.assertNotIn("WHAT CARRIES", said[1]); self.assertNotIn("a joke needs", said[1])
        for other in ("A drop slides slowly down his cheek", "He leaves with the leaves", "The arm goes through the wall"): self.assertFalse(W.DRAGS.search(other), other)


class Choice(unittest.TestCase):
    def test_after_a_change_of_pace_alone_a_split_vote_keeps_the_version_before(self):
        pace, drawn = dict(sits_in="length", how="x"), dict(sits_in="staging", how="redrawn"); old, new = dict(tried=0, found=[]), dict(tried=1, found=[]); fast = dict(new, found=["The viewer: it is over before I saw it"]); batch = NS(build=dict(pace=True))
        go = lambda film, a, b, one=new, by=batch: PP.older(by, film, old, one, a, b)
        slow = dict(tried=[pace]); self.assertTrue(go(slow, 1, 1)); self.assertFalse(go(slow, 0, 0), "nobody sees pace in still pictures: the viewers who found it slow count"); self.assertTrue(go(slow, 0, 0, fast)); self.assertFalse(PP.older(batch, slow, dict(old, long=20), dict(new, long=21.5), 1, 1), "a moment that was over too fast got more time: a split vote does not take it back"); self.assertTrue(PP.older(batch, slow, dict(old, long=21.5), dict(new, long=20), 1, 1)); self.assertFalse(PP.older(batch, slow, dict(old, found=fast["found"]), fast, 0, 0), "the one before was too fast as well"); self.assertFalse(go(slow, 1, 1, dict(new, looks=1)), "its writer staged something anew"); self.assertFalse(go(slow, 0, 1)); self.assertTrue(go(slow, 2, 1))
        self.assertTrue(go(dict(tried=[dict(sits_in="staging", how="said", pace=True)]), 1, 1)); two = dict(new, tried=2)
        for film, one, by in ((dict(tried=[pace, drawn]), two, batch), (dict(tried=[drawn]), new, batch), (dict(), new, batch), (slow, new, NS(build={}))): self.assertFalse(go(film, 1, 1, one, by))


class Cuts(unittest.TestCase):
    def test_a_cut_between_two_dark_pictures_counts_and_a_lamp_that_goes_off_does_not(self):
        import numpy as np
        def picture(x, y, light):  # a dark picture with one brighter thing in it
            one = np.full((112, 90), light, "int16"); one[y:y + 45, x:x + 45] += 56; return one
        frames = np.stack([picture(0, 10, 16)] * 30 + [picture(45, 60, 16)] * 30 + [picture(45, 60, 40)] * 30)  # another picture as dark, then the same one with its lamp on
        with patch.object(X.subprocess, "run", lambda *a, **k: NS(stderr="")), patch.object(X.batch_eyes, "facts", lambda v: (30, 90, 3.0)): self.assertEqual(X.cuts("v.mp4", frames), [1.0])
        with patch.object(X.subprocess, "run", lambda *a, **k: NS(stderr="pts_time:1.0333 x pts_time:2.5")), patch.object(X.batch_eyes, "facts", lambda v: (30, 90, 3.0)): self.assertEqual(X.cuts("v.mp4", frames), [1.03, 2.5], "one cut is counted once")

    def test_a_look_that_holds_its_pictures_invents_no_cuts(self):
        import numpy as np
        rnd = np.random.default_rng(3); base = rnd.integers(20, 200, (2, 112, 90)).astype("int16"); frames = np.stack([np.clip(base[i // 30] + rnd.integers(-45, 46, (112, 90)) if i % 2 == 0 else base[i // 30], 0, 255) for i in range(60)]); frames[1::2] = frames[0::2]  # every picture stands for two frames and is drawn anew
        with patch.object(X.subprocess, "run", lambda *a, **k: NS(stderr="")), patch.object(X.batch_eyes, "facts", lambda v: (30, 60, 2.0)), patch.object(X, "ALIKE", 1.1): self.assertLessEqual(len(X.cuts("v.mp4", frames)), 1)

    def test_a_film_that_only_stands_still_for_long_is_no_such_look_and_keeps_its_cuts(self):
        import numpy as np
        rnd = np.random.default_rng(3); a, b = rnd.integers(5, 60, (2, 112, 90)).astype("int16"); frames = np.stack([a] * 60 + [b + 6 * (i % 2) for i in range(12)] + [b] * 30)  # dark, still for two seconds, then a shot that moves
        with patch.object(X.subprocess, "run", lambda *a, **k: NS(stderr="")), patch.object(X.batch_eyes, "facts", lambda v: (30, 102, 3.4)): self.assertIn(2.0, X.cuts("v.mp4", frames))

    def test_a_film_with_more_cuts_than_strips_is_shown_to_its_end(self):
        with patch.object(PP.E, "facts", lambda v: (30, 1800 if v == "a" else 1500, 60.0)), patch.object(X, "cuts", lambda v: [float(i) for i in range(3, 60)]):
            at = PP.where(["a", "b"], None, [None, 55.0])
        for seconds, last in zip(at, (58.8, 58.8)): self.assertLessEqual(len(seconds), PP.MOST); self.assertAlmostEqual(seconds[-1], last, 1)
        self.assertIn(54.7, at[1])


class WholeFilm(unittest.TestCase):
    """One played film from its first viewing to the version that goes out."""
    setUp, timed, ready, go = TR.Loop.setUp, TR.Loop.timed, TR.Loop.ready, TR.Loop.go

    def test_a_line_that_goes_on_too_long_is_said_anew_drawn_and_watched_without_a_redraw(self):
        class Shorter(TR.Says):
            def ask(self, role, film, prompt, need, **how):
                if role == "new line": self.prompts.append((role, prompt)); self.calls.append(role); return dict(say="Whose log is this?", carries="no")
                return super().ask(role, film, prompt, need, **how)
        script = copy.deepcopy(TS.SCRIPT); script["beats"][0]["say"] = "Now who could it be that left this log here for me?"; self.enterContext(patch.object(TS, "SCRIPT", script))
        told = "Said again by another viewer (2 of 3 saw it): He only sits there and nothing new happens. Where: beat 1, 0 to 2 s. Do: Cut it."
        stand = Shorter([[told], []]); film, b = self.go(stand, route=True, pace=True)
        self.assertIn('became "Whose log is this?"', film["tried"][0]["how"]); self.assertEqual((stand.calls.count("new line"), len(film["seen"]), film["redo"]), (1, 2, 0)); self.assertNotIn("shots redo", stand.calls); self.assertEqual([s["tried"] for s in film["seen"]], [0, 1]); self.assertTrue(film["tried"][0]["pace"])


if __name__ == "__main__":
    unittest.main()
