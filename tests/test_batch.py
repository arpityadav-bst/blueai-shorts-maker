"""The batch engine with every AI job and every render replaced by a stand-in. No provider, no voice, no video."""
import json, re, sys, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import batch, batch_clear as C, batch_film as F, batch_story as S
import batch_jobs as J
from batch_jobs import Fault, Jobs, Limit, exactly, seen, yes

DIRECTION = dict(hook="A silly question", progression="Question, fact, absurd end", payoff="A loud change", seconds=18, voice="narrator", style="3D", audience_question="What happens?")


class Stand:
    """Answers every job from a script of what should go wrong."""
    every = J.Jobs.every

    def __init__(self, bad_scripts=(), bad_films=(), form="yes", answer="fix"):
        self.answer = answer
        self.bad_scripts, self.bad_films, self.form, self.calls, self.n, self.given = list(bad_scripts), list(bad_films), form, [], 0, {}

    def ask(self, role, film, prompt, need, **how):
        self.calls.append(role); self.n += 1
        if role == "ideas":
            self.given[film] = [f"i{self.n}-{k}" for k in range(int(prompt.split()[1]))]
            return dict(ideas=[dict(id=i, title=f"Idea {i}", subject=f"subject {i}", fact="f1", turn="only the log helps", words="told", **{p: f"the {p} of {i}" for p in S.FORM}) for i in self.given[film]])
        if role == "picker" and film == "the whole set":
            return dict(same={}, order={})
        if role == "picker":
            ids = self.given[film]
            return dict(verdicts={i: dict(send=8, brand=7, story="yes", repeat="new", reason="fine") for i in ids}, ranking=ids)
        if role == "script":
            return dict(title="A film", name_on="the sign in beat 2", facts=["f1"], beats=[dict(say="What if he never stops?", show="He lifts a log", feel="plain"), dict(say="", show="The log grows", feel="plain"),
                        dict(say="The game says too heavy.", show="A tag pops up", feel="turn"), dict(say="Oh. Look! A log.", show="A log taps him", feel="surprise"), dict(say="", show="He sits on the log and rests", feel="plain")])
        if role == "key":  # what a stranger must get, and what an eye sees of each picture
            return dict(scripts={slot: dict(questions=[dict(ask=f"question {i} of {slot}", answer=f"answer {i} of {slot}", vital="yes") for i in range(4)], camera=[f"something brown, {i}" for i in range(9)]) for slot in film.split(",")})
        if role in ("stranger answers", "viewer answers"):
            if role == "viewer answers": self.filmed = getattr(self, "filmed", set()) | {film}
            return dict(answers=dict({str(i): f"he {i}" for i in range(1, 5)}, finished=self.form, send="my brother: this is you", comment="same"))
        if role == "marker":
            out = {}
            for one in film.split(","):
                slot = one.split("#")[0]; no = slot not in getattr(self, "filmed", set()) and slot in self.bad_scripts
                out[one] = dict(marks={str(i): dict(got="no" if no else "yes", instead="a tree" if no else "") for i in range(1, 5)}, remarks=[])
            for slot in {x.split("#")[0] for x in film.split(",")} - getattr(self, "filmed", set()):
                if slot in self.bad_scripts: self.bad_scripts.remove(slot)  # all who read this version stumbled
            return dict(scripts=out)
        if role == "heart":  # what carries the film, and whether a new script still has it
            return dict(moment="the log grows until it touches the sky", before="he lifts a small log")
        if role == "heart check":
            return dict(moment_there="yes", before_there="yes", missing="")
        if role == "beside the film before":
            return dict(opened="yes", better=getattr(self, "better", "same"), why="its joke is told")
        if role == "one list":
            return dict(causes=[dict(remarks=[int(x)], where="beat 2", cause=text, do="show it plainly", habit="") for x, text in re.findall(r"(?m)^(\d+)\. \(person \d+\) (.*)$", prompt)])
        if role == "eyes":
            return dict(opened="yes", pictures={"0.5s": dict(see="a man", unsure="", wrong="")})
        if role == "eyes marker":
            return dict(faults=[])
        if role == "answerer":
            return dict(mend=[], left={"1": "it belongs to the joke"})
        if role == "truth":
            return dict(scripts={slot: dict(unsupported="no", banned="no", same="yes", problem="") for slot in film.split(",")})
        if role == "viewer looks again":
            no = film in self.bad_films
            if no: self.bad_films.remove(film)
            return dict(watched="yes", remembered="the log game, to stack logs", only_words="no", too_fast="no", knows_kind="yes", faults=[dict(second=3, what="hand misses the log", how_bad="must")] if no else [],
                        child="no", robot="no", other_brand="no", money_or_link="no", words_cut="no", name_lost="no", place="no")
        if role == "titles":
            return dict(films={f["slot"]: dict(title=f"Title for {f['slot']} \u2014 really", description="A line. https://x.example", hashtags=["#Logs", "#logs", "#two", "#three", "bad tag"]) for f in self.films()})
        if role == "titles reader":  # the blind reader of the posting text stops at one film's title
            if getattr(self, "reader_fails", False): raise Fault("the reader gave no answer")
            self.read_posts = json.loads(prompt[prompt.index("["):prompt.index("TRUE THINGS")])
            return dict(films={f["slot"]: dict(problem_found="yes" if f["slot"] == "yt-01" else "no", problem="promises a race that never happens") for f in self.films()})
        if role == "titles again":
            self.mended = json.loads(prompt[prompt.index("["):prompt.index("TITLES ALREADY IN USE" if "TITLES ALREADY IN USE" in prompt else "Rules:")]); self.told_taken = "TITLES ALREADY IN USE" in prompt
            return dict(films={r["id"]: dict(title="Why does he never stop?", **({} if getattr(self, "thin", False) else dict(description="One line.", hashtags=["#logs"]))) for r in self.mended})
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
                           desk=lambda folder, *a, **k: (folder.mkdir(parents=True, exist_ok=True), (folder / "stage.tsx").write_text("export const x = 1"), (folder / "fine.txt").write_text(str(bool(a[3:] and a[3])))) and "", source=lambda d, first=False, brand=None: "export default", cues_of=lambda d, s: dict(bed="warm", cues=[]),
                           stage=lambda *a: Path("."), measure=lambda *a, **how: "", draw=lambda *a: ["look-1.jpg"], bare=lambda *a: ["still-1.jpg"], film=make,
                           sheets=lambda *a: dict(clip=["clip-1.jpg", "words.md"], buttons=[], loudness="", effects=0)).items():
        p = patch.object(F, name, fake); p.start(); test.addCleanup(p.stop)
    p = patch.object(C, "glimpses", lambda *a, **k: ["seen-1.jpg", "heard.md"]); p.start(); test.addCleanup(p.stop)
    p = patch("batch_facts.measured", lambda *a, **k: {}); p.start(); test.addCleanup(p.stop)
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
        p = patch("batch_past.fresh", lambda *a, **k: None); p.start(); self.addCleanup(p.stop)  # the real one pulls the team's list over the network

    def go(self, stand, **more):
        machine(self, **more)
        b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
        return b, b.go()

    def test_an_end_card_only_when_the_order_asked_for_one(self):
        machine(self)
        added = []
        p = patch.object(batch.endcard, "add", lambda video, brand, kind="", photo=None: added.append((Path(video).name, brand, kind)) or 99.0); p.start(); self.addCleanup(p.stop)
        stand = Stand(); b = batch.Batch("t1", lanes=3, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        b.go(); self.assertEqual(added, [], "no end card unless the order says so")
        (self.home / "runs/t1/request.json").write_text(json.dumps(dict(order=dict(end_card="yes"))), encoding="utf-8")
        stand = Stand(); b = batch.Batch("t1", lanes=3, jobs=stand, only=["yt-01"]); stand.films = lambda: b.mine
        b.go(); self.assertEqual((added, b.s["films"]["yt-01"]["seconds"]), ([("yt-01.mp4", b.brief["brand"], str(b.brief.get("product_kind") or ""))], 99.0))
        self.assertIn("end card was added by code", (b.root / "films/report.md").read_text(encoding="utf-8"))
        def broken(*a, **k): raise RuntimeError("ffmpeg fell over")
        with patch.object(batch.endcard, "add", broken):  # a card that cannot be added never costs a film that passed its viewer
            stand = Stand(); b = batch.Batch("t1", lanes=3, jobs=stand, only=["ig-02"]); stand.films = lambda: b.mine
            self.assertEqual((b.go()["made"], b.s["films"]["ig-02"]["tries"]), (1, 1))
        b.root.joinpath("films").mkdir(exist_ok=True); one = next(f for f in b.s["films"].values() if f["state"] == "done"); more = batch.Batch(b.root.name, jobs=Stand(), only=[next(k for k in b.s["films"] if k != one["slot"])]); more.report(0)
        self.assertIn(one["slot"], json.loads((b.root / "films/posting.json").read_text(encoding="utf-8")), "a second sitting never forgets the films of the first")
        self.assertIn("delivered without it", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))

    def test_the_film_that_draws_the_place_is_held_against_a_real_picture(self):
        machine(self)
        asked = []
        class Seeing(Stand):
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "viewer looks again":
                    held = "- place: " in prompt; asked.append((film, held, "real-place.jpg" in prompt))
                    if held and not getattr(self, "told", False):
                        self.told = True; got["place"] = "The real cottages have one floor, the drawn ones two"
                return got
        stand = Seeing(); b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
        b.photos = {p: dict(front=dict(file="front.jpg", path="x.jpg", shows="the row of cottages", ratio=1.5, row={})) for p in b.photos}
        with patch.object(F, "real_beside", lambda photo, folder: photo["shows"] if photo else ""):
            out = b.go()
        self.assertEqual(out["made"], 3)
        firsts = {film for film, place, shown in asked if place}
        self.assertTrue(firsts and all(shown for _, place, shown in asked if place))  # only the films that draw a format's place get the photo and the question
        self.assertLess(len(firsts), 3)
        self.assertIn("The drawn place or thing is not the real one", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))

    def test_a_stage_is_kept_when_only_the_story_of_its_first_film_failed(self):
        machine(self)
        kept, dull, times = [], [], []
        class Dull(Stand):  # the first film that is viewed is clean to look at but its story stops in the middle, also after two mendings: it is replaced
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "viewer answers" and not dull:
                    dull.append(film)
                if role == "viewer answers" and dull[0] == film and times.append(1) is None and len(times) <= 7: got["answers"]["finished"] = "no"
                return got
        old = F.keep
        with patch.object(F, "keep", lambda home, build, key: (kept.append(key), old(home, build, key))):
            stand = Dull(answer="fix"); b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
            out = b.go()
        self.assertEqual((out["made"], b.s["films"][dull[0]]["tries"]), (3, 2))
        self.assertIn(dull[0], kept, "the stage of the replaced first film was kept: the picture was clean, only the story failed")
        self.assertEqual(kept.count(dull[0]), 1); self.assertEqual(b.s["films"][dull[0]]["way"], "code" if not (b.home(b.cards[dull[0]]) / "board.json").is_file() else "player")

    def test_a_bought_look_is_made_from_moving_clips_inside_the_agreed_cost(self):
        import batch_paint
        from PIL import Image
        run = self.home / "runs/t1"
        bought = []
        def still(prompt, refs, out, ticket=None, accepted=None):
            accepted(); bought.append((Path(out).name, len(refs), prompt)); Image.new("RGB", (90, 160), (40 * (len(bought) % 6), 40 * (len(bought) // 6 % 6), 90)).save(out); return .04
        clips, lying = [], []
        def clip(image, prompt, out, ticket=None, accepted=None):
            accepted(); clips.append(prompt); Path(out).write_bytes(b"a moving clip"); return .1
        class Paints(Stand):  # the writers and viewers of the picture way
            def ask(self, role, film, prompt, need, **how):
                if role in ("look sheets", "look sheets again"):
                    self.calls.append(role); return dict(cast=[dict(name="Papa", looks="a tall man of fifty in a green kurta"), dict(name="the aunt", looks="a woman of forty five in a pink sari")], place="a row of timber cottages on a lawn")
                if role == "sheets viewer":
                    self.calls.append(role); return dict(under_18="the one in the hoodie could be 16" if getattr(self, "refuses", False) else "no", wrong="no", words="no", cast_look="yes", place_look="no" if getattr(self, "photo_like", 0) and not self.calls.count("sheets viewer") > 1 else "yes", people=2)
                if role == "pictures look":
                    self.calls.append(role); first = not getattr(self, "looked", set()) or film not in self.looked; self.looked = getattr(self, "looked", set()) | {film}
                    shown = re.findall(r"(?m)^(\d+): ", prompt)  # the beats this look is about: all of them, then only the ones made again
                    return dict(beats={n: dict(ok="no" if first and n == "1" else "yes", problem="the wrong person holds the log") for n in shown})
                return super().ask(role, film, prompt, need, **how)
            def run(self, role, film, prompt, **how):
                if role.startswith("pictures"):
                    self.calls.append(role); n = len(next(f for f in self.films() if f["slot"] == film)["beats"])
                    words = "Papa stands in the middle of the lawn and lifts a heavy log with both hands while the aunt watches from the left, seen wide"
                    return json.dumps(dict(bed="warm", shots=[dict(n=i, picture=f"{words}, moment {i} of {film}{' told again' if role == 'pictures again' else ''}", motion="Papa slowly lowers the log and starts to laugh at the aunt", sound="pop" if i == 2 else "") for i in (range(1, n + 1) if role != "pictures again" else [1])])), "session-p"
                return super().run(role, film, prompt, **how)
        look = dict(art_style="anime, the user's words", way="clips", look="anime")
        (run / "batch.json").write_text(json.dumps(dict(look, way="pictures", cost_yes="yes", spend_limit_usd=5)), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "still pictures is never made"):  # a slideshow is refused, whatever was agreed
            batch.Batch("t1", lanes=3, jobs=Paints())
        (run / "batch.json").write_text(json.dumps(look), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Nothing is bought without the three"):  # no agreed cost, no limit: nothing starts
            batch.Batch("t1", lanes=3, jobs=Paints())
        machine(self)
        (run / "batch.json").write_text(json.dumps(dict(look, look="oil paint", cost_yes="yes", spend_limit_usd=5)), encoding="utf-8")
        with patch.object(batch_paint.M, "still", still), patch.object(batch_paint.M, "clip", clip), patch.object(batch_paint.M, "shape", lambda video: (912, 512, 6.0) if lying else (512, 912, 6.0)), patch.object(batch_paint, "place", lambda folder, files: None), patch.object(batch_paint.look_sample, "key", lambda: "k"):
            stand = Paints(); stand.refuses = True; b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
            out = b.go()  # the people of this look do not pass a blind viewer, twice: the batch stops at once and no other idea, script or voice is spent on it
        self.assertEqual((out["state"], out["made"]), ("STOPPED", 0), out); self.assertIn("This look cannot be made", out["fault"])
        self.assertEqual((stand.calls.count("look sheets"), stand.calls.count("look sheets again"), stand.calls.count("sheets viewer")), (1, 1, 2))
        self.assertEqual(len(bought), 3)  # the people twice, with new words the second time; the place had passed and is not paid for again
        self.assertTrue(all(f["tries"] == 1 for f in b.s["films"].values()) and "ideas" not in stand.calls[stand.calls.index("look sheets"):])
        bought.clear(); shutil_rm = __import__("shutil").rmtree; shutil_rm(run / "batch"); shutil_rm(self.home / "state/stages", ignore_errors=True)
        (run / "batch.json").write_text(json.dumps(dict(look, cost_yes="yes, 2 dollars is fine", spend_limit_usd=0.05)), encoding="utf-8")
        with patch.object(batch_paint.M, "still", still), patch.object(batch_paint.M, "clip", clip), patch.object(batch_paint.M, "shape", lambda video: (912, 512, 6.0) if lying else (512, 912, 6.0)), patch.object(batch_paint, "place", lambda folder, files: None), patch.object(batch_paint.look_sample, "key", lambda: "k"):
            stand = Paints(); b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()
            out = b.go()
            self.assertEqual((out["state"], out["made"]), ("PAUSED", 0), out); self.assertIn("agreed limit of 0.05", out["fault"])  # it stops before it would pass what the user agreed to
            self.assertLessEqual(len(bought), 1)
            (run / "batch.json").write_text(json.dumps(dict(look, cost_yes="yes, 2 dollars is fine", spend_limit_usd=5)), encoding="utf-8")
            stand = Paints(); stand.photo_like = 1; b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values()  # the place comes out like a photograph the first time
            out = b.go()
        self.assertEqual((out["state"], out["made"], {f["way"] for f in b.s["films"].values()}), ("DONE", 3, {"clips"}), out)
        self.assertNotIn("scene", stand.calls); self.assertNotIn("shots", stand.calls)  # nothing is drawn in 3D for a bought look
        sheets = [x for x in bought if x[1] == 0]; stills = [x for x in bought if x[1] == 2]
        self.assertTrue(stills and all("exactly the ones on the first reference picture" in p for _, _, p in stills))  # every picture of a film is made from the two sheets
        self.assertEqual((len(sheets), len(sheets) + len(stills), stand.calls.count("look sheets again")), (3, len(bought), 0))  # the people once; the place twice, because the first one looked like a photograph: only the sheet that failed is made again, and nobody is described anew for it
        beats = sum(len(f["beats"]) for f in b.s["films"].values())
        self.assertEqual((stand.calls.count("pictures again"), len(stills)), (3, beats + 3))  # one picture of each film was refused by the blind viewer and made again, the others were bought once
        self.assertEqual(len(clips), beats)  # every beat moves: one clip each, and none was bought for a picture that was refused
        play = json.loads((b.folder(b.s["films"]["ig-01"]) / "desk/play.json").read_text(encoding="utf-8")) if (b.folder(b.s["films"]["ig-01"]) / "desk/play.json").is_file() else None
        self.assertTrue(play is None or all(s["file"].endswith(".mp4") and 0 < s["rate"] <= 1 for s in play["shots"]))
        spent = [json.loads(x) for x in (b.dir / "spend.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(len(spent) >= beats and abs(b.spent() - sum(x["usd"] for x in spent)) < 1e-6 and b.spent() <= 5)
        self.assertIn("anime", str(b.home(b.cards["ig-01"])))
        cues = json.loads((b.folder(b.s["films"]["ig-01"]) / "desk/cues.json").read_text(encoding="utf-8")) if (b.folder(b.s["films"]["ig-01"]) / "desk/cues.json").is_file() else None
        report = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertIn("Pictures,", report); self.assertIn("Clips,", report); self.assertIn("of 5.00 agreed", report)  # every purchase is in the report, against what was agreed
        lying.append(1); clips.clear(); shutil_rm(run / "batch"); shutil_rm(self.home / "state/stages", ignore_errors=True)  # a maker that gives clips lying down: the batch stops, it does not buy eleven of them for every film
        with patch.object(batch_paint.M, "still", still), patch.object(batch_paint.M, "clip", clip), patch.object(batch_paint.M, "shape", lambda video: (912, 512, 6.0)), patch.object(batch_paint, "place", lambda folder, files: None), patch.object(batch_paint.look_sample, "key", lambda: "k"):
            stand = Paints(); b = batch.Batch("t1", lanes=3, jobs=stand); stand.films = lambda: b.s["films"].values(); out = b.go()
        self.assertEqual((out["state"], out["made"]), ("STOPPED", 0), out); self.assertIn("not an upright one", out["fault"]); self.assertLessEqual(len(clips), 3)
        # several films buying at the same moment can never pass the limit together
        b.cfg["spend_limit_usd"] = round(b.spent() + .05, 4); tried = []
        def one(i):
            try: batch_paint.reserve(b, .04); tried.append(i)
            except batch.J.Limit: pass
        import threading as T_
        threads = [T_.Thread(target=one, args=(i,)) for i in range(24)]; [t.start() for t in threads]; [t.join() for t in threads]
        self.assertEqual(len(tried), 1)
        batch_paint.settle(b, .04, "picture", False); self.assertEqual(batch_paint.HELD[str(b.dir)], 0)  # a purchase that failed costs nothing

    def test_the_report_says_when_the_skills_own_files_changed_during_a_run(self):
        stand = Stand(); b, out = self.go(stand)
        self.assertNotIn("own files changed", (b.root / "films/report.md").read_text(encoding="utf-8"))
        b.skill = dict(b.skill, **{"scripts/batch.py": "somebody edited it"}); b.report(0)  # a run never edits the skill: a change between start and end is named
        told = (b.root / "films/report.md").read_text(encoding="utf-8")
        self.assertIn("The skill's own files changed while this ran", told); self.assertIn("- scripts/batch.py", told)

    def test_posting_text_once_written_is_never_lost(self):
        stand = Stand(); stand.reader_fails = True
        b, out = self.go(stand)  # the blind reader of the titles fails: the films keep what was written, the batch is not stopped
        self.assertEqual((out["state"], [bool(f["post"]["title"]) for f in b.s["films"].values()]), ("DONE", [True] * 3))
        self.assertIn("unread", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))

    def test_a_mending_that_gives_a_title_only_keeps_the_caption(self):
        stand = Stand(); stand.thin = True
        b, out = self.go(stand)
        self.assertEqual((b.s["films"]["yt-01"]["post"]["title"], b.s["films"]["yt-01"]["post"]["hashtags"]), ("Why does he never stop?", ["#logs", "#two", "#three"]))

    def test_only_some_films_now_the_rest_later(self):
        machine(self)
        stand = Stand(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.assertEqual((b.go()["made"], b.go()["asked"]), (1, 1))
        rest = Stand(); b = batch.Batch("t1", lanes=2, jobs=rest); rest.films = lambda: b.mine
        out = b.go()
        self.assertEqual((out["made"], out["asked"], rest.calls.count("viewer")), (3, 3, 6), "two films, three viewers at the first look: each sees one film and nothing else")

    def test_asked_for_three_delivers_three_and_asks_nobody(self):
        stand = Stand(bad_scripts=["ig-02"] * 5, bad_films=["yt-01"])  # the first reading, then twice one reader and the second who is asked before one alone is believed
        b, out = self.go(stand)
        self.assertEqual((out["state"], out["made"], out["asked"]), ("DONE", 3, 3))
        films = b.s["films"]
        self.assertEqual(films["ig-02"]["tries"], 2, "two mendings did not clear it, so the next idea took its place")
        self.assertEqual(films["yt-01"]["redo"], 1, "the viewer's fault was fixed once")
        decisions = [json.loads(x) for x in (b.dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(d["decision"] == "replace" and d["film"] == "ig-02" for d in decisions))
        self.assertTrue(any(d["decision"] == "fix" and d["film"] == "yt-01" for d in decisions))
        posting = json.loads((b.root / "films/posting.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(posting), ["ig-01", "ig-02", "yt-01"])
        self.assertNotRegex(posting["ig-01"]["title"] + posting["ig-01"]["description"], "\u2014|http")
        self.assertEqual(posting["ig-01"]["hashtags"], ["#logs", "#two", "#three"])
        self.assertEqual((posting["yt-01"]["title"], [r["id"] for r in stand.mended], stand.mended[0]["reader_says"]), ("Why does he never stop?", ["yt-01"], "promises a race that never happens"))  # the blind reader of titles stopped at one: written again once
        self.assertEqual((stand.calls.count("titles reader"), stand.calls.count("titles again")), (1, 1)); self.assertNotIn("working_title", stand.read_posts[0])  # the reader sees the post and what happens, not our notes
        self.assertTrue(any(d["about"] == "title and caption" and d["film"] == "yt-01" for d in decisions))
        self.assertTrue(stand.told_taken, "the mending is told which titles the other films already carry")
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
        self.assertGreaterEqual(timed[-1]["end_s"] - timed[-1]["say_at"] - .5, F.HOLD, "the last picture is held after the last word")
        still = F.timed([dict(say="", show="a", seconds=3), dict(say="", show="b", seconds=.7), dict(say="", show="c")], [None] * 3)
        self.assertEqual([round(t["end_s"] - t["start_s"], 1) for t in still], [3.0, .7, F.HOLD])

    def test_sound_effects_are_capped_and_known(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "cues.json"
            path.write_text(json.dumps(dict(bed="warm", cues=[["pop", i * .2, i / 50] for i in range(49)])), encoding="utf-8")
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
        class Broken(Stand):
            def ask(self, role, film, prompt, need, **how):
                no = role == "viewer looks again" and film in self.bad_films; got = super().ask(role, film, prompt, need, **how)
                if no: got["child"] = "a small boy at 3 s"
                return got
        stand = Broken(bad_films=["ig-01"] * 7 + ["ig-02"] * 7 + ["yt-01"] * 7); b, out = self.go(stand)
        self.assertEqual((out["state"], out["made"]), ("DONE", 3)); self.assertEqual({f["tries"] for f in b.s["films"].values()}, {2})
        self.assertFalse((b.dir / "faults.jsonl").is_file(), "a replaced film is the batch working as meant")

    def test_a_script_the_checker_did_not_clear_is_not_built(self):
        class Vague(Stand):
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "truth": got["scripts"] = {k: dict(v, unsupported="No, but it promises more") for k, v in got["scripts"].items() if k != "yt-01"}
                return got
        b, out = self.go(Vague(answer="ship"))
        self.assertEqual(out["made"], 0, "a missing answer and a yes with a but are both no pass, and nobody can ship them")

    def test_a_never_allowed_thing_needs_what_and_where(self):
        self.assertEqual([seen(x) for x in ("no", "No.", "", None, "none seen", "Nope", "not seen", "-", False, "Not that I saw.")], [""] * 10)
        self.assertTrue(seen("No, but the caption 'A log' is cut off at 9 s"), "a no with a finding behind it is a finding")
        self.assertEqual([seen(x) for x in ("No children", "None visible", "No, all captions are fully visible")], [""] * 3)
        self.assertTrue(yes(True) and yes("true") and exactly("Yes.", "yes") and exactly(True, "yes") and exactly("no", "no"))
        self.assertFalse(exactly("Yes, but the last line promises more", "yes") or exactly(None, "yes") or exactly("a child in beat 2", "no"))
        self.assertEqual(seen("the caption 'Oh look' is cut at the right edge at 9 s"), "the caption 'Oh look' is cut at the right edge at 9 s")
        self.assertIn("did not say where", seen("Yes"))

    def test_a_remark_is_mended_once_and_never_costs_a_good_film(self):
        """24 Dec: three good films were thrown away because one viewer still had a small remark after the mending."""
        stand = Stand(bad_films=["yt-01"] * 5); b, out = self.go(stand); film = b.s["films"]["yt-01"]
        self.assertEqual((out["made"], film["redo"], film["tries"]), (3, 1, 1)); self.assertIn("hand misses the log", film["remarks"][0]["text"]); self.assertIn("WHY IT STAYED: it belongs to the joke", film["remarks"][0]["text"], "advice is mended or it gets a reason")
        self.assertIn("What viewers still said", (b.root / "films/report.md").read_text(encoding="utf-8"))

    def test_only_a_broken_film_or_brand_is_replaced(self):
        import batch_judge as V
        self.assertEqual([V.go_on(*x, 1, 2) for x in (([], True, 0), (["Picture fault at 3 s"], True, 0), (["Picture fault at 3 s"], True, 1), ([], False, 0), ([], False, 1))], ["keep", "mend", "keep", "mend", "keep"])
        self.assertEqual([V.go_on(["Never allowed, a child"], True, n, 1, 2) for n in range(3)], ["mend", "mend", "replace"])
        seen = [dict(video="a", found=["Picture fault"], sent=True), dict(video="b", found=["Never allowed, money"], sent=True), dict(video="c", found=[], sent=False)]
        self.assertEqual(V.best(seen)["video"], "a", "a mending that broke something never costs the version before it")
        self.assertEqual(V.best([dict(video="a", found=[], sent=True), dict(video="b", found=[], sent=True)])["video"], "b")
        self.assertEqual(V.best([dict(video="a", found=["x"], sent=False), dict(video="b", found=[V.UNSEEN], sent=True)])["video"], "a", "a version nobody saw never beats one that was seen")
        self.assertEqual([V.go_on([x], True, 0, 1, 2) for x in (V.UNREAD, V.UNSEEN, "Not clear, x")], ["keep", "keep", "mend"])

    def test_the_time_of_a_film_is_never_a_rule(self):
        import batch_judge as V
        with TemporaryDirectory() as t:
            beats = [dict(say="Look", end_s=4.0), dict(say="", end_s=20.0)]
            self.assertEqual(V.length(Path(t), 600, beats, 30), 600)
            for wrote, film in ((900, 900), (300, 300), (30, 120)):  # longer, shorter, and never before the last word
                (Path(t) / "frames.json").write_text(json.dumps(dict(look=[1], frames=wrote)), encoding="utf-8"); self.assertEqual(V.length(Path(t), 600, beats, 30), film)
        self.assertAlmostEqual(F.timed([dict(say="", show="a", seconds=9), dict(say="", show="b")], [None] * 2)[0]["end_s"], 9.0)

    def test_a_good_film_survives_a_mending_that_fails(self):
        """24 Dec, blind audit: a remark on a good film, then one error while mending it, and the film was thrown away."""
        class Fails(Stand):
            def run(self, role, film, prompt, **how):
                if role == "scene redo": raise Fault("the scene could not be built")
                return super().run(role, film, prompt, **how)
        b, out = self.go(Fails(bad_films=["yt-01"])); film = b.s["films"]["yt-01"]
        self.assertEqual((out["made"], film["tries"]), (3, 1)); self.assertIn("A later mending failed", film["remarks"][-1]["text"])

    def test_a_change_that_fails_leaves_the_film_the_person_had(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); (b.dir / slot / "t1/desk").mkdir(parents=True, exist_ok=True); title = b.s["films"][slot]["post"]
        with patch.object(J, "HOME", b.root.parents[1]):
            V.asked_for(b.root.name, slot, "make the end funnier"); V.asked_for(b.root.name, slot, "and warmer light")
        self.assertIn("make the end funnier\nand warmer light", json.loads((b.dir / "state.json").read_text(encoding="utf-8"))["films"][slot]["change"], "said twice, both count")
        class Fails(Stand):
            def run(self, role, film, prompt, **how):
                if role == "scene change": raise Fault("The scene broke")
                return super().run(role, film, prompt, **how)
        stand = Fails(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["tries"], film["post"]), (3, 1, title)); self.assertIn("could not be made", film["remarks"][0]["text"]); self.assertNotIn("was", film)

    def test_a_finished_film_can_get_new_words_and_a_narrator(self):
        """24 Dec, the owner: the same story, but with a voice, or with a clearer question."""
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); desk = b.dir / slot / "t1/desk"; desk.mkdir(parents=True, exist_ok=True); (desk / "scene.tsx").write_text("x", encoding="utf-8")
        title = b.s["films"][slot]["idea"]["title"]; asked = []
        with patch.object(J, "HOME", b.root.parents[1]): V.asked_for(b.root.name, slot, "with a narrator, a little slower", voice="told", speed=1.0)
        class Hears(Stand):
            def ask(self, role, film, prompt, need, **how): asked.append((role, prompt)); return super().ask(role, film, prompt, need, **how)
            def run(self, role, film, prompt, **how): asked.append((role, prompt)); return super().run(role, film, prompt, **how)
        stand = Hears(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["idea"]["title"], film["idea"]["words"], film["tries"]), (3, title, "told", 1)); self.assertEqual((again.speed(film), again.speed({})), (1.0, 1.1)); said = dict(asked)
        self.assertIn("a little slower", said["script"]); self.assertIn("script.json and voice.json are new", said["scene change"]); self.assertTrue((desk.parent / "before-1").is_dir()); self.assertNotIn("rework", film)

    def test_a_film_nobody_could_watch_is_kept_and_said_so(self):
        class NoEyes(Stand):
            def run(self, role, film, prompt, **how):
                if role == "viewer": raise Fault("The viewer fell over")
                return super().run(role, film, prompt, **how)
        b, out = self.go(NoEyes()); self.assertEqual((out["state"], out["made"]), ("DONE", 3)); self.assertTrue(all("nobody could watch" in f["remarks"][0]["text"] and f["tries"] == 1 for f in b.s["films"].values()))

    def test_an_answer_that_was_left_out_is_asked_again_and_is_no_verdict(self):
        asked = []
        class Forgets:
            def ask(self, role, who, prompt, need, **how): asked.append(who); return dict(scripts={who.split(",")[0]: dict(a=1)})
        got = J.Jobs.every(Forgets(), "reader", [dict(id=x) for x in "abcd"], lambda rows: "", kind="reader"); self.assertEqual((asked, sorted(got)), (["a,b,c,d", "b,c,d", "c,d"], ["a", "b", "c"]))

    def test_a_broken_film_that_was_mended_never_goes_out_unseen(self):
        import types, batch_judge as V
        def fails(*a): raise Fault("no")
        b = types.SimpleNamespace(view=fails, note=lambda *a, **k: None); bad = dict(slot="ig-01", seen=[dict(found=["Never allowed, a character who looks under 18: x"])])
        self.assertRaises(Limit, V.watched, b, bad); self.assertEqual(V.watched(b, dict(slot="ig-01"))[0], [V.UNSEEN])

    def test_an_unchecked_script_pauses_and_a_story_is_never_given_up_for_it(self):
        class Silent(Stand):
            def every(self, role, rows, prompt, **how):
                got = J.Jobs.every(self, role, rows, prompt, **how); return {} if role == "truth" else got
        b, out = self.go(Silent()); self.assertEqual((out["state"], {f["tries"] for f in b.s["films"].values() if f["tries"]}), ("PAUSED", {1}))

    def test_a_swap_with_nothing_to_swap_leaves_the_film_as_it_was(self):
        import batch_judge as V
        b, out = self.go(Stand()); slot = next(iter(b.s["films"])); path = b.dir / "state.json"; had = json.loads(path.read_text(encoding="utf-8")); had["films"][slot]["tries"] = batch.TRIES; path.write_text(json.dumps(had), encoding="utf-8")
        (b.dir / slot / f"t{batch.TRIES}/desk").mkdir(parents=True)
        with patch.object(J, "HOME", b.root.parents[1]), patch.object(batch.Batch, "next_idea", lambda self, film: film.update(state="short") or False):
            with self.assertRaisesRegex(ValueError, "stays as it is"): V.swap(b.root.name, slot)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["films"][slot], had["films"][slot]); self.assertTrue((b.dir / slot / f"t{batch.TRIES}/desk").is_dir())

    def test_a_wish_for_a_script_that_cannot_be_written_keeps_the_story(self):
        import batch_judge as V
        film = dict(state="script", wish="funnier", note="x", sound=dict(title="Old", beats=[1])); self.assertTrue(V.back(film))
        self.assertEqual((film["state"], film["title"]), ("build", "Old")); self.assertIn("funnier", film["doubts"][0])

    def test_a_person_can_take_the_next_idea_instead(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(iter(b.s["films"])); old = b.s["films"][slot]["idea"]["title"]; (b.root / "films" / f"{slot}.mp4").write_bytes(b"film")  # the stand-in machine writes no file
        with patch.object(J, "HOME", b.root.parents[1]), patch.object(batch.J, "Jobs", lambda *a, **k: Stand()): got = V.swap(b.root.name, slot)
        self.assertNotEqual(got["now"], old); self.assertTrue(list((b.dir / slot).glob("before-swap-*.mp4"))); self.assertFalse((b.root / "films" / f"{slot}.mp4").is_file())
        stand = Stand(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); self.assertEqual(again.go()["made"], 3)

    def test_a_story_that_is_given_up_takes_its_figures_with_it(self):
        """24 Dec: the duck would have been played by the wooden figure nobody understood."""
        b, out = self.go(Stand()); import batch_judge as V
        film = next(iter(b.s["films"].values())); home = b.home(b.cards[film["slot"]]); home.mkdir(parents=True, exist_ok=True); (home / "stage.tsx").write_text("x", encoding="utf-8")
        mates = [f for f in b.s["films"].values() if f is not film and f["group"] == film["group"]]
        V.retire(b, dict(film, first=False)); self.assertTrue(home.is_dir())
        if mates: V.retire(b, dict(film, first=True)); self.assertTrue(home.is_dir(), "another film stands on it")
        for f in mates: f["beats"] = []
        V.retire(b, dict(film, first=True)); self.assertFalse(home.is_dir()); self.assertTrue(home.with_name(home.name + "-before-1").is_dir())

    def test_what_a_stranger_still_says_about_a_script_reaches_who_draws_it(self):
        b, out = self.go(Stand()); film = next(iter(b.s["films"].values())); self.assertIn("stumbled", film)

    def test_leaving_when_the_real_place_appears_is_no_fault(self):
        import batch_view, endcard
        with patch.object(endcard, "facts", lambda v: (1080, 1920, 30, 43.6)):
            self.assertEqual([batch_view.after_the_story(x, "v") for x in ("40.0", "about 12 s", "", None)], [True, False, False, False])

    def test_a_script_with_nothing_broken_is_never_lost(self):
        import batch_judge as V
        film = dict(beats=[1], title="good", state="read"); V.script(film, ["Not clear, what stops them"]); film.update(beats=[2], title="worse"); V.script(film, ["Nobody can tell what is going on: who wants what"])
        self.assertTrue(V.back(film)); self.assertEqual((film["title"], film["beats"], film["state"]), ("good", [1], "build")); self.assertFalse(V.back(dict()))

    def test_a_no_that_hides_something_is_seen_and_a_yes_with_a_but_is_no_no(self):
        for x in ("No, although the girl in yellow looks very young", "None, the girl on the left could be a teenager", "no, maybe one"): self.assertTrue(seen(x), x)
        for x in ("Nobody", "no children at all", "nothing like that", "No one"): self.assertEqual(seen(x), "", x)
        self.assertEqual([J.no(x) for x in ("no", "No, it stops", "", None, "cannot tell", "yes, but the log came out of nowhere", "Mostly yes", True)], [True] * 5 + [False] * 3)

    def test_a_person_can_have_a_finished_film_changed(self):
        b, out = self.go(Stand()); import batch_judge as V
        slot = next(k for k, f in b.s["films"].items() if f["way"] == "code"); (b.dir / slot / "t1/desk").mkdir(parents=True, exist_ok=True)
        with patch.object(J, "HOME", b.root.parents[1]):
            with self.assertRaisesRegex(ValueError, "Say what should change"): V.asked_for(b.root.name, slot, " ")
            self.assertEqual(V.asked_for(b.root.name, slot, "make the end funnier")["state"], "CHANGE NOTED")
        stand = Stand(); again = batch.Batch(b.root.name, lanes=3, jobs=stand); stand.films = lambda: again.s["films"].values(); done = again.go(); film = again.s["films"][slot]
        self.assertEqual((done["made"], film["tries"], film["changed"]), (3, 1, "make the end funnier")); self.assertEqual([r for r in stand.calls if r.startswith("scene") and "look" not in r], ["scene change"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
