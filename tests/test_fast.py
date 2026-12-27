"""Speed without a check left out (scripts/batch_fast.py): every film on its own way, ideas written side by side, a format drawn in a stage the brand has,
and one look by the writer after the first viewers. 26 Dec 2026: ten films took 228 minutes, half of all film minutes were waiting."""
import json, sys, threading, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import safe
import test_batch as T, test_shots as TS
from test_batch import Stand, batch, machine
from test_shots import Shooter, SHOTS, VOCAB
import batch_fast, batch_play as P


def switched(test, **build):
    (test.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=build)), encoding="utf-8")


class OwnPace(unittest.TestCase):
    setUp = T.BatchTest.setUp

    def test_a_script_that_is_ready_is_read_while_another_is_still_being_written(self):
        """Without rounds: the second film's writer is held until the first film's script was read, which a round would never allow."""
        class Slow(Stand):
            read, waited = threading.Event(), None
            def ask(self, role, film, prompt, need, **how):
                if role == "script" and film == "yt-01" and Slow.waited is None: Slow.waited = Slow.read.wait(20)
                if role == "truth": self.truths = getattr(self, "truths", []) + [(role, film)]
                if role == "truth" and film == "ig-01": Slow.read.set()
                return super().ask(role, film, prompt, need, **how)
        switched(self, own_pace=True); machine(self)
        stand = Slow(); b = batch.Batch("t1", jobs=stand, only=["ig-01", "yt-01"]); stand.films = lambda: b.mine  # two formats: neither waits for the other's stage
        out = b.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 2))
        self.assertTrue(Slow.waited, "the first script went to its readers while the second was still being written")
        self.assertEqual(sorted(f for _, f in stand.truths), ["ig-01", "yt-01"], "each script is read alone, once")
        self.assertEqual((stand.calls.count("script"), stand.calls.count("scene")), (2, 2), "and each film is drawn once")

    def test_titles_are_written_as_films_finish_and_what_the_pictures_promise_is_read_beside_the_viewers(self):
        import batch_view
        who, wrote = [], []
        class Posts(Stand):
            def ask(self, role, film, prompt, need, **how):
                if role == "titles": wrote.append(threading.current_thread().name)
                return super().ask(role, film, prompt, need, **how)
        def untrue(b, film, video):
            who.append(threading.current_thread().name); return ["Picture fault at 2 s: the sign promises free logs"] if len(who) == 1 else []
        for on in (True, False):
            switched(self, own_pace=on); machine(self); who.clear(); wrote.clear()
            stand = Posts(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
            with patch.object(batch_view, "untrue", untrue): out = b.go()
            self.assertEqual((out["state"], out["made"]), ("DONE", 1)); self.assertTrue(b.mine[0]["post"]["title"])
            self.assertIn("free logs", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"), "what was read beside the viewers reaches the film's list")
            self.assertEqual(len(wrote), 1, "one writing of titles for one film")
            self.assertEqual(wrote[0] == "titles", on, "beside the films with the switch, at the end without")
            self.assertEqual(all(n.startswith("ThreadPoolExecutor") for n in who), not on, "the promise reader has a thread of its own beside the film's only with the switch")
            import shutil; shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages, ignore_errors=True)

    def test_a_finished_film_has_its_title_while_another_is_still_on_its_way(self):
        class Two(Stand):
            titled, waited = threading.Event(), None
            def ask(self, role, film, prompt, need, **how):
                if role == "titles": Two.titled.set()
                if role == "script" and film == "yt-01" and Two.waited is None: Two.waited = Two.titled.wait(30)  # the second film's script is held until the first film's title was asked for
                return super().ask(role, film, prompt, need, **how)
        switched(self, own_pace=True); machine(self)
        stand = Two(); b = batch.Batch("t1", jobs=stand, only=["ig-01", "yt-01"]); stand.films = lambda: b.mine
        out = b.go()
        self.assertEqual(out["made"], 2); self.assertTrue(Two.waited, "the first film's title was written before the second film even had its script")
        self.assertEqual(stand.calls.count("titles"), 2, "each film's title was written once"); self.assertTrue(all(f["post"]["title"] for f in b.mine))

    def test_a_title_that_cannot_be_written_beside_the_films_never_stops_them(self):
        notes, faults = [], []
        def broken(): raise batch_fast.J.Fault("the writer of titles gave no answer")
        b = NS(build=dict(own_pace=True), stop="", lock=threading.RLock(), side=[], titles=broken, note=lambda *a, **k: notes.append(k), fault=lambda *a: faults.append(a))
        batch_fast.posted(b); [t.join() for t in b.side]
        self.assertEqual((len(notes), faults), (1, [])); self.assertIn("written at the end", notes[0]["fault"])
        def limit(): raise batch_fast.J.Limit("the plan's limit", "hours")
        b.titles = limit; batch_fast.posted(b); [t.join() for t in b.side]; self.assertEqual(len(faults), 1, "a limit pauses the batch as everywhere")
        off = NS(build=dict(own_pace=False), stop="", side=[]); batch_fast.posted(off); self.assertEqual(off.side, [])

    def test_no_more_scripts_are_written_at_once_than_the_batch_works_on_films(self):
        import time
        class Count(Stand):
            now, most, lock = 0, 0, threading.Lock()
            def ask(self, role, film, prompt, need, **how):
                if role != "script": return super().ask(role, film, prompt, need, **how)
                with Count.lock: Count.now += 1; Count.most = max(Count.most, Count.now)
                time.sleep(.2)
                try: return super().ask(role, film, prompt, need, **how)
                finally:
                    with Count.lock: Count.now -= 1
        switched(self, own_pace=True); machine(self)
        stand = Count(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01", "yt-01"]); stand.films = lambda: b.mine
        self.assertEqual(b.go()["made"], 2); self.assertEqual(Count.most, 1, "one seat, one script at a time")

    def test_a_script_thread_that_breaks_stops_the_batch_and_nobody_waits_for_its_stage_for_ever(self):
        switched(self, own_pace=True); machine(self)
        stand = Stand(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01", "ig-02"]); stand.films = lambda: b.mine; real = b.one_script
        def breaks(film):
            if film["slot"] == "ig-01": raise RuntimeError("the writer's thread broke")
            return real(film)
        b.one_script = breaks; done = []
        side = threading.Thread(target=lambda: done.append(b.go()), daemon=True); side.start(); side.join(30)
        self.assertTrue(done, "the film that waited for the first film's stage was let go"); self.assertTrue(b.stop); self.assertEqual(done[0]["made"], 0)

    def test_the_voice_track_is_there_before_the_film_is_built(self):
        import time
        order = []
        switched(self, own_pace=True); machine(self); TS.PlayedTest.timed(self)
        stand = Shooter(wrong=0); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; TS.PlayedTest.ready(self, b)
        with patch.object(batch.F, "voice", lambda *a, **k: (time.sleep(.4), order.append("voice"))), patch.object(batch.F, "stage", lambda *a: order.append("stage") or safe.ROOM):
            self.assertEqual(b.go()["made"], 1)
        self.assertEqual(order[0], "voice", "the slow voice check was waited for before the first build")

    def test_all_films_of_an_order_are_worked_on_at_once_up_to_twelve(self):
        of = lambda n, on: batch_fast.lanes(NS(cards=dict.fromkeys(range(n)), build=dict(own_pace=on)))
        self.assertEqual((of(3, True), of(10, True), of(40, True), of(10, False)), (6, 10, 12, 6))
        switched(self, own_pace=True); b = batch.Batch("t1", jobs=Stand()); self.assertEqual(b.lanes, 6)
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", lanes=2, build=dict(own_pace=True))), encoding="utf-8")
        self.assertEqual(batch.Batch("t1", jobs=Stand()).lanes, 2, "a number somebody wrote down holds")

    def test_films_that_go_their_own_way_are_not_gathered_for_one_shot_writer(self):
        import batch_draw
        self.assertEqual(batch_draw.Gather(NS(build=dict(own_pace=True, batch_draw=3)), None).n, 0)
        self.assertEqual(batch_draw.Gather(NS(build=dict(own_pace=False, batch_draw=3)), None).n, 3)

    def test_the_voice_is_checked_beside_the_shot_list_and_waited_for_before_anything_is_built(self):
        order = []
        way = P.Player.__new__(P.Player); film = {}
        b = NS(build=dict(own_pace=True), cfg={})
        side = batch_fast.spoken(b, film, way, lambda: order.append("voice") or "wav")
        self.assertIsInstance(side, batch_fast.Beside); self.assertEqual(side.result(), "wav")
        self.assertIsNone(batch_fast.spoken(NS(build=dict(own_pace=False), cfg={}), film, way, lambda: order.append("now")))
        self.assertIsNone(batch_fast.spoken(b, film, None, lambda: order.append("coded")), "a coded film reads the voice file when its desk is laid out")
        self.assertEqual(order, ["voice", "now", "coded"])
        def broken(): raise ValueError("the voice does not say the script")
        with self.assertRaises(ValueError): batch_fast.spoken(b, film, way, broken).result()


class IdeasWide(unittest.TestCase):
    setUp = T.BatchTest.setUp

    def test_three_writers_write_a_third_each_and_the_picker_sees_all_of_it(self):
        lock = threading.Lock()
        class Many(Stand):
            leans, picked = [], {}
            def ask(self, role, film, prompt, need, **how):
                if role == "ideas":
                    with lock:
                        self.n += 1; n = self.n; Many.leans.append((film, int(prompt.split()[1]), "Two other writers" in prompt)); self.calls.append(role)
                    ids = [f"i{n}-{k}" for k in range(int(prompt.split()[1]))]
                    with lock: self.given.setdefault(film, []).extend(ids)
                    return dict(format_kind="rise", ideas=[dict(id=i, title=f"Idea {i}", subject=f"subject {i}", fact="f1", turn="only the log helps", words="told", **{p: f"the {p} of {i}" for p in T.S.FORM}) for i in ids])
                if role == "picker" and film != "the whole set": Many.picked[film] = prompt.count('"id": "i')
                return super().ask(role, film, prompt, need, **how)
        switched(self, ideas_wide=True); machine(self)
        stand = Many(); b = batch.Batch("t1", lanes=3, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.assertEqual(b.go()["made"], 1)
        mine = [x for x in Many.leans if x[0] == b.mine[0]["group"]]
        self.assertEqual(len(mine), 3, "three writers for one format"); self.assertEqual(sum(n for _, n, _ in mine), 12, "together as many ideas as one writer wrote")
        self.assertEqual(sorted(lean for *_, lean in mine), [False, True, True], "one writes as ever, two are told to go elsewhere")
        self.assertEqual(Many.picked[b.mine[0]["group"]], 12, "the picker sees every idea of all three")

    def test_one_writer_that_fails_costs_only_its_part_and_two_ideas_of_one_name_both_stay(self):
        b = NS(build=dict(ideas_wide=True))
        def ask(n, lean):
            if "keep to the kind" in lean: raise batch_fast.J.Fault("no usable answer")
            return dict(format_kind="choice" if lean else "", ideas=[dict(id="same", title="a"), dict(id="other" + str(bool(lean)), title="b")])
        got = batch_fast.ideas(b, 12, ask)
        self.assertEqual(len(got["ideas"]), 4); self.assertEqual(len({i["id"] for i in got["ideas"]}), 4, "no idea hides another"); self.assertEqual(got["format_kind"], "choice")
        def nothing(n, lean): raise batch_fast.J.Fault("no usable answer")
        with self.assertRaises(batch_fast.J.Fault): batch_fast.ideas(b, 12, nothing)
        one = []; batch_fast.ideas(NS(build=dict(ideas_wide=False)), 12, lambda n, lean: one.append((n, lean)) or dict(ideas=[]))
        self.assertEqual(one, [(12, "")], "without the switch one writer writes all of them")


class Stock(Shooter):
    """The chooser of a stage answers with the name it was given."""
    world = "an-older-format"

    def ask(self, role, film, prompt, need, **how):
        if role == "stage stock":
            self.calls.append(role); self.shown = prompt
            return dict(world=self.world, why="its family can tell these stories", missing=["a dog"])
        return super().ask(role, film, prompt, need, **how)


class StageStock(unittest.TestCase):
    setUp = T.BatchTest.setUp
    timed = TS.PlayedTest.timed

    def stage(self, b, name="an-older-format", board=True):
        home = b.stages / name; home.mkdir(parents=True); (home / "stage.tsx").write_text("export const x = 1", encoding="utf-8")
        if board: (home / "board.json").write_text(json.dumps(VOCAB), encoding="utf-8")
        return home

    def test_a_format_without_a_stage_is_played_in_a_stage_the_brand_has(self):
        switched(self, stage_stock=True); machine(self); self.timed()
        stand = Stock(wrong=0); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01", "ig-02"]); stand.films = lambda: b.mine
        old = self.stage(b); self.stage(b, "half-built", board=False); self.stage(b, "another-grade-fine"); self.stage(b, "older@v1"); self.stage(b, "retired-fine-before-1")
        out = b.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 2))
        self.assertEqual((stand.calls.count("stage stock"), stand.calls.count("scene"), stand.calls.count("scene on stage"), stand.calls.count("shots")), (1, 0, 0, 2), "asked once for the format, nothing was built, both films were played")
        self.assertEqual(b.s["stock"], {b.mine[0]["group"]: "an-older-format"}); self.assertEqual(b.home(b.cards["ig-01"]), old)
        self.assertIn("WORLD an-older-format", stand.shown); self.assertNotIn("half-built", stand.shown); self.assertNotIn("another-grade", stand.shown); self.assertNotIn("older@v1", stand.shown); self.assertNotIn("retired", stand.shown)
        said = (b.dir / "decisions.jsonl").read_text(encoding="utf-8"); self.assertIn("played in the stage an-older-format", said); self.assertIn("a dog", said)
        self.assertFalse((b.stage_of(b.cards["ig-01"]) / "stage.tsx").exists(), "no stage was made for the format itself")
        (b.root / "batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=dict(stage_stock=False))), encoding="utf-8")
        off = batch.Batch("t1", lanes=2, jobs=Stock(wrong=0), only=["ig-01"]); self.assertEqual(off.home(off.cards["ig-01"]), old, "its films stay where they were played, also when the switch is taken out later")
        import batch_judge as V  # another run asks whether anybody stands on the stage it built: this run does, under the stage's own name
        other = self.home / "runs/t2"; (other / "batch").mkdir(parents=True); (other / "brief.json").write_text((b.root / "brief.json").read_text(encoding="utf-8"), encoding="utf-8")
        asker = NS(root=other, s=dict(films={}), cards={}, brief=b.brief, stages=b.stages, home=lambda c: b.stages / "nowhere", stage_of=b.stage_of)
        with patch.object(batch, "cards", lambda root: b.cards if root == b.root else {}): self.assertTrue(V.stands(asker, dict(slot="x"), old), "a stage that another run's films were played in is not taken away")
        again = batch.Batch("t1", lanes=2, jobs=Stock(wrong=0), only=["ig-01"]); self.assertEqual(again.home(again.cards["ig-01"]), old, "a later sitting finds the film on the same stage")
        import batch_facts
        with patch.object(batch_facts.core, "HOME", self.home): self.assertEqual(batch_facts.setting(b.root, "ig-01")[2], old, "and whoever measures the film afterwards finds it there too (26 Dec 2026: the facts of three films could not be measured)")

    def test_when_no_stage_fits_or_the_brand_has_none_the_first_film_builds_one_as_before(self):
        switched(self, stage_stock=True); machine(self)
        stand = Stock(); stand.world = "none"; b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.stage(b)
        self.assertEqual(b.go()["made"], 1)
        self.assertEqual((stand.calls.count("stage stock"), stand.calls.count("scene")), (1, 1)); self.assertEqual(b.s["stock"], {b.mine[0]["group"]: ""})
        self.assertIn("no stage of this brand fits", (b.dir / "decisions.jsonl").read_text(encoding="utf-8"))
        stand = Stock(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["yt-01"]); stand.films = lambda: b.mine
        import shutil; shutil.rmtree(b.stages)
        self.assertEqual(b.go()["made"], 1); self.assertEqual(stand.calls.count("stage stock"), 0, "nothing to choose from, nobody is asked")

    def test_a_format_with_its_own_stage_keeps_it_and_without_the_switch_nobody_is_asked(self):
        switched(self, stage_stock=True); machine(self); self.timed()
        stand = Stock(wrong=0); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine
        self.stage(b); own = self.stage(b, b.cards["ig-01"]["name"])
        self.assertEqual(b.go()["made"], 1); self.assertEqual(stand.calls.count("stage stock"), 0); self.assertEqual(b.home(b.cards["ig-01"]), own)
        switched(self); stand = Stock(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["yt-01"]); stand.films = lambda: b.mine
        self.assertEqual(b.go()["made"], 1); self.assertEqual(stand.calls.count("stage stock"), 0)
        switched(self, stage_stock=True); stand = Stock(); b = batch.Batch("t1", lanes=2, jobs=stand, only=["ig-02"]); b.s["films"]["ig-02"]["beats"] = [dict(say="x")]
        import shutil; shutil.rmtree(b.stage_of(b.cards["ig-02"])); batch_fast.stock(b)
        self.assertEqual((stand.calls.count("stage stock"), b.s["stock"]), (0, {}), "a format whose stories are written already is not moved to another world")


class OneLook(unittest.TestCase):
    setUp = T.BatchTest.setUp
    ready, timed = TS.PlayedTest.ready, TS.PlayedTest.timed

    def go(self, stand, **build):
        switched(self, **build); machine(self); self.timed()
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b)
        return b, b.go()

    def test_the_viewers_see_the_first_drawing_and_the_writer_looks_once_with_everything_they_said(self):
        told = []
        class Spy(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots one look": told.append((prompt, list(self.calls)))
                return super().run(role, film, prompt, **how)
            def ask(self, role, film, prompt, need, **how):
                if role == "eyes marker" and not told: self.calls.append(role); return dict(faults=[dict(second=1.0, meant="a log", taken_for="a brown sausage", people=2)])
                return super().ask(role, film, prompt, need, **how)
        stand = Spy(wrong=0, bad_films=["ig-01"]); b, out = self.go(stand, one_look=True, short_check=True)
        self.assertEqual((out["state"], out["made"]), ("DONE", 1)); film = b.s["films"]["ig-01"]
        self.assertEqual(len(told), 1, "one look"); prompt, before = told[0]
        self.assertEqual((stand.calls.count("shots look"), stand.calls.count("shots redo")), (0, 0), "no look before the viewers and no second writer turn for the same remarks")
        self.assertEqual(before.count("viewer"), 3, "three strangers watched the first drawing before its writer looked"); self.assertEqual(before.count("eyes"), 2, "and two saw its still pictures")
        self.assertIn("hand misses the log", prompt, "what the viewers said"); self.assertIn("a brown sausage", prompt, "what the strangers of the stills saw")
        for part in batch_fast.paragraphs(): self.assertIn(part, prompt)
        self.assertIn("look-1.jpg", prompt, "its own frames are there to read")
        after = stand.calls[len(before):]
        self.assertEqual((after.count("shots check"), after.count("viewer")), (1, 1), "then the changed beats are checked and one stranger watches the mended film")
        self.assertEqual((film["redo"], film["looked"], len(film["seen"])), (1, True, 2))

    def test_a_stop_while_the_strangers_look_at_the_stills_never_costs_that_look(self):
        real, cut = batch_fast.stills, []
        def stopped(b, film, way, folder):
            cut.append(1); return NS(result=lambda: (_ for _ in ()).throw(batch_fast.J.Limit("the plan's limit was reached", "plan")))
        stand = Shooter(wrong=0)
        with patch.object(batch_fast, "stills", stopped): b, out = self.go(stand, one_look=True, short_check=True)
        self.assertEqual((out["state"], cut), ("PAUSED", [1])); self.assertNotIn("stills", b.s["films"]["ig-01"]); self.assertEqual(stand.calls.count("eyes"), 0)
        again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine
        owed = lambda film, att, ready: film["seen"][-1] if film.get("seen") and film.get("acted", film["redo"]) < len(film["seen"]) else None  # the suite writes no video file, so the real one would not find the watched version
        with patch.object(batch.V, "owed", owed): out = again.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 1))
        self.assertLess(stand.calls.index("eyes"), stand.calls.index("shots one look"), "the two strangers saw the stills before the writer's look, in the second sitting")
        self.assertEqual(stand.calls.count("viewer"), 3 + 1, "the first viewing was kept, nobody watched it twice")

    def test_a_line_written_anew_before_the_look_is_always_drawn_and_watched(self):
        import batch_after
        told, cut = [], []
        class Fine(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots one look": self.calls.append(role); told.append(prompt); return '{"done": true}', "session-2"
                return super().run(role, film, prompt, **how)
        def wanted(b, film, way, rows, apart):
            if cut or not rows: return None
            cut.append(1); return dict(what="new line", beat=1, rows=[rows[0]])
        owed = lambda film, att, ready: film["seen"][-1] if film.get("seen") and film.get("acted", film["redo"]) < len(film["seen"]) else None
        stand = Fine(wrong=0, bad_films=["ig-01"])
        with patch.object(batch_after, "wanted", wanted), patch.object(batch_after, "cure", lambda *a: True), patch.object(batch.V, "owed", owed):
            b, out = self.go(stand, one_look=True, short_check=True, route=True, new_line=True)
        film = b.s["films"]["ig-01"]
        self.assertEqual((out["made"], cut, len(told)), (1, [1], 1))
        self.assertIn("hand misses the log", told[0], "the remark the line was written for still reaches the writer: its cause may sit in the picture (26 Dec 2026: tea bushes that stayed green balls)")
        self.assertIn("SINCE THE VIEWERS WATCHED, one spoken line was written and said anew", told[0]); self.assertNotIn("Nobody has corrected anything yet", told[0])
        self.assertEqual((stand.calls.count("viewer"), len(film["seen"])), (4, 2), "the writer changed nothing, and the film with its new line was still drawn and watched")
        self.assertNotIn("unheard", film)

    OWED = staticmethod(lambda film, att, ready: film["seen"][-1] if film.get("seen") and film.get("acted", film["redo"]) < len(film["seen"]) else None)  # the suite writes no video file: this stands in for the real check that the watched file is there

    def test_what_is_never_allowed_is_mended_at_once_when_the_look_changes_nothing(self):
        told = []
        class Child(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots one look": self.calls.append(role); return '{"done": true}', "session-2"
                if role == "shots redo": told.append(prompt)
                return super().run(role, film, prompt, **how)
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "viewer looks again" and not told: got["child"] = "a boy of about ten sits by the fire"
                return got
        stand = Child(wrong=0); b, out = self.go(stand, one_look=True, short_check=True); film = b.s["films"]["ig-01"]
        self.assertEqual(out["made"], 1); self.assertEqual(len(told), 1, "the look left it, so the usual mending followed at once"); self.assertIn("THIS MUST BE GONE", told[0]); self.assertIn("a boy of about ten", told[0])
        self.assertEqual((film["redo"], len(film["seen"])), (1, 2), "it counts as a mending, and the mended film was watched")
        self.assertFalse(any("Never allowed" in str(x) for x in film["seen"][-1]["found"]), "what goes out does not hold it")
        self.assertEqual(stand.calls[stand.calls.index("shots redo"):].count("viewer"), 2, "two strangers, not one, look for a thing that may never be shown")

    def test_after_the_look_only_the_unanswered_remark_goes_round_again_and_the_record_stays_whole(self):
        import batch_cause as W
        asked, real, calls = [], W.sort, []
        class Two(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots one look": self.calls.append(role); asked.append(("look", prompt)); return '{"done": true}', "session-2"
                if role == "shots redo": asked.append(("redo", prompt))
                return super().run(role, film, prompt, **how)
            def ask(self, role, film, prompt, need, **how):
                got = super().ask(role, film, prompt, need, **how)
                if role == "viewer looks again" and got["faults"]: got["faults"].append(dict(second=1, what="the walk to the log drags on", how_bad="must"))
                return got
        def sort(rows, *a, **k):
            out = real(rows, *a, **k); calls.append(1)
            return [dict(x, sits_in="length") if len(calls) == 1 and "drags" in T.batch.M.text(x) else x for x in out]
        stand = Two(wrong=0, bad_films=["ig-01"])
        with patch.object(W, "sort", sort), patch.object(W, "mend", lambda b, film, way, home, rows, again: (False, {}, list(rows))), patch.object(batch.V, "owed", self.OWED):
            b, out = self.go(stand, one_look=True, short_check=True, route=True)
        film = b.s["films"]["ig-01"]; self.assertEqual(out["made"], 1)
        self.assertEqual([k for k, _ in asked], ["look", "redo"]); look, redo = asked[0][1], asked[1][1]
        self.assertIn("hand misses the log", look); self.assertIn("drags on", redo); self.assertNotIn("hand misses the log", redo, "the remark the look answered is not sent a second time")
        first = " ".join(T.batch.M.texts(film["seen"][0]["found"])); self.assertIn("hand misses the log", first); self.assertIn("drags on", first, "what the viewers said of that version is all still on record")

    def test_a_stop_after_the_look_never_lets_the_first_drawing_go_out_in_place_of_the_changed_one(self):
        class Stops(Shooter):
            cut = False
            def run(self, role, film, prompt, **how):
                if role == "shots check" and not Stops.cut: Stops.cut = True; raise batch_fast.J.Limit("the plan's limit was reached", "plan")
                return super().run(role, film, prompt, **how)
        stand = Stops(wrong=0, bad_films=["ig-01"])
        with patch.object(batch.V, "owed", self.OWED): b, out = self.go(stand, one_look=True, short_check=True, route=True)
        film = b.s["films"]["ig-01"]; self.assertEqual(out["state"], "PAUSED"); self.assertTrue(film.get("unwatched")); self.assertEqual(len(film["seen"]), 1); before = len(stand.calls)
        again = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: again.mine
        with patch.object(batch.V, "owed", self.OWED): out = again.go()
        film = again.s["films"]["ig-01"]; after = stand.calls[before:]
        self.assertEqual((out["made"], len(film["seen"])), (1, 2), "the list the look changed was drawn and watched in the second sitting")
        self.assertEqual((after.count("shots one look"), after.count("shots redo")), (0, 0), "and no remark was sent to the writer again before anybody had watched it")
        self.assertNotIn("unwatched", film)

    def test_a_length_cure_after_a_mending_adds_to_what_the_check_looks_at(self):
        from tempfile import TemporaryDirectory
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); way = P.Player.__new__(P.Player)
        way.film = dict(redone=[1, 5], redone_for="1. the hand misses the log"); way.desk = Path(temp.name); way.shots = json.loads(json.dumps(SHOTS))
        way.ask = lambda role, prompt, tools="": dict(seconds={"2": 3.0}, beats=[])
        self.assertEqual(way.lengths("- the walk drags", [2]), {2: 3.0})
        self.assertEqual(way.film["redone"], [1, 2, 5]); self.assertIn("the hand misses the log", way.film["redone_for"]); self.assertIn("the walk drags", way.film["redone_for"])

    def test_a_film_that_was_looked_at_the_usual_way_never_owes_a_look(self):
        b, way = NS(build=dict(one_look=True, short_check=True), cfg={}), P.Player.__new__(P.Player)
        old = dict(seen=[dict(video="video-0.mp4")]); self.assertFalse(batch_fast.one_look(b, old, way)); self.assertNotIn("looked", old)
        new = {}; self.assertTrue(batch_fast.one_look(b, new, way)); new["seen"] = [1]; self.assertTrue(batch_fast.one_look(b, new, way), "after a stop it still owes the look it began with")

    def test_a_writer_who_changes_nothing_after_viewers_who_said_nothing_ends_the_film_there(self):
        class Fine(Shooter):
            def run(self, role, film, prompt, **how):
                if role == "shots one look": self.calls.append(role); self.asked = prompt; return '{"done": true}', "session-2"
                return super().run(role, film, prompt, **how)
        stand = Fine(wrong=0); b, out = self.go(stand, one_look=True, short_check=True)
        self.assertEqual(out["made"], 1); film = b.s["films"]["ig-01"]
        self.assertEqual((stand.calls.count("shots one look"), stand.calls.count("viewer"), stand.calls.count("shots check"), film["redo"], len(film["seen"])), (1, 3, 0, 0, 1))
        self.assertIn("they had no remark to mend", stand.asked)

    def test_without_the_switch_or_without_the_short_check_the_writer_looks_first_as_before(self):
        for build in (dict(short_check=True), dict(one_look=True)):
            stand = Shooter(wrong=0); b, out = self.go(stand, **build)
            self.assertEqual((out["made"], stand.calls.count("shots look"), stand.calls.count("shots one look")), (1, 1, 0), str(build))
            import shutil; shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)

    def test_the_two_paragraphs_of_the_look_are_the_usual_ones_word_for_word(self):
        check, direct = batch_fast.paragraphs()
        self.assertIn(check[1:], P.SHOTS_LOOK); self.assertIn(direct[len("look as its film director"):], P.SHOTS_LOOK)
        self.assertTrue(batch_fast.one_look(NS(build=dict(one_look=True, short_check=True), cfg={}), {}, P.Player.__new__(P.Player)))
        for film, way in (({"looked": True}, P.Player.__new__(P.Player)), ({"change": "slower"}, P.Player.__new__(P.Player)), ({}, None)):
            self.assertFalse(batch_fast.one_look(NS(build=dict(one_look=True, short_check=True), cfg={}), film, way))


class SmallAndSure(unittest.TestCase):
    """Waste found in the first real order with the speed switches (26 Dec 2026), each cured without touching a check."""

    def test_a_rate_limit_of_the_service_is_waited_out_and_the_plans_limits_still_pause(self):
        J = batch_fast.J
        for said in ("API Error: 429 rate limit exceeded", "Too many requests, slow down", "rate_limit_error: please retry"): self.assertIs(type(J.trouble(said)), J.Busy, said)
        for said, kind in (("You've hit your 5-hour limit \u00b7 resets 9:50pm", "hours"), ("usage limit reached, rate limit applies", "plan"), ("You've hit your weekly limit", "plan"), ("quota exceeded", "plan")):
            got = J.trouble(said); self.assertIs(type(got), J.Limit, said); self.assertEqual(got.kind, kind, said)

    def test_a_track_whose_words_and_recordings_were_heard_is_not_heard_again(self):
        import numpy as np, batch_film as F
        from tempfile import TemporaryDirectory
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); folder = Path(temp.name); heard = []
        take = np.ones(F.RATE) * .1
        def beats(gap): return [dict(n=1, say="Oh. A log!", show="a", start_s=0, end_s=1.5, say_at=.2), dict(n=2, say="", show="b", start_s=1.5, end_s=1.5 + gap), dict(n=3, say="He sits down", show="c", start_s=1.5 + gap, end_s=3 + gap, say_at=1.7 + gap)]
        def hear(wav, where, ears, spoken): heard.append(1); return [s[1] + .1 * i for i, s in enumerate(spoken)], 1.0, [], "oh a log he sits down"
        caps = lambda: json.loads((folder / "voice.json").read_text(encoding="utf-8"))["caps"]
        with patch.object(F, "hear", hear):
            F.voice(folder, beats(1), [take, None, take], "kokoro x", once=True); first = caps()
            F.voice(folder, beats(3), [take, None, take], "kokoro x", once=True); moved = caps()
            self.assertEqual(len(heard), 1, "a silent beat got another length: the same recordings are not heard again")
            self.assertAlmostEqual(moved[-1]["a"] - first[-1]["a"], 2.0 * F.FPS, delta=2, msg="the caption after the silent beat moved with it, two seconds in frames"); self.assertEqual(moved[0]["a"], first[0]["a"])
            F.voice(folder, beats(3), [take, None, take * .5], "kokoro x", once=True); self.assertEqual(len(heard), 2, "another recording is heard")
            F.voice(folder, beats(3), [take, None, take * .5], "kokoro x"); self.assertEqual(len(heard), 3, "without the switch every track is heard, as before")
        bad = []
        def poor(wav, where, ears, spoken): bad.append(1); return [s[1] for s in spoken], (.2 if len(bad) == 1 else 1.0), ["log"], "something else"
        with patch.object(F, "hear", poor):
            with self.assertRaises(F.Fault): F.voice(folder, beats(5), [take * .3, None, take], "kokoro x", once=True)
            F.voice(folder, beats(5), [take * .3, None, take], "kokoro x", once=True)
        self.assertEqual(len(bad), 2, "a hearing that failed is not remembered: the next try hears the track again")

    def test_the_planned_length_is_advice_for_the_script_writer_only_with_the_switch(self):
        J = batch_fast.J; card = dict(platform="instagram", seconds=35, format=dict(hook="h", progression="p", payoff="q")); idea = dict(title="t", subject="s", turn="u", words="told", fact="f1")
        brief = dict(brand="Neuphoria", product_kind="game", facts=dict(f1=dict(statement="Logs stack", claim_allowed=False)))
        usual, near = J.script(card, idea, brief, "taste"), J.script(card, idea, brief, "taste", near=True)
        self.assertIn("this story takes the time it needs", usual); self.assertNotIn("Advice, never a rule", usual)
        self.assertIn("about 35 seconds, and that is about what this one should run", near); self.assertIn("Advice, never a rule", near); self.assertNotIn("this story takes the time it needs", near)

    def test_every_turn_is_kept_with_what_it_was_given_and_what_it_answered(self):
        from tempfile import TemporaryDirectory
        J = batch_fast.J; temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); root = Path(temp.name)
        jobs = J.Jobs(root / "jobs.jsonl"); jobs.call = lambda *a, **k: dict(result='{"ok": "yes"}', session_id="s1", usage=dict(output_tokens=5))
        jobs.run("shots check", "ig-01", "the question"); self.assertFalse((root / "turns").exists(), "nothing is kept without the switch")
        jobs.keep = root / "turns"; jobs.run("shots check", "ig-01#2", "the question, again")
        kept = [json.loads(x.read_text(encoding="utf-8")) for x in (root / "turns").glob("*.json")]
        self.assertEqual([(k["role"], k["film"], k["prompt"], k["answer"]) for k in kept], [("shots check", "ig-01#2", "the question, again", '{"ok": "yes"}')])
        T.BatchTest.setUp(self); switched(self, keep_turns=True); b = batch.Batch("t1", jobs=Stand()); self.assertEqual(b.jobs.keep, b.dir / "turns")
        threads = [threading.Thread(target=jobs.run, args=("viewer", "ig-02", f"viewer {i}")) for i in range(3)]; [x.start() for x in threads]; [x.join() for x in threads]
        self.assertEqual(len(list((root / "turns").glob("*viewer-ig-02.json"))), 3, "three viewers of one film at the same moment leave three turns")

    def test_work_beside_a_film_is_waited_for_before_its_fault_goes_on(self):
        import time
        done = []; side = batch_fast.Beside(lambda: (time.sleep(.3), done.append("side")))
        def breaks(): raise ValueError("the film's own step failed")
        with self.assertRaises(ValueError): batch_fast.guarded(side, breaks)
        self.assertEqual(done, ["side"], "the side work had ended when the fault came out"); self.assertEqual(batch_fast.guarded(None, lambda x: x + 1, 1), 2)

    def test_a_test_of_the_skill_teaches_no_habit_and_leaves_no_example_in_a_shared_stage(self):
        from tempfile import TemporaryDirectory
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup); root = Path(temp.name) / "runs/t1"; root.mkdir(parents=True)
        for cfg, lines in ((dict(purpose="test"), 0), ({}, 1)):
            batch_fast.R.learn(NS(cfg=cfg, root=root, jobs=None), dict(slot="ig-01", tries=1), ["a habit seen twice"], "film")
            path = root.parents[1] / "state/stumbles.jsonl"; self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()) if path.is_file() else 0, lines, str(cfg))
        way = P.Player.__new__(P.Player); way.B = NS(cfg=dict(purpose="test")); way.dress = dict(life=0); way.home = root; way.desk = root
        way.keep(); self.assertFalse((root / "shots-example.json").exists())


if __name__ == "__main__":
    unittest.main()
