"""Lean checks (scripts/batch_lean.py, the switch "lean_checks"). 27 Dec 2026, an audit of sixteen stored films: every script was rewritten twice and
every film mended twice, because a remark that earns one more round was left after every single viewing. With the switch a further round needs a
remark a viewer of the whole film would feel, the third reading of a script has no stranger, and two reader jobs no longer wait for an answer they
do not need. What breaks the film or the brand is never weighed this way. No provider, player, video or real state."""
import json, sys, threading, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T, test_shots as TS
from test_batch import batch, machine
from test_shots import Shooter
import batch_clear as C, batch_film as F, batch_judge as V, batch_lean as L, batch_remarks as M, batch_round as R, batch_view

HAND = lambda felt, again="yes": dict(about="his hand misses the log", kind="unclear", second="3", again=again, felt=felt)  # what a marker makes of one stranger's words (a matter of staging, so it is the shot writer's)
WHO = lambda felt, again="yes": dict(about="who the man is", kind="unclear", second="", again=again, felt=felt)
SLOW = "hand misses the log"  # what a viewer's slow second look finds
CHILD = "yes, a boy of about ten at 3 s"
ON = dict(lean_checks=True, route=True, short_check=True)


class Lean(Shooter):
    """read, seen: for each reading of the script and each viewing of the film, the remarks the marker makes of every stranger's words.
    slow: for each viewing, what every viewer's slow second look finds. kid: the viewings in which a child is seen. listed: what the one list answers
    as "felt" for every cause (None: it does not say). answerer: which remarks it sends back, asking after asking. untrue: the readings whose truth
    check finds something. look: "done" when the writer's one look leaves every beat."""

    def __init__(self, read=(), seen=(), slow=(), kid=(), listed=None, answerer=(), untrue=(), look=None):
        super().__init__(wrong=0); self.read, self.seen, self.slow, self.kid, self.listed, self.answers, self.untrue, self.look = list(read), list(seen), list(slow), set(kid), listed, list(answerer), set(untrue), look
        self.reading = self.viewing = 0; self.prompts, self.beside, self.drawn = [], [], None; self.marked, self.keyed, self.drop = threading.Event(), threading.Event(), False

    def now(self, rows, n):
        return list(rows[n - 1]) if 0 < n <= len(rows) else []

    def ask(self, role, film, prompt, need, **how):
        self.prompts.append((role, prompt))
        if role == "marker":  # every answer got, and the remarks of this reading or viewing
            self.calls.append(role); said = self.now(self.seen, self.viewing) if self.viewing else self.now(self.read, self.reading)
            if self.viewing: self.marked.set()
            return dict(scripts={one: dict(marks={str(i): dict(got="yes", instead="") for i in range(1, 5)}, remarks=[dict(r) for r in said]) for one in film.split(",")})
        if role == "answerer" and self.answers:
            self.calls.append(role); return dict(mend=self.answers.pop(0), left={"1": "it belongs to the joke"})
        if role == "viewer answers": self.marked.clear()
        if role == "key" and self.drawn: self.keyed.set()  # the questions are asked for after the first drawing was written
        if role == "viewer looks again": self.beside.append(self.marked.wait(2))  # held until this viewing's marker was asked, or two seconds
        got = super().ask(role, film, prompt, need, **how)
        if role == "one list" and self.listed is not None: got = dict(causes=[dict(c, felt=self.listed) for c in got["causes"]])
        if role == "viewer looks again": got = dict(got, faults=[dict(second=3, what=x, how_bad="must") for x in self.now(self.slow, self.viewing)], child=CHILD if self.viewing in self.kid else "no")
        if role == "truth" and self.reading in self.untrue: got = dict(scripts={slot: dict(row, unsupported="yes, it says that logs fly") for slot, row in got["scripts"].items()})
        return got

    def run(self, role, film, prompt, **how):
        self.prompts.append((role, prompt))
        if role == "shots": self.drawn = {k: self.films()[0].get(k) for k in ("understood", "reads", "broken", "fixes")}  # the script's record as it goes to its drawing
        if role == "shots" and self.drop: self.films()[0].pop("key", None)  # as a line that was said or written anew drops them
        if role == "shots one look" and self.look == "done": self.calls.append(role); return json.dumps(dict(done=True, answered=[dict(n=1, answer="it reads well as it is")])), "s"
        return super().run(role, film, prompt, **how)

    def said(self, role):
        return [p for r, p in self.prompts if r == role]


class Films(unittest.TestCase):
    setUp = T.BatchTest.setUp
    ready, timed = TS.PlayedTest.ready, TS.PlayedTest.timed

    def go(self, stand, render=None, **build):
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=build)), encoding="utf-8")
        machine(self); self.timed(); b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); watch, read = V.watched, batch.Batch.read
        def watched(bb, *a): stand.viewing += 1; return watch(bb, *a)
        def reading(bb, films): stand.reading += 1; return read(bb, films)
        with patch.object(V, "watched", watched), patch.object(batch.Batch, "read", reading), patch.object(F, "film", render or F.film):
            out = b.go()
        self.assertEqual((out["state"], out["made"]), ("DONE", 1)); return b.s["films"]["ig-01"], b

    def again(self, b):
        __import__("shutil").rmtree(self.home / "runs/t1/batch"); __import__("shutil").rmtree(b.stages)


class Felt(Films):
    """a. A further round needs a remark a viewer would feel."""

    def test_a_film_whose_only_weighty_remark_is_not_felt_is_mended_once_and_goes_out_with_it_as_advice(self):
        """Three viewers find a fault, the film is mended, and the one viewer of the mended film says the same again. Today that always earns a second
        mending. With the switch it earns one only when a viewer of the whole film would feel it."""
        for tag, felt, build, redo, seen in (("not felt: advice", "no", ON, 1, 2), ("felt: mended once more, as today", "yes", ON, 2, 3), ("no answer counts as felt", None, ON, 2, 3), ("without the switch nobody reads the field", "no", dict(route=True, short_check=True), 2, 3)):
            stand = Lean(seen=[[], [HAND(felt)]], slow=[[SLOW]], answerer=[[1]] if redo == 2 else []); film, b = self.go(stand, **build); asked = stand.said("answerer")
            self.assertEqual((stand.calls.count("shots redo"), film["redo"], len(film["seen"])), (redo, redo, seen), tag); self.assertEqual(len(asked), 1, f"{tag}: the answerer is asked once, as ever, and no job is added")
            self.assertEqual("It was mended as often as a film may be" in asked[0], redo == 1, f"{tag}: whether it may send anything back"); self.assertEqual(film["seen"][1]["found"][0].get("felt"), False if felt == "no" and build is ON else None, tag)
            self.assertEqual(('"again":"yes or no","felt":"yes or no"}]' in stand.said("marker")[-1], "looks wrong on the screen: it is mended" in asked[0], "When in doubt, yes." in asked[0]), (build is ON, build is not ON, build is ON), f"{tag}: what the marker and the answerer are asked")
            if redo == 1:
                left = [x for x in M.texts(film["remarks"]) if "his hand misses the log" in x]
                self.assertEqual(len(left), 1, "the remark is not lost"); self.assertIn(M.STAYED + L.ADVICE + ". it belongs to the joke", left[0], "and the report says that it was advice, with the answerer's own reason behind it")
                self.assertIn("Said of an earlier version", (b.root / "films/report.md").read_text(encoding="utf-8"), "what the first mending was for is in the report as ever")
            self.again(b)

    def test_several_viewers_the_one_list_says_whether_a_cause_is_felt(self):
        """The writer's one look leaves every beat. Today a fault at a named second then goes to the answerer, who always sent it back (12 of 12)."""
        for tag, listed, redo, asked in (("not felt: the writer's word stands", "no", 0, 0), ("felt: weighed and mended, as today", "yes", 1, 1), ("the list does not say: felt", None, 1, 1)):
            stand = Lean(slow=[[SLOW]], listed=listed, look="done", answerer=[[1]]); film, b = self.go(stand, one_look=True, **ON)
            self.assertEqual((stand.calls.count("shots redo"), stand.calls.count("answerer"), film["redo"]), (redo, asked, redo), tag); self.assertEqual({x.get("felt") for x in film["seen"][0]["found"]}, {False} if listed == "no" else {None}, tag)
            self.assertIn('- "felt": yes or no. Would a person who watches the whole video once, at its own speed, on a phone, notice this and mind?', stand.said("one list")[0]); self.assertIn('"habit":"","felt":"yes or no"}]}', stand.said("one list")[0])
            if not redo: self.assertIn("changed no beat for it", json.dumps(film["why_left"]), "the remark stays with the writer's own reason")
            self.again(b)

    def test_what_breaks_the_film_is_mended_whatever_anybody_says_about_felt(self):
        stand = Lean(seen=[[], [HAND("no")]], slow=[[SLOW]], kid=[2]); film, b = self.go(stand, **ON)
        self.assertEqual((stand.calls.count("shots redo"), film["redo"]), (2, 2)); self.assertIn(CHILD[:12], stand.said("shots redo")[1], "the second mending names the child"); self.assertFalse(V.broken(film["seen"][-1]["found"]))
        broken = dict(text="Never allowed, a character who looks under 18: a boy", felt=False); small = dict(text="Said again by another viewer, unclear: his hand", felt=False); on = NS(build=dict(lean_checks=True))
        self.assertEqual((L.felt(broken), L.felt(small), L.felt(dict(small, felt=None)), L.felt("Picture fault at 3 s: x")), (True, False, True, True), "a broken remark marked not felt by mistake counts all the same")
        self.assertEqual((L.weighty(on, [small]), L.weighty(on, [small, "Picture fault at 3 s: x"]), L.weighty(NS(build={}), [small]), V.go_on([broken], True, 0, 1, 2)), (False, True, True, "mend"))

    def test_a_script_is_rewritten_a_second_time_only_for_a_remark_a_viewer_would_feel(self):
        for tag, felt, build, scripts in (("not felt: it goes on to its drawing with the remark as advice", "no", dict(lean_checks=True), 2), ("felt: rewritten once more, as today", "yes", dict(lean_checks=True), 3), ("without the switch", "no", {}, 3)):
            stand = Lean(read=[[WHO("yes", "no")], [WHO(felt)]]); film, b = self.go(stand, **build)
            self.assertEqual((stand.calls.count("script"), stand.drawn["fixes"], stand.drawn["reads"]), (scripts, scripts - 1, scripts), tag)
            if scripts == 2:
                self.assertEqual([x.get("felt") for x in film["stumbled"]], [False]); self.assertIn("who the man is", stand.said("shots")[0], "whoever draws it is told what was still said")
            self.again(b)

    def test_the_question_is_the_owners_and_it_reaches_all_three_who_are_asked(self):
        on, off = NS(build=dict(lean_checks=True)), NS(build={}); rows = [dict(id="a", key=[], told="x was about the same thing. really", answers={}, before=[])]
        for form in (R.LIST, V.WEIGH, V.ROUTED): self.assertIs(L.listing(off, form), form); self.assertIs(L.weighed(off, form), form)
        self.assertIs(L.marker(off, C.mark), C.mark); listed = L.listing(on, R.LIST); marker = L.marker(on, C.mark)(rows)
        self.assertEqual(listed.count("{story}") + listed.count("{beats}") + listed.count("{remarks}") + listed.count("{known}"), 4); listed.format(story="", beats="", remarks="", known="")
        self.assertIn('and "again": "yes" when one of the remarks in "before" was about the same thing, and "felt": "no" only when it is so small an aside', marker); self.assertIn('"again":"yes or no","felt":"yes or no"}]', marker)
        self.assertIn("x was about the same thing. really", marker, "what a stranger said is never rewritten"); self.assertEqual(len(marker), len(C.mark(rows)) + len(L.SAID) + len(',"felt":"yes or no"'))
        for form in (V.WEIGH, V.ROUTED):
            got = L.weighed(on, form); self.assertNotIn('looks wrong on the screen: it is mended', got); self.assertIn("When in doubt, yes.", got); self.assertIn("would a person who watches the whole film once, at its own speed, on a phone, notice this and mind?", got)
            self.assertIn("anything that can be taken as somebody hurt at the brand's own place", got); self.assertEqual(got.count("{"), form.count("{"), "the form still takes what it took")
        self.assertIn(L.RULES, L.weighed(on, "another form\n\nShape: x"), "a form that was reworded still gets the question")
        self.assertEqual([L.said_no(x) for x in ("no", "No.", "not really", None, "", "yes", "yes, but small", "maybe", True, False)], [True, True, False, False, False, False, False, False, False, True])

    def test_only_a_plain_no_marks_a_remark_and_never_a_question_the_story_lives_from(self):
        on, off = NS(build=dict(lean_checks=True)), NS(build={}); vital = [(1, C.VITAL + ": why he stops")]; plain = [(1, "The viewer, dull: slow"), (2, "Picture fault at 3 s: his hand"), (3, "Picture fault at 9 s: his cap")]; both = [(1, "The viewer, dull: slow"), (2, "Said again by another viewer, dull: slow")]
        self.assertEqual(L.cause(on, dict(felt="no"), plain, "x"), dict(text="x", felt=False)); self.assertEqual([L.cause(on, dict(felt=f), plain, "x") for f in ("yes", None, "", "no idea, perhaps", "not really")], ["x"] * 5, "when in doubt, yes")
        self.assertEqual((L.cause(on, dict(felt="no"), vital, "x"), L.cause(off, dict(felt="no"), plain, "x"), L.cause(off, {}, vital, "x")), (dict(text="x", vital=True), "x", "x"))
        self.assertEqual(L.cause(on, dict(felt="no"), both, "x"), "x", "two people told it of their own accord after one watch: it was noticed, whoever made the list")
        g = dict(marks=dict(marks={}, remarks=[HAND("no"), dict(about="", felt="no"), "junk", WHO("yes"), WHO(None)])); told = ["Hard to follow: a", "line 1", "line 2", "line 3"]
        self.assertEqual(L.alone(on, [g], g, told), ["Hard to follow: a", dict(text="line 1", felt=False), "line 2", "line 3"], "the marker's word for what one stranger alone said, and never for what the marks themselves found")
        self.assertIs(L.alone(on, [g, g], g, told), told, "when several watched the one list decides"); self.assertIs(L.alone(off, [g], g, told), told); few = told[:2]; self.assertIs(L.alone(on, [g], g, few), few, "lines and remarks that do not fit each other: nothing is marked")
        self.assertEqual(M.record(dict(text="x", felt=False))["felt"], False, "the mark stays on the remark's record wherever it goes")


class Strict(unittest.TestCase):
    """What is always strict stays strict when a viewer says it in their own words, not as an answer to a question."""

    def test_what_a_viewer_said_is_searched_and_not_only_the_new_words_of_the_list(self):
        on = NS(build=dict(lean_checks=True)); new = "The viewer: The empty pool stays on the screen too long"
        for said in ("The viewer, unclear: for a moment I thought he had drowned", "The viewer, unclear: looks like a boy of ten", "Picture fault at 3 s: a logo of another shop", L.UNREAL + ": the pool is square"):
            self.assertEqual(L.cause(on, dict(felt="no"), [(1, said), (1, "Picture fault at 3 s: his hand")], new), new, said)
        self.assertEqual(L.cause(on, dict(felt="no"), [(1, "Picture fault at 3 s: his hand")], new), dict(text=new, felt=False))

    def test_harm_a_child_or_another_brand_told_in_a_viewers_own_words_always_counts(self):
        no = lambda t: dict(text="Said again by another viewer, unclear: " + t, felt=False); on = NS(build=dict(lean_checks=True))
        for said in ("for a second was not sure whether the sons were hiding under the water or had actually drowned", "looked like a boy of twelve", "the sign of another coffee brand", "he seems dead", "a logo on the cup", "the price on the board", "she looks naked for a moment", "the man lies there lifeless", "he looks about twelve years old", "a robot answers", "a web shop, tea.com", "it says Rs 500"):
            self.assertTrue(L.felt(no(said)), said); self.assertTrue(L.weighty(on, [no(said)]), said)
        for said in ("his hand misses the log", "the brand board is a bit small", "the cup floats for half a second", "his cap is cut. Do: show the boy sooner"): self.assertFalse(L.felt(no(said)), said + ": advice")
        for text in (L.listing(on, R.LIST), L.marker(on, C.mark)([dict(id="a", key=[], told="x", answers={}, before=[])]), L.weighed(on, V.WEIGH), L.weighed(on, V.ROUTED)):
            self.assertEqual(text.count(L.ALWAYS), 1, "all who are asked are told what is always yes")


class Third(Films):
    """b. The third reading of a script has no stranger."""

    def test_whoever_draws_the_film_still_hears_what_the_last_stranger_stumbled_over(self):
        """A reading without a stranger wiped the list the shot writer works from: all sixteen stored films were drawn with three to seven such remarks in hand."""
        stand = Lean(read=[[WHO("yes", "no")], [WHO("yes")], [WHO("yes")]]); film, b = self.go(stand, lean_checks=True)
        self.assertEqual((stand.calls.count("script"), stand.calls.count("stranger")), (3, 4)); self.assertIn("who the man is", stand.said("shots")[0], "the third reading had nobody who could say that it was cured"); self.assertIn("who the man is", json.dumps(film["stumbled"]))
        on = NS(build=dict(lean_checks=True)); had = dict(untold=True, stumbled=[M.record("a"), M.record("b")]); new = [M.record("b"), M.record("c")]
        self.assertEqual(M.texts(L.stumbled(on, had, new)), ["b", "c", "a"], "added to, and nothing twice"); self.assertIs(L.stumbled(on, dict(had, untold=False), new), new, "a stranger read it: their word replaces the older one"); self.assertIs(L.stumbled(NS(build={}), had, new), new)

    def test_a_question_the_story_lives_from_that_did_not_arrive_keeps_the_third_stranger(self):
        on = NS(build=dict(lean_checks=True)); film = dict(slot="a", fixes=2)
        for x in (C.VITAL + ": why he stops", dict(text="Said again by another viewer: why he stops", vital=True)): L.read(on, film, [x]); self.assertFalse(film["read_whole"]); self.assertEqual(L.unread(on, [film]), set())
        L.read(on, film, ["The viewer, dull: slow"], True); self.assertEqual((film["read_whole"], film["untold"], L.unread(on, [film])), (True, True, {"a"}))

    def test_the_third_reading_asks_no_stranger_and_still_asks_whether_it_is_true(self):
        for tag, build, strangers in (("with the switch", dict(lean_checks=True), 4), ("without it", {}, 5)):
            stand = Lean(read=[[WHO("yes", "no")], [WHO("yes")], []]); film, b = self.go(stand, **build)
            self.assertEqual((stand.calls.count("script"), stand.calls.count("stranger"), stand.calls.count("truth"), stand.calls.count("key")), (3, strangers, 3, 3), f"{tag}: three writings, three truth checks, the questions written each time")
            self.assertEqual(stand.drawn, dict(understood=1.0, reads=3, broken=[], fixes=2), f"{tag}: the counts the loop goes by, and what the last stranger understood"); self.assertNotIn(V.UNREAD, json.dumps(film), "nobody is told that no reader answered")
            self.again(b)

    def test_a_script_that_was_rewritten_because_something_breaks_it_is_told_back_as_ever(self):
        stand = Lean(read=[[WHO("yes", "no")], [], []], untrue=[2]); film, b = self.go(stand, lean_checks=True)
        self.assertEqual((stand.calls.count("script"), stand.calls.count("stranger"), stand.calls.count("truth")), (3, 5, 3), "its second reading found something untrue: the rewrite gets its stranger")
        on = NS(build=dict(lean_checks=True)); film = dict(slot="a", fixes=2, read_whole=True); self.assertEqual(L.unread(on, [film, dict(film, slot="b", fixes=1), dict(film, slot="c", broken=["x"]), dict(film, slot="d", read_whole=False), dict(slot="e", fixes=2)]), {"a"})
        self.assertEqual(L.unread(NS(build={}), [film]), set()); L.read(on, film, [dict(text="Truth or a banned thing: x")]); self.assertFalse(film["read_whole"]); L.read(on, film, [V.UNREAD]); self.assertFalse(film["read_whole"])
        L.read(on, film, ["The viewer, dull: slow"]); self.assertTrue(film["read_whole"]); other = dict(read_whole=True, untold=True); L.read(NS(build={}), other, []); self.assertEqual(other, {}, "without the switch nothing of it stays")


class Beside(Films):
    """c. Side by side: which job was asked while which other was held."""

    def test_two_viewers_with_the_same_words_and_other_answers_keep_their_own_marks(self):
        film, into, on = dict(slot="ig-01"), {}, NS(build=dict(lean_checks=True)); marked = lambda b, rows: {i: f"marks of {said['1']}" for _, i, _, said in rows}
        for said in ({"1": "yes"}, {"1": "a tree"}): L.early(on, film, "he lifts a log", said, marked, into).result()
        rows = [(film, "ig-01#1", "he lifts a log", {"1": "yes"}), (film, "ig-01#2", "he lifts a log", {"1": "a tree"})]
        self.assertEqual(L.marks(on, rows, into, lambda b, rest: self.assertFalse(rest) or {}), {"ig-01#1": "marks of yes", "ig-01#2": "marks of a tree"})

    def test_a_limit_while_the_questions_are_written_waits_for_the_strangers_of_the_stills(self):
        import batch_fast; done = []
        def stills(*a): return batch_fast.Beside(lambda: (__import__("time").sleep(1), done.append(1)))
        class Out(Lean):
            def ask(self, role, film, prompt, need, **how):
                if role == "key" and self.drawn: raise T.J.Limit("the plan's limit", "plan")
                return super().ask(role, film, prompt, need, **how)
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=dict(ON, one_look=True))), encoding="utf-8")
        machine(self); self.timed(); stand = Out(); stand.drop = True; b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b)
        with patch.object(batch_fast, "stills", stills): out = b.go()
        self.assertEqual((out["made"], done), (0, [1]), "the pause waits for the work beside it")

    def test_the_marker_works_while_the_viewer_looks_again(self):
        for tag, build, markers in (("with the switch", ON, 3), ("without it", dict(route=True, short_check=True), 1)):
            stand = Lean(); film, b = self.go(stand, **build); viewing = stand.calls[stand.calls.index("viewer"):]
            self.assertEqual((stand.beside, viewing.count("marker")), ([build is ON] * 3, markers), f"{tag}: whether each viewer's marker was asked while that viewer's slow look was held")
            self.assertEqual((film["viewers"], film["understood"], len(film["seen"])), (3, 1.0, 1), tag); self.again(b)

    def test_a_marker_that_fails_beside_the_look_is_asked_again_after_it(self):
        real, n = batch_view.marked, []
        def marked(self_, rows):
            n.append([i for _, i, *_ in rows])
            if len(rows) == 1 and stand.viewing: raise T.J.Fault("the marker gave no answer")  # the one that is asked beside a viewer's slow look
            return real(self_, rows)
        stand = Lean()
        with patch.object(batch_view, "marked", marked): film, b = self.go(stand, **ON)
        self.assertEqual((n[-4:-1], n[-1]), ([["ig-01#1"]] * 3, ["ig-01#1", "ig-01#2", "ig-01#3"]), "each is asked under its film's name, or the report shares its cost among all films; all three are marked after the look, as without the switch"); self.assertEqual((film["viewers"], film["understood"]), (3, 1.0))

    def test_in_a_film_the_questions_a_changed_line_dropped_are_asked_for_while_it_is_rendered(self):
        for tag, build in (("with the switch", ON), ("without it", dict(route=True, short_check=True))):
            stand = Lean(); stand.drop = True; held = []
            def render(folder, key, frames, video): held.append(stand.keyed.wait(2)); return video  # the render, held until the questions were asked for, or two seconds
            film, b = self.go(stand, render, **build)
            self.assertEqual((held, stand.calls.count("key"), bool(C.questions(film["key"]))), ([build is ON], 2, True), f"{tag}: the same one job, beside the render or after it"); self.again(b)

    def test_questions_that_were_dropped_are_written_while_the_film_is_rendered(self):
        asked = threading.Event(); key = dict(questions=[dict(ask="why", answer="because", vital="yes")], camera=["a man"])
        jobs = NS(every=lambda role, rows, prompt, **how: (asked.set(), {r["id"]: key for r in rows})[1]); film = lambda: dict(slot="ig-01", idea=dict(subject="a log"), beats=[dict(say="", show="He lifts a log")])
        on, off = NS(build=dict(lean_checks=True), jobs=jobs), NS(build={}, jobs=jobs); one = film()
        self.assertEqual((L.keyed(on, one, lambda: asked.wait(2)), one.get("key")), (True, key), "the render was held, and the questions were asked for meanwhile")
        asked.clear(); self.assertEqual((L.keyed(on, one, lambda: asked.wait(.2)), asked.is_set()), (False, False), "questions that are there are not written again")
        two = film(); self.assertEqual((L.keyed(off, two, lambda: asked.wait(.2)), "key" in two), (False, False), "without the switch the render runs alone, and the viewing asks as ever")
        failing = NS(build=dict(lean_checks=True), jobs=NS(every=lambda *a, **k: (_ for _ in ()).throw(T.J.Fault("nobody wrote them")))); three = film()
        self.assertEqual((L.keyed(failing, three, lambda: "rendered"), "key" in three), ("rendered", False), "questions nobody could write here never cost the render")
        limit = NS(build=dict(lean_checks=True), jobs=NS(every=lambda *a, **k: (_ for _ in ()).throw(T.J.Limit("the plan's limit", "plan"))))
        with self.assertRaises(T.J.Limit): L.keyed(limit, film(), lambda: "rendered")


if __name__ == "__main__":
    unittest.main()
