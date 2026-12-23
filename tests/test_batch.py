"""The batch engine with every AI job and every render replaced by a stand-in. No provider, no voice, no video."""
import json, sys, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import batch, batch_film as F
from batch_jobs import Fault, Jobs, Limit, exactly, seen, yes

DIRECTION = dict(hook="A silly question", progression="Question, fact, absurd end", payoff="A loud change", seconds=18, voice="narrator", style="3D", audience_question="What happens?")


class Stand:
    """Answers every job from a script of what should go wrong."""

    def __init__(self, bad_scripts=(), bad_films=(), form="yes", answer="fix"):
        self.answer = answer
        self.bad_scripts, self.bad_films, self.form, self.calls, self.n, self.given = list(bad_scripts), list(bad_films), form, [], 0, {}

    def ask(self, role, film, prompt, need, **how):
        self.calls.append(role); self.n += 1
        if role == "ideas":
            self.given[film] = [f"i{self.n}-{k}" for k in range(6)]
            return dict(ideas=[dict(id=i, title=f"Idea {i}", subject=f"subject {i}", fact="f1", setup="s", turn="t", ending=f"ending {k}", ending_device="".join("abcdefghij"[int(c)] for c in f"{self.n}{k}") + "trick") for k, i in enumerate(self.given[film])])
        if role == "picker":
            ids = self.given[film]
            return dict(verdicts={i: dict(make="yes", repeat="new", reason="fine") for i in ids}, ranking=ids)
        if role == "script":
            return dict(title="A film", name_on="the sign in beat 2", facts=["f1"], beats=[dict(say="What if he never stops?", show="He lifts a log", feel="plain"),
                        dict(say="The game says too heavy.", show="A tag pops up", feel="turn"), dict(say="Oh. Look! A log.", show="A log taps him", feel="surprise")])
        if role == "reader":
            out = {}
            for slot in film.split(","):
                no = slot in self.bad_scripts
                if no: self.bad_scripts.remove(slot)
                out[slot] = dict(understood="no" if no else self.form, retell="he lifts logs", like="yes", curious="yes", unclear="the barn" if no else "", why="")
            return dict(scripts=out, alike=[])
        if role == "truth":
            return dict(scripts={slot: dict(unsupported="no", banned="no", same="yes", problem="") for slot in film.split(",")})
        if role == "answerer":
            return dict(decision=self.answer, fix="Say why the barn matters", reason="one line is unclear")
        if role == "viewer answers":
            no = film in self.bad_films
            if no: self.bad_films.remove(film)
            return dict(understood="yes", liked="yes", what_is_it="a game", knows_kind="yes", faults=[dict(second=3, what="hand misses the log", how_bad="must")] if no else [],
                        child="no", robot="no", other_brand="no", money_or_link="no", words_cut="no")
        if role == "titles":
            return dict(films={f["slot"]: dict(title=f"Title for {f['slot']} \u2014 really", description="A line. https://x.example", hashtags=["#Logs", "#logs", "#two", "#three", "bad tag"]) for f in self.films()})
        raise AssertionError(role)

    def run(self, role, film, prompt, **how):
        self.calls.append(role)
        if role.startswith("scene") and "look" not in role: self.scenes = getattr(self, "scenes", []) + [(role, film, "already made" in prompt)]
        return ("DONE" if role == "scene look" else "a worker carries logs"), "session-1"


def machine(test, film=None):
    """Stand-ins for the voice, the build and the render."""
    def make(folder, key, frames, video):
        if film: film()
        return video  # the suite forbids touching a video file, so none is written
    for name, fake in dict(keep=lambda home, build, key: (home.mkdir(parents=True, exist_ok=True), (home / "stage.tsx").write_text("export const x = 1")), restore=lambda home, desk: None,
                           speak=lambda beats, *a: [range(int(F.RATE * 1.1 * len(b["say"].split()))) if b.get("say") else None for b in beats], voice=lambda *a: None,
                           desk=lambda folder, *a, **k: (folder.mkdir(parents=True, exist_ok=True), (folder / "stage.tsx").write_text("export const x = 1"), (folder / "fine.txt").write_text(str(bool(a[3:] and a[3])))) and "", source=lambda d, first=False: "export default", cues_of=lambda d, s: dict(bed="warm", cues=[]),
                           stage=lambda *a: Path("."), measure=lambda *a: "", draw=lambda *a: ["look-1.jpg"], film=make,
                           sheets=lambda *a: dict(clip=["clip-1.jpg", "words.md"], buttons=[], loudness="", effects=0)).items():
        p = patch.object(F, name, fake); p.start(); test.addCleanup(p.stop)
    p = patch.object(batch.shutil, "copyfile", lambda *a: None); p.start(); test.addCleanup(p.stop)
    p = patch.object(batch.P, "board", lambda b, home: (home / "board.failed").write_text("no board in this test")); p.start(); test.addCleanup(p.stop)  # the coded way, unless a test gives the format a board


class BatchTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); self.home = Path(temp.name)
        (self.home / "references").mkdir(); (self.home / "state").mkdir(); (self.home / "references/taste.md").write_text("Clear and likeable.", encoding="utf-8")
        run = self.home / "runs/t1"; run.mkdir(parents=True)
        slots = {k: dict(platform=p, direction=dict(DIRECTION, seconds=s)) for k, p, s in (("ig-01", "instagram", 18), ("ig-02", "instagram", 18), ("yt-01", "youtube", 19))}
        (run / "binding.json").write_text(json.dumps(dict(slots={k: "id" for k in slots}, studied={})), encoding="utf-8")
        for k, v in slots.items():
            (run / k).mkdir(); (run / k / "slot.json").write_text(json.dumps(v), encoding="utf-8")
        (run / "brief.json").write_text(json.dumps(dict(brand="Neuphoria", product_kind="mobile game", kind_words=["game"], no_go=["blood"], facts=dict(f1=dict(statement="Logs stack", claim_allowed=False)))), encoding="utf-8")
        (run / "batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words")), encoding="utf-8")
        p = patch.object(batch, "HOME", self.home); p.start(); self.addCleanup(p.stop)

    def go(self, stand, **more):
        machine(self, **more)
        b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
        return b, b.go()

    def test_only_some_films_now_the_rest_later(self):
        machine(self)
        stand = Stand(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.assertEqual((b.go()["made"], b.go()["asked"]), (1, 1))
        rest = Stand(); b = batch.Batch("t1", lanes=2, jobs=rest); rest.films = lambda: b.mine
        out = b.go()
        self.assertEqual((out["made"], out["asked"], rest.calls.count("viewer")), (3, 3, 2))

    def test_asked_for_three_delivers_three_and_asks_nobody(self):
        stand = Stand(bad_scripts=["ig-02", "ig-02", "ig-02"], bad_films=["yt-01"])
        b, out = self.go(stand)
        self.assertEqual((out["state"], out["made"], out["asked"]), ("DONE", 3, 3))
        films = b.s["films"]
        self.assertEqual(films["ig-02"]["tries"], 2, "two fixes did not clear it, so the next idea took its place")
        self.assertEqual(films["yt-01"]["redo"], 1, "the viewer's fault was fixed once")
        decisions = [json.loads(x) for x in (b.dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(d["decision"] == "replace" and d["film"] == "ig-02" for d in decisions))
        self.assertTrue(any(d["decision"] == "fix" and d["film"] == "yt-01" for d in decisions))
        posting = json.loads((b.root / "films/posting.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(posting), ["ig-01", "ig-02", "yt-01"])
        self.assertNotRegex(posting["ig-01"]["title"] + posting["ig-01"]["description"], "\u2014|http")
        self.assertEqual(posting["ig-01"]["hashtags"], ["#logs", "#two", "#three"])
        report = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertIn("3 of 3 films made", report); self.assertIn("Decided for you", report)
        self.assertEqual(len((self.home / "state/made.jsonl").read_text(encoding="utf-8").splitlines()), 3)

    def test_a_loose_answer_is_decided_not_a_stop(self):
        b, out = self.go(Stand(form="Mostly yes"))
        self.assertEqual((out["state"], out["made"]), ("DONE", 3))
        self.assertNotIn("answerer", b.jobs.calls, "a yes with one more word is a yes")

    def test_a_film_that_uses_up_four_ideas_is_named_short(self):
        b, out = self.go(Stand(form="no"))
        self.assertEqual((out["state"], out["made"]), ("SHORT", 0))
        self.assertTrue(all(f["tries"] == batch.TRIES for f in b.s["films"].values()))
        self.assertIn("NOT made", (b.root / "films/report.md").read_text(encoding="utf-8"))

    def test_same_fault_on_three_films_stops_and_says_so(self):
        def broken(): raise Fault("Render failed: no graphics card")
        b, out = self.go(Stand(), film=broken)
        self.assertEqual((out["state"], out["made"]), ("STOPPED", 0))
        self.assertIn("Render failed", out["fault"])
        self.assertIn("STOPPED: Fault Render failed", (b.root / "films/report.md").read_text(encoding="utf-8"))

    def test_started_again_it_does_nothing_twice(self):
        first = Stand(); self.go(first)
        again = Stand(); b = batch.Batch("t1", lanes=3, jobs=again); again.films = lambda: b.s["films"].values()
        out = b.go()
        self.assertEqual((out["made"], again.calls), (3, []))

    def test_a_surprise_line_gets_its_pause_and_beats_touch(self):
        beats = [dict(say="One two three", show="a"), dict(say="", show="b", seconds=1), dict(say="Oh. Look!", show="c", feel="surprise")]
        timed = F.timed(beats, [range(F.RATE), None, range(F.RATE // 2)])
        self.assertEqual([t["start_s"] for t in timed[1:]], [t["end_s"] for t in timed[:-1]])
        self.assertAlmostEqual(timed[2]["say_at"] - timed[2]["start_s"], F.PAUSE["surprise"] + F.LEAD, places=3)
        self.assertEqual(round(timed[-1]["end_s"] * F.FPS, 6) % 1, 0)
        self.assertIn("Cut about", F.fits(timed, 1)); self.assertEqual(F.fits(timed, 4), "")

    def test_sound_effects_are_capped_and_known(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "cues.json"
            path.write_text(json.dumps(dict(bed="warm", cues=[["pop", i * .2, i / 50] for i in range(50)])), encoding="utf-8")
            cues = F.cues_of(Path(temp), 10)
            self.assertEqual(len(cues["cues"]), int(10 * F.PER_SECOND)); self.assertEqual(cues["cues"], sorted(cues["cues"], key=lambda c: c[1]))
            path.write_text(json.dumps(dict(bed="warm", cues=[["laser", 1]])), encoding="utf-8")
            with self.assertRaises(Fault): F.cues_of(Path(temp), 10)

    def test_a_wrong_form_is_asked_again_in_the_same_session(self):
        with TemporaryDirectory() as temp:
            jobs = Jobs(Path(temp) / "jobs.jsonl"); replies = iter(["Sure! Here it is", '{"decision":"ship","reason":"clear"}']); seen = []
            jobs.call = lambda folder, model, prompt, system, tools="", resume=None, timeout=0: seen.append(resume) or dict(result=next(replies), session_id="s1", usage={})
            self.assertEqual(jobs.ask("answerer", "ig-01", "decide", ["decision", "reason"])["decision"], "ship")
            self.assertEqual(seen, [None, "s1"]); self.assertTrue(yes("Yes.") and yes("Mostly yes") and not yes(None) and not yes("Yes and no") and not yes("Not really"))

    def test_out_of_jobs_stops_as_it_is_and_goes_on_when_started_again(self):
        class Capped(Stand):
            def run(self, role, film, prompt, **how):
                if role == "viewer": raise Limit("The batch reached its limit of 9 jobs")
                return super().run(role, film, prompt, **how)
        b, out = self.go(Capped())
        self.assertEqual((out["state"], out["made"]), ("PAUSED", 0)); self.assertIn("limit", out["fault"])
        self.assertIn("PAUSED, nothing is broken", (b.root / "films/report.md").read_text(encoding="utf-8"))
        self.assertEqual({f["state"] for f in b.s["films"].values()}, {"build", "script"}, "the second film of a format waits with its script until the first has left its stage")
        self.assertEqual({f["tries"] for f in b.s["films"].values()}, {1})
        again = Stand(); b = batch.Batch("t1", lanes=3, jobs=again); again.films = lambda: b.mine
        self.assertEqual((b.go()["made"], again.calls.count("script")), (3, 1), "scripts that passed are kept, only the one that waited is written")

    def test_first_film_of_a_format_builds_the_stage_and_the_rest_use_it(self):
        stand = Stand(); b, out = self.go(stand)
        self.assertEqual(out["made"], 3)
        firsts = [film for role, film, onstage in stand.scenes if role == "scene" and not onstage]
        later = [film for role, film, onstage in stand.scenes if role == "scene on stage" and onstage]
        self.assertEqual((len(firsts), len(later)), (2, 1), "two formats, so two first films, and the third film is shot on a ready stage")
        self.assertIn("yt-01", firsts); self.assertEqual({later[0], *firsts}, {"ig-01", "ig-02", "yt-01"})
        again = Stand(); (self.home / "runs/t1/batch/state.json").unlink()
        b = batch.Batch("t1", lanes=3, jobs=again); again.films = lambda: b.mine; b.go()
        self.assertEqual({role for role, film, onstage in again.scenes}, {"scene on stage"}, "a later run of the same brand needs no first film")

    def test_the_high_fidelity_grade_has_its_own_stage_and_its_own_rules(self):
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="3D", grade="high")), encoding="utf-8")
        seen = []
        class Spy(Stand):
            def run(self, role, film, prompt, **how):
                if role.startswith("scene") and "look" not in role: seen.append(prompt)
                return super().run(role, film, prompt, **how)
        b, out = self.go(Spy())
        self.assertEqual(out["made"], 3)
        self.assertTrue(b.fine and all("HIGH FIDELITY grade" in p and "FINE.md" in p for p in seen))
        self.assertTrue(all(home.name.endswith("-fine") for home in b.stages.iterdir()), "a plain stage of the same format is never used for it")
        self.assertEqual((b.dir / "ig-01/t1/desk/fine.txt").read_text(), "True")

    def test_a_run_keeps_the_grade_it_started_in(self):
        b, out = self.go(Stand())
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="3D", grade="high")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "started in the plain grade"):
            batch.Batch("t1", jobs=Stand())
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="3D", grade="hi-fi")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, '"grade" is "plain" or "high"'):
            batch.Batch("t1", jobs=Stand())

    def test_three_replaced_films_are_not_a_fault_of_the_skill(self):
        stand = Stand(bad_films=["ig-01"] * 3 + ["ig-02"] * 3 + ["yt-01"] * 3); b, out = self.go(stand)
        self.assertEqual((out["state"], out["made"]), ("DONE", 3)); self.assertEqual({f["tries"] for f in b.s["films"].values()}, {2})
        self.assertFalse((b.dir / "faults.jsonl").is_file(), "a replaced film is the batch working as meant")

    def test_a_script_the_checker_did_not_clear_is_not_built(self):
        class Vague(Stand):
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "truth": got["scripts"] = {k: dict(v, unsupported="No, but it promises more") for k, v in got["scripts"].items() if k != "yt-01"}
                return got
        b, out = self.go(Vague(answer="ship"))
        self.assertEqual(out["made"], 0, "a missing answer and a yes with a but are both no pass, and the answerer cannot ship them")

    def test_a_never_allowed_thing_needs_what_and_where(self):
        self.assertEqual([seen(x) for x in ("no", "No.", "", None, "none seen", "Nope", "not seen", "-", False, "Not that I saw.")], [""] * 10)
        self.assertTrue(seen("No, but the caption 'A log' is cut off at 9 s"), "a no with a finding behind it is a finding")
        self.assertEqual([seen(x) for x in ("No children", "None visible", "No, all captions are fully visible")], [""] * 3)
        self.assertTrue(yes(True) and yes("true") and exactly("Yes.", "yes") and exactly(True, "yes") and exactly("no", "no"))
        self.assertFalse(exactly("Yes, but the last line promises more", "yes") or exactly(None, "yes") or exactly("a child in beat 2", "no"))
        self.assertEqual(seen("the caption 'Oh look' is cut at the right edge at 9 s"), "the caption 'Oh look' is cut at the right edge at 9 s")
        self.assertIn("did not say where", seen("Yes"))

    def test_the_answerer_is_told_what_was_fixed_before(self):
        stand = Stand(bad_films=["yt-01", "yt-01"]); b, out = self.go(stand)
        self.assertEqual((out["made"], b.s["films"]["yt-01"]["redo"], b.s["films"]["yt-01"]["tries"]), (3, 2, 1))
        self.assertEqual(len(b.s["films"]["yt-01"]["fixed"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
