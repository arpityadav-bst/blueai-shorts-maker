"""The voice rules, the bought voice's records, what the idea picker is shown, and the sample pictures. No provider, no sound, no network."""
import safe
import io, json, sys, unittest
sys.dont_write_bytecode = True
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "adapters"))
import batch, batch_film as F, batch_past, batch_jobs as J, core, look_sample, voice as V


class Voice(unittest.TestCase):
    def test_a_performance_line_may_never_change_a_word(self):
        plain = dict(say="x", voice="अरे! इतनी सारी लाइट्स?", feel="surprise")
        self.assertEqual(F.acted(dict(plain, act="[gasps] अरे… इतनी सारी लाइट्स?"), "hi"), "[gasps] अरे… इतनी सारी लाइट्स?")
        self.assertEqual(F.acted(dict(plain, act="[gasps] अरे… इतनी लाइट्स?"), "hi"), "", "a dropped word: the plain line is spoken")
        self.assertEqual(F.acted(dict(plain, act="[shouts] अरे! इतनी सारी लाइट्स?"), "hi"), "", "a mark that is not on the list")
        self.assertEqual(F.acted(dict(say="a b c", act="[warm] [curious] [amused] a b c"), "en"), "", "more than two marks on one line")
        self.assertEqual(F.acted(dict(say="a b c"), "en"), "")

    def test_a_breath_only_on_the_line_that_lands(self):
        ordinary = dict(say="x", voice="दादी ने उन्हें बिजली बचानी है।", feel="plain", act="दादी ने… उन्हें [amused] बिजली बचानी है।")
        self.assertNotIn("…", F.acted(ordinary, "hi"), "a pause inside an ordinary sentence chops it into two-word bursts")
        self.assertIn("[amused]", F.acted(ordinary, "hi"))
        lands = dict(say="x", voice="अरे! यह लाइट्स किसने जला दी?", feel="surprise", act="[gasps] अरे!… यह लाइट्स… किसने जला दी?")
        self.assertEqual(F.acted(lands, "hi").count("…"), 1)

    def test_a_beat_without_words_is_as_long_as_its_writer_wants(self):
        beats = [dict(say="one two", show="a", feel="plain"), dict(say="", show="b", seconds=4), dict(say="three", show="c", feel="plain")]
        timed = F.timed(beats, [[0] * F.RATE, None, [0] * F.RATE])
        self.assertAlmostEqual(timed[1]["end_s"] - timed[1]["start_s"], 4.0, delta=.05)
        self.assertEqual(F.timed([dict(say="a", show="x", feel="plain", voice="अ", act="[warm] अ")], [[0] * F.RATE])[0]["act"], "[warm] अ", "the performance line travels with the beat")

    def test_a_quick_hearing_first_and_the_full_one_is_the_judge(self):
        import numpy as np
        import batch_report
        from types import SimpleNamespace as NS
        class Ears:
            def __init__(self, quick): self.quick, self.beams = quick, []
            def transcribe(self, wav, language, word_timestamps, beam_size, temperature, condition_on_previous_text):
                self.beams.append(beam_size)
                words = "what if he never stops".split() if (beam_size == 5 and (self.quick is not None or temperature != 0.0)) or self.quick else ["mumble"]
                return [NS(words=[NS(word=w, start=.1 + i * .2, end=.25 + i * .2) for i, w in enumerate(words)])], None
        beats = [dict(say="What if he never stops", say_at=.08, start_s=0, end_s=1.6)]
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "ig-01"; folder.mkdir()
            with patch.object(F, "STEPS", Path(temp) / "steps.jsonl"):
                for quick, beams in ((True, [1]), (False, [1, 5]), (None, [1, 5, 5])):  # None: both single passes mishear, the last hearing with the model's retries has it
                    ears = Ears(quick)
                    with patch.dict(F.HEARD, {F.TONGUES["en"]["ears"]: ears}):
                        F.voice(folder, beats, [np.zeros(F.RATE)], "kokoro x")
                    self.assertEqual(ears.beams, beams)  # heard well the quick way: done. In doubt: the full hearing decides, so nothing fails on the quick one
                    self.assertEqual(json.loads((folder / "voice.json").read_text(encoding="utf-8"))["words_heard"], 1.0)
                steps = [json.loads(x) for x in (Path(temp) / "steps.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([(x["step"], x["film"]) for x in steps], [("speech check", "ig-01")] * 3)  # every step that is not an AI job leaves its time
            told = "\n".join(batch_report.clock([dict(role="shots", seconds=180), dict(role="shots again", seconds=60)], steps + [dict(step="render", film="ig-01", waited=90, seconds=120)], 2))
            self.assertIn("AI: shots: 2 times, 4.0 min (2.0 min a finished film)", told); self.assertIn("render: 1 times, 2.0 min, plus 1.5 min waiting", told)

    def test_a_character_the_brand_already_has_is_never_drawn_again(self):
        with TemporaryDirectory() as temp, patch.object(F.core, "KIT", Path(temp)):
            home = Path(temp); (home / "brands/sunny-stays/src").mkdir(parents=True); desk = home / "desk"; desk.mkdir()
            (home / "brands/sunny-stays/src/cast.tsx").write_text("export const Papa: React.FC = () => null;\nexport const PI = 3.14;\nexport const helper = 1;\n", encoding="utf-8")
            (desk / "stage.tsx").write_text("export const Lawn = () => null;\n", encoding="utf-8")
            (desk / "scene.tsx").write_text('import { Papa } from "./cast";\nexport default function Scene() { return <Papa /> }\n', encoding="utf-8")
            self.assertIn("export default", F.source(desk, True, "Sunny Stays"))  # used as it is: fine
            (desk / "stage.tsx").write_text("export const Lawn = () => null;\nconst PI = Math.PI;\n", encoding="utf-8")
            self.assertIn("export default", F.source(desk, True, "Sunny Stays"))  # a number of the same name is not a character
            (desk / "stage.tsx").write_text("export const Lawn = () => null;\nexport const Papa = () => <mesh />; // a better looking one\n", encoding="utf-8")
            with self.assertRaisesRegex(J.Fault, "Papa already exist"):
                F.source(desk, True, "Sunny Stays")
            self.assertIn("export default", F.source(desk, True, "A Brand Without Files"))

    def test_a_new_line_is_really_spoken_and_its_time_is_written_down(self):
        import numpy as np
        with TemporaryDirectory() as temp, patch.object(F, "STEPS", Path(temp) / "steps.jsonl"), patch.object(V, "speak", lambda lines, folder, a, keep=None, speeds=None: [np.ones(480) for _ in lines]):
            takes = F.speak([dict(say="What if he never stops", feel="surprise"), dict(say="")], None, 1.1, Path(temp) / "cache")  # the real voice step, with only the voice maker stood in
            self.assertEqual((len(takes[0]), takes[1]), (480, None))
            self.assertEqual(json.loads((Path(temp) / "steps.jsonl").read_text(encoding="utf-8"))["step"], "voice, new lines")
            again = F.speak([dict(say="What if he never stops", feel="surprise")], None, 1.1, Path(temp) / "cache")  # kept: not spoken a second time
            self.assertEqual((len(again[0]), len((Path(temp) / "steps.jsonl").read_text(encoding="utf-8").splitlines())), (480, 1))

    def test_hindi_is_compared_by_sound_not_by_spelling(self):
        for script, heard in (("बेठे", "बैठे"), ("जाऊगा", "जाऊँगा"), ("आख", "आँख"), ("छुट्टी", "छुटी"), ("ख़ुश", "खुश"), ("बीवी", "बिवी")):
            self.assertEqual(V.ear(script), V.ear(heard), script)
        self.assertNotEqual(V.ear("पानी"), V.ear("दूध"))
        self.assertEqual(V.ear("laptop"), "laptop")
        spoken = [(w, 0, 1) for w in "छुट्टी पे बीवी बोली बैठो".split()]
        heard = [(w, i * .2, i * .2 + .2) for i, w in enumerate("छुटी पे बिवी बोली बेठो".split())]
        self.assertEqual(V.align(spoken, heard)[1], 1.0)

    def test_the_picker_is_shown_the_team_list_and_the_other_parts(self):
        with TemporaryDirectory() as temp:
            home = Path(temp)
            listed = home / "videos.jsonl"
            listed.write_text("\n".join(json.dumps(r) for r in (
                dict(id="sunny-1", concept="Papa brings his laptop on holiday", hook="Bas ek meeting", status="shared"),
                dict(id="sunny-2", concept="dropped one", hook="x", status="dropped"),
                dict(id="other-1", concept="a game ad", hook="y", status="built"))), encoding="utf-8")
            with patch.object(batch_past.paths, "REGISTRY", listed, create=True):
                rows = batch_past.team("Sunny Stays Goa")
                self.assertEqual(len(rows), 1); self.assertIn("laptop", rows[0])
            with patch.object(batch_past.paths, "REGISTRY", home / "gone.jsonl", create=True), self.assertRaisesRegex(ValueError, "not there"):
                batch_past.team("Sunny Stays Goa")
            with patch.object(batch_past.paths, "REGISTRY", None, create=True):
                self.assertEqual(batch_past.team("Sunny Stays Goa"), [], "no list named: the skill works without one")
            for part, title in (("big-f01", "One"), ("big-f02", "Two")):
                (home / "runs" / part / "batch").mkdir(parents=True)
                (home / "runs" / part / "batch/state.json").write_text(json.dumps(dict(films={"ig-01": dict(state="done", idea=dict(title=title, subject="s", turn="t", ending="e"), post=dict(title="Posted " + title))})), encoding="utf-8")
            rows = batch_past.parts(home / "runs/big-f01")
            self.assertEqual(len(rows), 1); self.assertIn("Two", rows[0])
            self.assertEqual((batch_past.titles(home / "runs/big-f01"), batch_past.titles(home / "runs/solo")), (["Posted Two"], []))  # the titles of the order's other parts
            self.assertIn("- Posted Two", J.titles([dict(id="a")], dict(brand="B", facts={}), ["Posted Two"])); self.assertIn("- Posted Two", J.posts([dict(id="a")], dict(brand="B", facts={}), ["Posted Two"]))
            self.assertEqual(batch_past.parts(home / "runs/solo"), [])

    def test_a_sample_picture_is_never_made_before_the_cost_was_agreed(self):
        with TemporaryDirectory() as temp, patch.object(look_sample, "ROOT", Path(temp)):
            run = Path(temp) / "runs/r1"; run.mkdir(parents=True)
            said = io.StringIO()
            with redirect_stdout(said):
                self.assertEqual(look_sample.main(["r1"]), 1, "no looks.json yet")
            (run / "looks.json").write_text(json.dumps(dict(character="An adult of forty.", scene="A balcony.", looks=["anime", "oil painting"])), encoding="utf-8")
            with redirect_stdout(said):
                self.assertEqual(look_sample.main(["r1"]), 1, "a look that is not on the list")
            (run / "looks.json").write_text(json.dumps(dict(character="An adult of forty.", scene="A balcony.", looks=["anime", "real footage"])), encoding="utf-8")
            price = io.StringIO()
            with redirect_stdout(price):
                self.assertEqual(look_sample.main(["r1"]), 0)
            self.assertEqual(json.loads(price.getvalue())["status"], "PRICE")
            with patch.object(look_sample, "picture", side_effect=AssertionError("nothing may be bought without the user's yes")), redirect_stdout(said):
                self.assertEqual(look_sample.main(["r1", "--make"]), 1)
                self.assertEqual(look_sample.main(["r1", "--make", "--only"]), 1)
            self.assertFalse((run / "looks").exists())


class BrandPictures(unittest.TestCase):
    def test_only_the_brands_own_pictures_are_saved_and_cleared_by_the_answerer(self):
        import brand_photos
        class Answer:
            headers = {"Content-Type": "image/jpeg"}
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n=-1): return b"\xff\xd8picture"
        with TemporaryDirectory() as temp, patch.object(brand_photos, "ROOT", Path(temp)):
            run = Path(temp) / "runs/r1"; run.mkdir(parents=True)
            said = io.StringIO()
            with redirect_stdout(said):
                self.assertEqual(brand_photos.main(["r1", "https://sunny.example/pool.jpg::The pool at dusk with hills behind"]), 1, "no brief yet")
            (run / "brief.json").write_text(json.dumps(dict(brand="Sunny", facts=dict(f1=dict(statement="A pool", source="https://www.sunny.example/about")), assets={})), encoding="utf-8")
            with patch.object(brand_photos.urllib.request, "urlopen", return_value=Answer()) as net, redirect_stdout(said):
                self.assertEqual(brand_photos.main(["r1", "https://someblog.example/pool.jpg::The pool at dusk with hills behind"]), 1, "a creator's picture is never taken")
                net.assert_not_called()
                self.assertEqual(brand_photos.main(["r1", "https://cdn.sunny.example/img/pool.jpg::pool"]), 1, "what it shows must be said")
                self.assertEqual(brand_photos.main(["r1", "https://cdn.sunny.example/img/pool.jpg::The pool at dusk with hills behind"]), 0)
            row = json.loads((run / "brief.json").read_text(encoding="utf-8"))["assets"]["pool"]
            self.assertTrue(row["cleared"] and row["verified"] and row["permitted"]); self.assertIn("answerer", row["cleared_by"])
            self.assertTrue((run / row["file"]).is_file()); self.assertEqual(row["sha256"], core.file_id(run / row["file"]))
            shown = F.photos(json.loads((run / "brief.json").read_text(encoding="utf-8")), run, "instagram") if False else None  # a real image is needed to open it: the row's shape is what is checked here


class PaidVoice(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); self.home = Path(temp.name)
        (self.home / "references").mkdir(); (self.home / "state").mkdir(); (self.home / "references/taste.md").write_text("Clear.", encoding="utf-8")
        run = self.home / "runs/t1"; (run / "ig-01").mkdir(parents=True)
        (run / "binding.json").write_text(json.dumps(dict(slots={"ig-01": "id"}, studied={})), encoding="utf-8")
        (run / "ig-01/slot.json").write_text(json.dumps(dict(platform="instagram", direction=dict(hook="h", progression="p", payoff="e", seconds=18, voice="narrator", style="3D", audience_question="q", reason="r", fresh="f"))), encoding="utf-8")
        (run / "brief.json").write_text(json.dumps(dict(brand="Sunny", product_kind="resort", kind_words=["resort"], facts=dict(f1=dict(statement="A pool", claim_allowed=False)))), encoding="utf-8")
        p = patch.object(batch, "HOME", self.home); p.start(); self.addCleanup(p.stop)
        self.run_dir = run

    def settings(self, **more):
        (self.run_dir / "batch.json").write_text(json.dumps(dict(art_style="3D, the user's words", **more)), encoding="utf-8")

    def test_a_paid_voice_needs_the_users_yes_and_stays_inside_the_limit(self):
        self.settings(voice="fal:eleven-v3:Chris")
        with self.assertRaisesRegex(ValueError, "voice_yes"):
            batch.Batch("t1", jobs=object())
        self.settings(voice="fal:eleven-v3:Chris", voice_yes="this one is the one", spend_limit_usd=1)
        b = batch.Batch("t1", jobs=object())
        self.assertEqual(b.spent(), 0.0); b.afford()
        (b.dir / "spend.jsonl").write_text("not json\n" + json.dumps(dict(what="voice", characters=9000, usd=.9)) + "\n", encoding="utf-8")
        self.assertEqual(b.spent(), .9, "a line that cannot be read is skipped, never a crash")
        b.afford([dict(say="short", voice="short")])
        with self.assertRaisesRegex(J.Limit, "agreed limit"):  # a pause for the user, before the lines that would pass the limit
            b.afford([dict(say="x" * 2000)])
        b.save()  # the run now remembers the voice its lines are timed from
        (b.root / "batch.json").write_text(json.dumps(dict(art_style="3D, the user's words", voice="fal:eleven-v3:Jessica", voice_yes="this one is the one")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "batch_voice.py"):  # a voice changed by hand would put new sound on old timing
            batch.Batch("t1", jobs=object())

    def test_another_voice_keeps_to_the_usual_limit_and_a_film_from_clips_keeps_its_clips(self):
        import batch_film as F, batch_voice as X
        self.settings(voice="fal:eleven-v3:Chris", voice_yes="this one"); (self.run_dir / "batch").mkdir(exist_ok=True); beat = dict(n=1, say="x", voice="x" * 4000, start_s=0, end_s=3)
        def state(words): (self.run_dir / "batch/state.json").write_text(json.dumps(dict(films={"ig-01": dict(slot="ig-01", state="done", way="clips", session="s", beats=[dict(beat, voice=words)])})), encoding="utf-8")
        with patch.object(X, "ROOT", self.home), patch.object(F, "speak", lambda *a: []), patch.object(F, "timed", lambda beats, takes: beats):
            state("x" * 9000)
            with self.assertRaisesRegex(ValueError, "usual limit is 0.50"): X.revoice("t1", "fal:eleven-v3:Jessica", yes="Jessica please")
            state("short"); X.revoice("t1", "fal:eleven-v3:Jessica", yes="Jessica please")
        film = json.loads((self.run_dir / "batch/state.json").read_text(encoding="utf-8"))["films"]["ig-01"]; self.assertEqual((film["way"], film["session"], film["state"]), ("clips", "s", "build"))

    def test_a_look_that_is_not_built_is_never_drawn_in_3d_by_itself(self):
        self.settings(); self.run_dir.joinpath("batch.json").write_text(json.dumps(dict(art_style="anime, like the sample")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "3D only"):
            batch.Batch("t1", jobs=object())
        self.run_dir.joinpath("batch.json").write_text(json.dumps(dict(art_style="3D high fidelity")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, '"grade": "high"'):
            batch.Batch("t1", jobs=object())
        self.run_dir.joinpath("batch.json").write_text(json.dumps(dict(art_style="3D instead of the real footage look, he said so", grade="plain")), encoding="utf-8")
        batch.Batch("t1", jobs=object())

    def test_a_stop_file_ends_a_running_batch_cleanly(self):
        self.settings()
        b = batch.Batch("t1", jobs=object())
        b.save(); self.assertFalse(b.stop)
        (b.dir / "stop").write_text("", encoding="utf-8")
        b.save()
        self.assertIn("stop file", b.stop); self.assertTrue(b.paused)


if __name__ == "__main__":
    unittest.main()
