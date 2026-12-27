"""What the first pilots needed: war music that turns, own sounds, the better clip maker by the second, and the landing on the real place."""
import safe
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / x) for x in ("scripts", "adapters", "studio-kit", "tests")]
import numpy as np
import batch_film as F, batch_paint as BP, endcard, fal_media as M, shots as S, sound


class Pilot(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.home, True)

    def test_how_a_film_is_photographed_is_advice_and_never_a_fault(self):
        """24 Dec: the camera check came back as a fault, and every stage and nearly every film would have been thrown away for it."""
        said = "CAMERA every shot uses the same lens (34)."
        with patch.object(F, "run", lambda folder, *a, **k: (0, said if a[-1] == "measure.mjs" else "")):
            (self.home / "src").mkdir(); advice = ["old"]
            self.assertEqual(F.measure(self.home, "ig-01", 90, "instagram"), ""); self.assertEqual(F.measure(self.home, "ig-01", 90, "instagram", advice=advice), "")
        self.assertEqual(advice, ["every shot uses the same lens (34)."])

    def test_a_film_nobody_speaks_in_keeps_its_music_in_front(self):
        import io, wave, contextlib, os
        def level(voice):
            (self.home / "out").mkdir(exist_ok=True); rate = sound.SR
            with wave.open(str(self.home / "out/x_vo.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(((np.sin(np.arange(3 * rate) / 20) * 9000 * (np.arange(3 * rate) < rate)) if voice else np.zeros(3 * rate)).astype("<i2").tobytes())
            (self.home / "cues.json").write_text(json.dumps(dict(bed="none", cues=[["thud", 2, .3]])), encoding="utf-8"); here = os.getcwd()
            try:
                os.chdir(self.home)
                with patch.object(sys, "argv", ["sound.py", "x", "3", "cues.json"]), contextlib.redirect_stdout(io.StringIO()): sound.main()
            finally: os.chdir(here)
            with wave.open(str(self.home / "out/x.wav")) as w: a = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
            return np.abs(a[2 * rate:]).max()
        self.assertGreater(level(False), level(True) * 1.5)

    def test_the_sound_names_are_the_same_everywhere(self):
        self.assertEqual(sorted(sound.EFFECTS), sorted(F.EFFECTS)); self.assertEqual(F.EFFECTS, S.EFFECTS)
        pages = [(HOME / "references" / n).read_text(encoding="utf-8") for n in ("scene-rules.md", "shots.md")]
        for name in F.EFFECTS:
            self.assertTrue(all(name in p for p in pages), name)
            wave = sound.EFFECTS[name](); self.assertTrue(np.isfinite(wave).all()); self.assertGreater(np.abs(wave).max(), .05, name); self.assertLess(np.abs(wave).max(), 4, name)

    def test_a_phone_plays_every_low_hit(self):
        for name in ("drum", "thud", "heart"):
            wave = sound.EFFECTS[name](); X = np.abs(np.fft.rfft(wave)) ** 2; f = np.fft.rfftfreq(len(wave), 1 / sound.SR)
            self.assertGreater(X[f > 250].sum() / X.sum(), .03, name)

    def test_a_set_of_films_does_not_share_one_tune(self):
        self.assertFalse(np.allclose(sound.bed("warm", 12, 0), sound.bed("warm", 12, 1)))

    def test_the_music_turns_with_the_story(self):
        out, at = sound.bed([["war", 0], ["none", 3], ["warm", 4]], 9), lambda a, b: float(np.abs(out[int(a * sound.SR):int(b * sound.SR)]).max())
        self.assertGreater(at(0, 2.9), .6); self.assertLess(at(3.01, 3.99), .3); self.assertGreater(at(4, 7), .2); self.assertGreater(at(7.4, 8), .2)
        for good in ("war", [["war", 0], ["warm", 5]]): self.assertTrue(F.music(good))
        for bad in ("jazz", [], [["war", 1]], [["war", 0], ["jazz", 3]], [["war", 0], ["warm", 0]], None, 3, [["war"]]): self.assertIsNone(F.music(bad), bad)

    def test_a_cue_file_with_changing_music_is_taken_and_a_wrong_one_is_not(self):
        put = lambda bed: (self.home / "cues.json").write_text(json.dumps(dict(bed=bed, cues=[["drum", 1, .5]])), encoding="utf-8")
        put([["war", 0], ["warm", 5]]); self.assertEqual(F.cues_of(self.home, 10)["bed"], [["war", 0.0], ["warm", 5.0]])
        put([["war", 2]])
        with self.assertRaises(F.Fault): F.cues_of(self.home, 10)

    def test_the_sounds_of_a_beat(self):
        self.assertEqual(BP.heard("ding", 3), [["ding", 0.0]]); self.assertEqual(BP.heard("", 3), []); self.assertEqual(BP.heard(None, 3), [])
        self.assertEqual(BP.heard([["Drum", .2], ["laser", 1], ["ice", 9], "pop", ["fire", "x"]], 3), [["drum", .2], ["pop", 0.0]])

    def test_the_better_clip_is_paid_by_the_second_it_is_needed(self):
        self.assertEqual([M.seconds_of(M.FINE, n) for n in (1.2, 3.1, 3.4, 4.2, 40)], [3, 3, 4, 5, 15]); self.assertEqual(M.seconds_of(M.CLIP, 2), M.CLIP[2])
        asked = {}
        with patch.object(M, "call", lambda model, args, *a, **k: asked.update(model=model, **args) or dict(video=dict(url="u"))), patch.object(M, "key", lambda: "k"), patch.object(M, "as_data", lambda p: "d"), patch.object(M, "fetch", lambda *a, **k: None, create=True):
            try: M.clip("p.jpg", "he turns", self.home / "o.mp4", maker=M.FINE, seconds=4)
            except Exception: pass  # what comes after the answer is not looked at here
        self.assertEqual((asked["model"], asked["duration"], asked["audio"], asked["start_image_url"]), (M.FINE[0], 4, False, "d")); self.assertEqual(asked["resolution"], "1080p")
        self.assertGreater(M.cost(1, 1, maker=M.FINE)["usd"] if "usd" in M.cost(1, 1) else 1, 0)

    def painter(self, shots, things=""):
        import types
        B = types.SimpleNamespace(cfg=dict(clips="fine"), cards={"a": {}}, dir=self.home, save=lambda: None)
        p = BP.Painter(B, dict(slot="a"), self.home, self.home, dict(beats=[dict(n=i, first_frame=0, last_frame=59, say="", show="x") for i in range(1, len(shots) + 1)]))
        p.kit = dict(look="anime", cast=[dict(name="The wife", looks="a"), dict(name="The chef", looks="b")], place="lawn"); p.things = p.drawn(things)
        p.shots = p.checked(dict(shots=[dict(n=i, picture="she holds the big round knob in the car and looks at it with wide eyes", motion="she turns it slowly and her face falls", **s) for i, s in enumerate(shots, 1)]))
        return p

    def test_a_picture_is_made_from_what_is_in_it_and_nothing_else(self):
        p, got = self.painter([dict(who=["the wife"], at_place="no"), dict(who=[], at_place="yes"), {}, dict(who=["The cat"], at_place=False)], "one big knob, half blue and half red"), {}
        with patch.object(BP, "buy", lambda B, prompt, refs, out: got.update({Path(out).stem: (prompt, [Path(r).stem for r in refs])})):
            p.paint(range(1, 5))
        self.assertEqual([got[f"p-0{i}"][1] for i in range(1, 5)], [["cast", "things"], ["place", "things"], ["cast", "place", "things"], ["cast", "things"]])
        self.assertIn("only The wife, nobody else", got["p-01"][0]); self.assertIn("things on the second", got["p-01"][0]); self.assertIn("Nobody is in the picture", got["p-02"][0]); self.assertIn("things on the third", got["p-03"][0])
        self.assertEqual(got["things"][1], []); self.assertEqual(p.drawn("a child with a red ball and a hat"), ""); self.assertEqual(p.drawn(["one big red ball", "a car"]), "one big red ball a car"); self.assertEqual(p.drawn(None), "")

    def test_a_long_silence_is_never_dead_and_a_quiet_garden_has_crickets(self):
        import numpy as np, sound, batch_film as F
        def loud(bed, a, b): return float(np.abs(sound.bed(bed, 12)[int(a * sound.SR):int(b * sound.SR)]).max())
        gap = [["war", 0], ["none", 3], ["warm", 9]]
        self.assertLess(loud(gap, 3.1, 4.9), .3, "the war stops"); self.assertGreater(loud(gap, 3.1, 4.9), .005, "but the air of the place stays"); self.assertGreater(loud(gap, 6, 8), .02)
        self.assertGreater(loud([["night", 0], ["warm", 9]], 2, 8), 2 * loud(gap, 6, 8)); self.assertTrue(F.music([["war", 0], ["night", 3]]))

    def test_a_job_killed_from_outside_is_asked_once_more_and_an_error_is_not(self):
        import types, batch_jobs as J
        def job(*outs):
            left = list(outs)
            with patch.object(J.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=left.pop(0), stderr="")), patch.object(J, "PAUSE", 0):
                try: return J.Jobs(self.home / "j.jsonl").run("reader", "a", "x", kind="reader", folder=self.home)[0], len(left)
                except J.Fault as error: return type(error).__name__, len(left)
        fine = json.dumps(dict(result="yes", session_id="s"))
        self.assertEqual([type(J.trouble(x)).__name__ for x in ("Request timed out", "Credit balance is too low", "You're out of usage credits", "The scene could not be read")], ["Busy", "Limit", "Limit", "Fault"])
        away = json.dumps(dict(is_error=True, result="API Error: 529 Overloaded")); out = json.dumps(dict(is_error=True, result="Please run /login"))
        with patch.object(J, "WAITS", (0, 0, 0)):  # 24 Dec, blind audit: a short outage used up every idea of an order
            self.assertEqual(job(away, away, fine), ("yes", 0)); self.assertEqual(job(*[away] * 4), ("Limit", 0)); self.assertEqual(job(out, fine), ("Limit", 1))
        self.assertEqual(job("", fine), ("yes", 0)); self.assertEqual(job("", "", fine), ("Killed", 1)); self.assertEqual(job("broken", fine), ("Fault", 1))

    def test_the_better_makers_go_together(self):
        import types
        seen = {}
        def keep(B, kept, price, what, make, out): seen.update(price=price); make("part", None, None)
        with patch.object(BP, "keeping", keep), patch.object(M, "still", lambda *a, **k: seen.update(k)):
            BP.buy(types.SimpleNamespace(cfg=dict(clips="fine"), dir=self.home), "x", [], self.home / "o.jpg"); self.assertEqual((seen["model"], seen["price"]), M.FINE_FIRST); seen.clear()
            BP.buy(types.SimpleNamespace(cfg={}, dir=self.home), "x", [], self.home / "o.jpg"); self.assertEqual(seen, dict(price=M.FIRST[1]))

    def test_the_story_lands_on_the_real_place(self):
        def made(name, colour, seconds, size):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={colour}:s={size}:r=30:d={seconds}", "-f", "lavfi", "-i", f"sine=300:d={seconds}", "-shortest", "-pix_fmt", "yuv420p", str(self.home / name)], check=True); return self.home / name
        film, real = made("a.mp4", "red", 2, "270x480"), made("b.mp4", "blue", 3, "480x270")
        self.assertEqual(endcard.land(film, real, "Sunny", "resort", .5, 2.0), 4.0)
        w, h, fps, long = endcard.facts(film); self.assertEqual((w, h, fps), (270, 480, 30)); self.assertAlmostEqual(long, 4, delta=.1)
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "3.5", "-i", str(film), "-frames:v", "1", str(self.home / "end.png")], check=True)
        import numpy
        for shows in ("garden at night", "a lawn by day", "a biscuit on a plate"):  # 24 Dec: three real shots went silent before they ended
            got = endcard.ring(3.5, shows); quiet = [20 * numpy.log10(numpy.sqrt((x ** 2).mean()) + 1e-9) for x in numpy.array_split(got, 7)]
            self.assertGreater(min(quiet[:6]), -30, (shows, quiet))
        from PIL import Image
        r, g, b = Image.open(self.home / "end.png").convert("RGB").getpixel((20, 40)); self.assertGreater(b, 200); self.assertLess(r, 40)
        Image.new("RGB", (600, 600), (0, 200, 0)).save(self.home / "p.jpg"); film = made("c.mp4", "red", 2, "270x480")  # no real clip: a real photo with a slow camera
        self.assertEqual(endcard.land(film, self.home / "p.jpg", "Sunny", "resort", seconds=2.0), 4.0); self.assertAlmostEqual(endcard.facts(film)[3], 4, delta=.1)


if __name__ == "__main__":
    unittest.main()
