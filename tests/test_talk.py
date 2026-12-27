"""How fast a story is told (scripts/batch_talk.py, switch "brisk"): 200 to 225 words a minute, short breaths, few waits. No provider and no voice: the takes are silence of a known length."""
import copy, json, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import safe
import numpy as np
import test_batch as TB
import batch, batch_after as A, batch_film as F, batch_jobs as J, batch_judge as V, batch_talk as TK, batch_versions as VS, core

LINE = "one two three four five six seven eight nine ten"
line = lambda **k: dict(dict(say=LINE, show="a", feel="plain"), **k)


def takes_at(natural):
    """Spoken at the speed 1 every word takes `natural` seconds, and .3 s of breath stay behind every line."""
    return lambda beats, speed: [[0] * round(F.RATE * (len(b["say"].split()) * natural / speed + F.BREATH)) if b.get("say") else None for b in beats]


def run(natural, film=None, beats=None, cfg=None, on=True, draft=False):
    beats, film, asked, speak = beats or [line(), line(), dict(say="", show="b", seconds=1), line()], film if film is not None else {}, [], takes_at(natural); cfg = {"speed": 1.1, **(cfg or {})}
    b = NS(build=dict(brisk=on), cfg=cfg, drafts=lambda: True, speed=lambda f: f.get("speed") or f.get("told_at") or cfg["speed"])
    takes = TK.told(b, film, beats, speak(beats, b.speed(film)), lambda at: asked.append(at) or speak(beats, at), draft=draft)
    return film, beats, takes, asked


class Target(unittest.TestCase):
    def test_a_slow_voice_is_told_faster_and_a_hurried_one_slower(self):
        for natural in (.32, .3, .22, .2):
            film, beats, takes, asked = run(natural); has = TK.rates(beats, takes)[0]
            self.assertTrue(TK.SLOWEST <= has <= TK.FASTEST, f"{natural}: {has:.0f} words a minute at {film}"); self.assertLessEqual(len(asked), 1)
        self.assertGreater(run(.32)[0]["told_at"], 1.1); self.assertLess(run(.2)[0]["told_at"], 1.1)

    def test_a_voice_that_is_quick_already_is_never_hurried_nor_slowed_for_the_waits_of_its_film(self):
        """The film the owner called slow: its lines were quick, the waiting was long. The first version of this rule slowed its voice down."""
        film, beats, takes, asked = run(.245, beats=[line(), dict(say="", show="b", seconds=3), line(), dict(say="", show="c", seconds=3)] + [line()]); whole, talk = TK.rates(beats, takes)
        self.assertLess(whole, TK.SLOWEST); self.assertLessEqual(talk, TK.FULL + 3); self.assertGreaterEqual(film["told_at"], 1.1)
        film, beats, takes, asked = run(.22, beats=[line(), dict(say="", show="b", seconds=3), dict(say="", show="c", seconds=3), line()]); self.assertEqual((film["told_at"], asked), (1.1, []), "it talks at more than 240 already")

    def test_what_is_right_already_is_left_alone_and_a_voice_is_never_hurried_beyond_what_can_be_understood(self):
        film, *_, asked = run(.26); self.assertEqual((film, asked), (dict(told_at=1.1), [])); self.assertEqual(run(.6)[0]["told_at"], TK.MOST); self.assertEqual(run(.05)[0]["told_at"], TK.LEAST)

    def test_short_lines_are_not_rattled_off_and_written_words_count_as_time(self):
        for n in (1, 3, 5):
            beats = [line(say=" ".join(["word"] * n)) for _ in range(6)]; film, _, takes, _ = run(.3, beats=beats); bare = 60 * n * 6 / sum(len(t) / F.RATE - F.BREATH for t in takes); self.assertLessEqual(bare, TK.BARE + 3)
        beats = [line(), dict(say="", show="b", seconds=0, written="a sign with twelve words on it that somebody really has to read"), line()]; takes = takes_at(.25)(beats, 1.1); self.assertGreater(TK.rates(beats, takes)[0], TK.rates(beats, takes, True)[0] + 30)

    def test_what_a_person_said_stands_and_no_line_is_bought_twice(self):
        for film, cfg in (({"speed": .95}, {}), ({}, {"speed_said": True}), ({}, {"voice": "fal:eleven-multilingual-v2:Chris"})):
            got, *_, asked = run(.4, dict(film), cfg=cfg); self.assertEqual(asked, []); self.assertIn("told_at", got, "the short breaths are for every film")
        self.assertTrue(run(.4, cfg={"voice": "fal:eleven-v3:Chris"})[3], "this one is only played faster"); self.assertTrue(run(.4, cfg={"voice": "fal:eleven-multilingual-v2:Chris"}, draft=True)[3], "the draft is the free voice")

    def test_a_film_with_a_handful_of_words_keeps_its_voice_and_its_waits(self):
        film = dict(idea=dict(words="few")); got, *_, asked = run(.4, film); self.assertEqual((got["told_at"], asked), (1.1, []))
        beats = [line(), dict(say="", show="b", seconds=5), dict(say="", show="c", seconds=4)]; TK.waits(film, beats); self.assertEqual([b.get("seconds") for b in beats], [None, 5, 4])

    def test_any_other_speed_in_the_settings_is_somebodys_choice(self):
        """The second reader, 27 Dec 2026: the pages say to write a chosen speed into batch.json, and nobody there spoke of a second word."""
        for cfg, theirs in ((dict(speed=.95), True), (dict(speed=1.0), True), (dict(speed=1.1), False), ({}, False), (dict(speed=1.1, speed_said=True), True)):
            self.assertEqual(TK.said_so(NS(cfg=cfg), {}), theirs, cfg)
        self.assertEqual(run(.4, cfg=dict(speed=.95))[0]["told_at"], .95); b = NS(cfg={}); self.assertEqual([TK.brief(b, f) for f in ({}, dict(speed=1), dict(wish="x"), dict(own_waits=1))], [True, "own", True, True])

    def test_a_longer_look_a_person_asked_for_never_hurries_the_narrator(self):
        beats = lambda s: [line(), dict(say="", show="b", seconds=s)] + [line() for _ in range(9)]; at = lambda s, **f: run(.27, dict(f), beats=beats(s))[0]["told_at"]
        self.assertEqual({at(s, own_waits=1) for s in (1.5, 4, 8)}, {at(1.5)}); after = [line(), dict(say="", show="b", seconds=1.5)] + [line() for _ in range(9)]; last = {run(.27, dict(own_waits=1), beats=after + [dict(say="", show="z", seconds=s)])[0]["told_at"] for s in (1, 5, 9)}; self.assertEqual(last, {at(1.5)}, "a last picture held longer slows nobody down"); self.assertGreater(at(6), at(1.5), "a wait nobody asked for counts")

    def test_without_the_switch_and_in_a_film_without_words_nothing_happens(self):
        self.assertEqual(run(.4, on=False)[0], {}); film, *_, asked = run(.4, beats=[dict(say="", show="a"), dict(say="", show="b")]); self.assertEqual((film, asked), (dict(told_at=1.1), []))
        old = dict(SWITCHES=core.SWITCHES["brisk"], now=json.loads((HOME / "references/build-defaults.json").read_text(encoding="utf-8"))["brisk"]); self.assertEqual(old, dict(SWITCHES=False, now=True))


class Waits(unittest.TestCase):
    def test_between_two_lines_lies_a_third_of_a_second_and_before_the_joke_more(self):
        take = [0] * round(F.RATE * (3 + F.BREATH)); gap = lambda t: t[1]["say_at"] - (t[0]["say_at"] + 3)
        for feel, was, now in (("plain", .6, .34), ("surprise", 1.1, .69), ("turn", .9, .55)):
            beats = [line(), line(feel=feel)]; self.assertAlmostEqual(gap(F.timed(beats, [take, take])), was, delta=.04); self.assertAlmostEqual(gap(F.timed(beats, [take, take], brisk=True)), now, delta=.04)
        end = lambda **k: (lambda t: t[-1]["end_s"] - t[-1]["say_at"] - 3)(F.timed([line()], [take], **k)); self.assertGreater(end(), end(brisk=True)); self.assertGreater(end(brisk=True), 1.4, "the last picture still stands")

    def test_one_wait_stays_the_others_get_short_and_what_is_read_keeps_its_time(self):
        beats = [line(), dict(say="", show="b", seconds=4.5), line(), dict(say="", show="c", seconds=3.5), dict(say="", show="d", written="six words that have to be read", seconds=4), dict(say="", show="e", seconds=.8), dict(say="", show="f")]
        TK.waits({}, beats); self.assertEqual([b.get("seconds") for b in beats[1:]], [3.0, None, 1.5, 4, .8, None])
        sent = lambda **f: (lambda b: TK.waits(f, b) or [x.get("seconds") for x in b[1:]])([line(), dict(say="", show="b", seconds=6), dict(say="", show="c", seconds=4)])
        self.assertEqual(sent(fixes=1), [3.0, 3.0], "its readers may want a longer look"); self.assertEqual(sent(wish="hold the sunrise"), [6, 4], "a person asked for it")
        film = dict(wish="hold it"); TK.waits(film, [line()]); film.pop("wish"); self.assertEqual(sent(**film, fixes=1), [6, 4], "and it stays when readers send that script back")
        mute = [dict(say="", show="a", seconds=5), dict(say="", show="b", seconds=6)]; TK.waits({}, mute); self.assertEqual([b["seconds"] for b in mute], [5, 6], "a film without words lives from its pictures")


class Film(unittest.TestCase):
    """In the film itself: the speed is kept, a new voice finds its own, and a film that goes back gets back what it had."""
    def batch(self, natural, **build):
        return NS(build=dict(brisk=True, **build), cfg=dict(speed=1.1), drafts=lambda: False, speed=lambda f: f.get("speed") or f.get("told_at") or 1.1, speak=lambda beats, at=1.1, draft=False, again=False: takes_at(natural)(beats, at))

    def test_the_chosen_voice_finds_its_own_speed_once_and_a_mended_line_moves_no_other(self):
        film = dict(draft_voice=True, told_at=1.3); A.timed(self.batch(.33), film, F.timed([line(), line(), line()], takes_at(.2)([line()] * 3, 1), brisk=True)); mine = film["told_at"]; self.assertNotEqual(mine, 1.3)
        film.pop("draft_voice"); before = [b["end_s"] - b["start_s"] for b in film["beats"]]; new = [dict(b) for b in film["beats"]]; new[1]["say"] = "only four words here"; A.timed(self.batch(.33), film, new)
        self.assertEqual(film["told_at"], mine); after = [b["end_s"] - b["start_s"] for b in film["beats"]]; self.assertAlmostEqual(before[0], after[0], delta=.04); self.assertLess(after[1], before[1]); self.assertAlmostEqual(before[2], after[2], delta=.04)

    def test_new_lengths_of_silent_beats_keep_the_short_breaths(self):
        beats, takes = [line(), dict(say="", show="b", seconds=1), line()], takes_at(.3)([line(), dict(say=""), line()], 1.2); film = dict(told_at=1.2, beats=F.timed(beats, takes, brisk=True)); was = film["beats"][0]["end_s"]
        V.retime(film, takes, {2: 2.5}); self.assertAlmostEqual(film["beats"][0]["end_s"], was, delta=.04); self.assertAlmostEqual(film["beats"][1]["end_s"] - film["beats"][1]["start_s"], 2.5, delta=.04)

    def test_it_belongs_to_the_telling(self):
        self.assertIn("told_at", V.WORDS); self.assertIn("told_at", VS.TELLING); film = dict(told_at=1.3, beats=[2], sound=dict(beats=[1], told_at=None)); V.back(film); self.assertNotIn("told_at", film, "the script from before had none"); film = dict(own_waits=1, wish="hold it", beats=[2], sound=dict(beats=[1])); V.back(film); self.assertNotIn("own_waits", film)

    def test_the_writer_is_told_and_no_longer_asked_to_go_slower(self):
        card = dict(platform="Instagram", seconds=20, format={}); idea = dict(id="x", title="t", words="told", kind="human"); brief = dict(brand="Zorvo", product_kind="soap", facts={}, language="English"); ask = lambda **k: J.script(card, idea, brief, "taste", **k)
        self.assertIn("200 to 225 words a minute", ask(brisk=True)); self.assertNotIn("slower than you think", ask(brisk=True)); self.assertIn("slower than you think", ask()); self.assertNotIn("words a minute", ask()); [(idea.update(words=w), self.assertNotIn("words a minute", ask(brisk=True))) for w in ("none", "few")]; self.assertIn(", and few", ask(brisk=True)); idea["words"] = "told"; self.assertNotIn(", and few", ask(brisk=True)); own = ask(brisk="own"); self.assertNotIn("words a minute", own); self.assertNotIn("slower than you think", own); idea["words"] = "few"; self.assertIn("slower than you think", ask(brisk="own"))


class Bought(unittest.TestCase):
    """With the real batch and only the shop stood in: the two serious finds of the reader of 27 Dec 2026."""
    setUp = TB.BatchTest.setUp

    def spoken(self, voice, **more):
        import voice as shop
        (self.home / "runs/t1/batch.json").write_text(json.dumps({"art_style": "3D, the user's words", "voice": voice, "voice_yes": f"{voice.rsplit(':', 1)[-1]} please", **more}), encoding="utf-8"); b = batch.Batch("t1", jobs=object()); b.build = dict(core.SWITCHES, voice_once=True, brisk=True); bought = []
        def sell(lines, folder, a, keep=None, speeds=None):
            for t in lines:
                f = shop.take(keep, t, a)
                if not f.is_file(): bought.append(t); f.write_bytes(b"x")
            return [np.zeros(round(F.RATE * (len(t.split()) * .36 / (a.tempo * a.speed) + F.BREATH))) for t in lines]
        film = dict(draft_voice=True, beats=F.timed([line(say=LINE + f" {i}") for i in range(3)], takes_at(.3)([line()] * 3, 1), brisk=True))
        with patch.object(shop, "speak", sell), patch.object(b, "save", lambda: None): b.voiced(film)
        return film, bought, b

    def test_no_line_is_bought_twice_whatever_voice_was_chosen(self):
        for voice, hurried in (("fal:multilingual-v2:Brian", False), ("fal:eleven-v3:Chris", True)):
            film, bought, b = self.spoken(voice); self.assertEqual(len(bought), 3, voice); self.assertEqual(film["told_at"] > 1.1, hurried); import shutil; shutil.rmtree(b.dir)

    def test_playing_bought_lines_faster_never_stops_for_money(self):
        once = F.price([line(say=LINE + " 1")] * 3, "fal:eleven-v3:Chris"); film, bought, b = self.spoken("fal:eleven-v3:Chris", spend_limit_usd=once * 1.2); self.assertGreater(film["told_at"], 1.1)

    def test_a_note_for_every_script_keeps_its_waits_and_a_new_speed_for_the_run_wins(self):
        import batch_voice as X
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="3D, the user's words")), encoding="utf-8"); (self.home / "runs/t1/batch").mkdir(exist_ok=True); at = self.home / "runs/t1/batch/state.json"
        def go(state="build", tries=None, **how):
            at.write_text(json.dumps(dict(films={"ig-01": dict(slot="ig-01", state=state, tries=tries, speed=1.0, told_at=1.0, sound=dict(title="before", speed=1.0, beats=[1]), idea=dict(words="told"), beats=F.timed([line()], takes_at(.3)([line()], 1), brisk=True))})), encoding="utf-8"); heard = []
            with patch.object(X, "ROOT", self.home), patch.object(F, "speak", lambda beats, voice, speed, *a: heard.append(speed) or takes_at(.3)(beats, speed)): X.revoice("t1", "am_puck", **how)
            return json.loads(at.read_text(encoding="utf-8"))["films"]["ig-01"], heard
        self.assertEqual(go(note="hold the sunrise for six seconds")[0]["own_waits"], 1); film, heard = go(speed=1.25); self.assertEqual((heard, film["told_at"]), ([1.25], 1.25))
        out = self.home / "runs/t1/films/ig-01.mp4"; out.parent.mkdir(exist_ok=True); out.write_bytes(b"x"); (self.home / "runs/t1/batch/ig-01/t1").mkdir(parents=True, exist_ok=True)
        self.assertIs(go(state="done", tries=1, speed=1.25)[0]["was"]["had"]["draft_voice"], True); out.write_bytes(b"x"); self.assertFalse(go(state="done", tries=1, note="shorter")[0]["was"]["had"]["draft_voice"], "the same voice: its times are right"); out.unlink(missing_ok=True); self.assertNotIn("speed", film); self.assertEqual((film["sound"]["speed"], film["sound"]["draft_voice"], film["sound"]["title"]), (None, True, "before"))
        self.assertEqual(go()[1], [1.0], "without a new speed the film keeps its own")

    def test_the_report_names_the_speed(self):
        from batch_report import told
        self.assertEqual((told(dict(told_at=1.25, beats=[line()])), told(dict(speed=1.0, told_at=1.25, beats=[line()])), told(dict(told_at=1.1, beats=[dict(say="")])), told(dict(beats=[line()])), told(dict(speed=1.5, beats=[line()]), dict(voice="fal:multilingual-v2:Brian"))), (", voice at speed 1.25", ", voice at speed 1", "", ", voice at speed 1.1", ", voice at speed 1.2"))

    def test_a_film_that_was_finished_is_never_drawn_from_nothing(self):
        b = NS(stop=False); broke = J.Fault("The player could not play this shot list: x"); again = lambda **f: batch.Batch.technical(b, f, broke)
        self.assertTrue(again()); [self.assertFalse(again(**{k: 1})) for k in ("broke", "seen", "was", "change", "changed")]


if __name__ == "__main__":
    unittest.main()
