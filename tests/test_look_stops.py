"""One look (scripts/batch_fast.py, scripts/batch_mend.py) through stops, kills and the paths a fresh reader found on 26 Dec 2026 (review 4):
after a kill an old mark hid a child from the next mending; without the route no later mending was drawn; a limit inside the cheap cures lost a paid
mending; a stop after the look brought the usual whole look on top; a kill right after the look made the writer look twice; and a bare "done" left
what three strangers had said on the writer's word alone."""
import json, shutil, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T, test_shots as TS
from test_batch import batch, machine
from test_shots import Shooter
import batch_ask, batch_cause as W, batch_film as F, batch_jobs as J, batch_judge as V, batch_remarks as M

OWED = lambda film, att, ready: film["seen"][-1] if ready and film.get("seen") and film.get("acted", film["redo"]) < len(film["seen"]) else None  # the suite writes no video file
ON = dict(one_look=True, short_check=True, route=True)
CHILD = "yes, a boy of about ten at 3 s"
real_cause = W.cause


def cause(x, beats, end=None, long=None):
    t = M.text(x)
    return "caption" if "gone too soon" in t else "length" if "drags on" in t else real_cause(x, beats, end, long)


def there_too(b, film, broken):
    """The blind reader of batch_ask.carried answering "it is in the earlier drawing too": the suite writes no video file, so the real one would ask nobody."""
    seen = film.get("seen") or []
    for i, v in enumerate(seen[:-1]):
        for x in [x for w in seen[i + 1:] for x in broken(w["found"])]:
            if not M.has(v["found"], M.text(x)) and not broken(v["found"]): v["found"] = list(v["found"]) + [x]


class Plan(Shooter):
    """views: what the viewers of viewing 1, 2, 3 say, each a set of: child, fault, drags, soon. look, redo, check: 'done', 'bare' or 'change'.
    stop: ((job, its number), 'limit' or 'kill'). A kill puts the state file back as it lay on the disk at that job: nothing after it was saved."""

    def __init__(self, views=(), look="done", redo="change", check="done", stop=None, answerer=()):
        super().__init__(wrong=0); self.views, self.look, self.redo, self.check, self.stop, self.answerer = list(views), look, redo, check, stop, list(answerer)
        self.got, self.viewing, self.roles, self.state, self.snap, self.rendered = [], 0, {}, None, None, []

    def now(self):
        return set(self.views[self.viewing - 1]) if 0 < self.viewing <= len(self.views) else set()

    def tick(self, role):
        self.roles[role] = self.roles.get(role, 0) + 1
        if sum(self.roles.values()) > 400: raise J.Stop("more than 400 jobs for one film: a loop")
        if self.stop and (role, self.roles[role]) == tuple(self.stop[0]):
            how, self.stop = self.stop[1], None
            if how == "kill": self.snap = self.state.read_bytes()
            raise J.Limit(f"the plan's limit was reached (stand-in for a {how})", "plan")

    def run(self, role, film, prompt, **how):
        self.tick(role)
        if role.startswith("shots"): self.got.append((role, prompt))
        said = dict(n=1, remark="x", answer="left on purpose")
        if role == "shots one look" and self.look == "bare": self.calls.append(role); return '{"done": true}', "s"
        if role == "shots one look" and self.look == "done": self.calls.append(role); return json.dumps(dict(done=True, answered=[said])), "s"
        if role == "shots redo" and self.redo == "done": self.calls.append(role); return json.dumps(dict(answered=[said])), "s"
        if role == "shots check" and self.check == "done": self.calls.append(role); return '{"done": true}', "s"
        if role == "shots length": self.calls.append(role); return json.dumps(dict(seconds={}, beats=[])), "s"
        return super().run(role, film, prompt, **how)

    def ask(self, role, film, prompt, need, **how):
        self.tick(role)
        if role == "line again": self.calls.append(role); return dict(written="")  # the cheap cure of a caption that was gone too soon
        if role == "answerer" and self.answerer: self.calls.append(role); return dict(mend=self.answerer.pop(0), left={})
        got = super().ask(role, film, prompt, need, **how); w = self.now()
        if role == "viewer looks again":
            got = dict(got, faults=[])
            if "child" in w: got["child"] = CHILD
            if "fault" in w: got["faults"].append(dict(second=3, what="hand misses the log", how_bad="must"))
            if "drags" in w: got["faults"].append(dict(second=4, what="the walk to the log drags on and on, so slow", how_bad="must"))
            if "soon" in w: got["faults"].append(dict(second=4, what="the line was gone too soon to read the words", how_bad="must"))
        return got


class Stops(unittest.TestCase):
    setUp = T.BatchTest.setUp
    ready, timed = TS.PlayedTest.ready, TS.PlayedTest.timed

    def sit(self, st, build=ON, again=False):
        """One sitting of the batch. After a kill the state file is as it lay at that job."""
        (self.home / "runs/t1/batch.json").write_text(json.dumps(dict(art_style="plain 3D, the user's words", build=build)), encoding="utf-8")
        b = batch.Batch("t1", lanes=1, jobs=st, only=["ig-01"]); st.films = lambda: b.mine; st.state = b.dir / "state.json"
        if not again: self.ready(b); self.out = []
        watch, draw = V.watched, F.film
        def watched(bb, *a):
            st.viewing += 1; return watch(bb, *a)
        def render(folder, key, frames, video):
            shots = b.folder(b.mine[0]) / "desk/shots.json"; st.rendered.append((Path(video).name, shots.read_text(encoding="utf-8") if shots.is_file() else "")); return draw(folder, key, frames, video)
        with patch.object(V, "owed", OWED), patch.object(V, "watched", watched), patch.object(V, "place", lambda file, out: self.out.append(Path(file).name)), patch.object(F, "film", render), patch.object(F, "voice", lambda *a, **k: None), patch.object(V, "landed", lambda *a: None), patch.object(W, "cause", cause), patch.object(batch_ask, "carried", there_too):
            out = b.go()
        if st.snap is not None: st.state.write_bytes(st.snap); st.snap = None
        return b, out

    def since(self, st, k, *more):
        return [c for c in st.calls[k:] if c.startswith("shots") or c in ("viewer", "answerer", *more)]

    def test_after_a_kill_a_child_in_the_newest_drawing_is_still_mended(self):
        """The look answered every remark but one, a cheap cure made a second drawing, a stranger saw a child in it, and the process died in the mending."""
        for how in ("kill", "limit"):
            machine(self); self.timed(); st = Plan(views=[{"fault", "soon"}, {"child"}], look="done", stop=(("shots redo", 1), how))
            self.sit(st); b, out = self.sit(st, again=True); film = b.mine[0]
            self.assertEqual((out["state"], out["made"]), ("DONE", 1), how)
            self.assertTrue(any(CHILD[:12] in p for r, p in st.got if r == "shots redo"), f"{how}: the mending after the restart names the child")
            self.assertEqual(self.out[-1], "video-2.mp4", f"{how}: the mended drawing goes out"); self.assertFalse(V.broken(film["seen"][-1]["found"]))
            self.assertFalse([x for x in M.texts(film.get("remarks")) if x.startswith("Never allowed")], how)
            shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)

    def test_after_a_kill_no_mark_of_the_drawing_before_comes_back(self):
        """The look changed the list, that drawing was watched, and the process died in the next job. What was written with the viewing must not still say
        that a changed list waits to be watched: started again, the film would be drawn and watched once more and what its viewer said never weighed.
        This holds the order of batch_mend.shoot alone (the marks go in the same write as the viewing), without the net of the test above."""
        machine(self); self.timed(); st = Plan(views=[{"fault"}, {"fault"}, set()], look="change", answerer=[[1], [1]], stop=(("answerer", 1), "kill"))
        b, out = self.sit(st); k = len(st.calls); on_disk = json.loads(st.state.read_text(encoding="utf-8"))["films"]["ig-01"]; b, out = self.sit(st, again=True); film = b.mine[0]
        self.assertEqual((len(on_disk["seen"]), on_disk.get("unwatched"), on_disk.get("rest")), (2, None, None), "the record of the second viewing carries no mark of the drawing before it")
        self.assertEqual(self.since(st, k)[:4], ["answerer", "shots redo", "shots check", "viewer"], "what the second viewer said is weighed and mended first: nothing is drawn or watched before that")
        self.assertEqual((out["made"], len(film["seen"]), self.out[-1]), (1, 3, "video-2.mp4"))

    def test_what_breaks_the_film_is_mended_whatever_the_record_still_carries_of_an_earlier_look(self):
        """`rest` names the remarks an earlier look had not answered. A record that still carries it beside a newer viewing (written by the code as it was before
        26 Dec 2026, or left by anything else) must never hide a child from the mending. This holds the filter of batch_mend.shoot alone, without the order above."""
        machine(self); self.timed(); st = Plan(views=[{"fault", "soon"}, {"child"}], look="done", stop=(("shots redo", 1), "limit"))
        b, out = self.sit(st); state = json.loads(st.state.read_text(encoding="utf-8")); film = state["films"]["ig-01"]; left = [M.text(x) for x in film["seen"][0]["found"] if x.get("sits_in") == "caption"]
        self.assertEqual((len(film["seen"]), "rest" in film, bool(left)), (2, False, True)); film["rest"] = left; st.state.write_text(json.dumps(state), encoding="utf-8")
        b, out = self.sit(st, again=True); film = b.mine[0]
        self.assertEqual((out["state"], out["made"]), ("DONE", 1)); self.assertTrue(any(CHILD[:12] in p for r, p in st.got if r == "shots redo"), "the mending names the child")
        self.assertEqual(self.out[-1], "video-2.mp4"); self.assertFalse(V.broken(film["seen"][-1]["found"])); self.assertFalse([x for x in M.texts(film.get("remarks")) if x.startswith("Never allowed")])

    def test_without_the_route_every_mending_after_the_look_is_drawn(self):
        for tag, views, answerer in (("the look had no remark and its drawing shows a child", [set(), {"child"}, set(), set()], []), ("the remark is still there and the answerer wants it mended", [{"fault"}, {"fault"}, set()], [[1]]), ("a child before and after the look", [{"child"}, {"child"}, set(), set()], [])):
            machine(self); self.timed(); st = Plan(views=views, look="change", answerer=list(answerer))
            b, out = self.sit(st, dict(ON, route=False)); film = b.mine[0]
            self.assertEqual((out["state"], out["made"], film["tries"]), ("DONE", 1, 1), tag)
            self.assertEqual(len(st.rendered), 1 + st.calls.count("shots one look") + st.calls.count("shots redo"), f"{tag}: every list the writer changed was drawn")
            self.assertEqual(st.calls.count("shots redo"), 1, tag); self.assertEqual(self.out[-1], "video-2.mp4", tag); self.assertFalse(V.broken(film["seen"][-1]["found"]), tag)
            shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)
        # Since every changed list is marked as not watched yet, that mark alone gets it drawn, and the three films above cannot tell whether the loop also
        # moves on how many viewings were acted on (27 Dec 2026: 240 random films came out the same with that line taken out). That count is the second net:
        # a record that lacks the mark, as every record written before 26 Dec 2026 does, must still get its mended list checked, drawn and watched.
        machine(self); self.timed(); st = Plan(views=[{"fault"}, {"fault"}, set()], look="change", answerer=[[1]], stop=(("shots check", 2), "limit"))
        b, out = self.sit(st, dict(ON, route=False)); state = json.loads(st.state.read_text(encoding="utf-8")); film = state["films"]["ig-01"]
        self.assertEqual((film.pop("unwatched", None), len(film["seen"]), film["redo"]), (True, 2, 2), "paused while the second mending was being checked"); st.state.write_text(json.dumps(state), encoding="utf-8")
        k = len(st.calls); b, out = self.sit(st, dict(ON, route=False), again=True)
        self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], "the mended list is checked, drawn and watched, not left on the desk"); self.assertEqual((out["made"], self.out[-1]), (1, "video-2.mp4"))

    def test_a_limit_inside_the_cheap_cures_never_loses_a_mending_that_was_made(self):
        machine(self); self.timed(); n = []; real = W.mend
        def mend(*a):
            n.append(1)
            if len(n) == 1: raise J.Limit("the plan's limit", "plan")
            return real(*a)
        st = Plan(views=[{"fault"}, {"fault", "drags"}], look="change", answerer=[[1], []])
        with patch.object(W, "mend", mend):
            b, out = self.sit(st); k = len(st.calls); self.assertTrue(b.mine[0].get("unwatched"), "the list that the second mending changed is marked before anything can stop"); b, out = self.sit(st, again=True)
        self.assertEqual(out["made"], 1); self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], "started again, the changed list is checked, drawn and watched")
        self.assertIn((b.folder(b.mine[0]) / "desk/shots.json").read_text(encoding="utf-8"), [x for _, x in st.rendered], "the list on the desk is one that was drawn")
        self.assertEqual(self.out[-1], "video-2.mp4")

    def test_a_stop_while_the_changed_list_is_watched_brings_no_second_whole_look(self):
        machine(self); self.timed(); st = Plan(views=[{"fault"}], look="change", stop=(("viewer", 4), "limit"))
        b, out = self.sit(st); k = len(st.calls); b, out = self.sit(st, again=True)
        self.assertEqual(out["made"], 1); self.assertEqual(self.since(st, k, "eyes"), ["viewer"], "its changed beats were checked before the stop: it is only watched")
        self.assertEqual(st.calls.count("shots look"), 0)

    def test_a_kill_right_after_the_look_never_makes_the_writer_look_twice(self):
        machine(self); self.timed(); n = []; real = W.mend; st = Plan(views=[{"fault", "soon"}], look="change")
        def mend(*a):
            n.append(1)
            if len(n) == 1: st.snap = st.state.read_bytes(); raise J.Limit("stand-in for a kill inside the cheap cures", "plan")
            return real(*a)
        with patch.object(W, "mend", mend):
            b, out = self.sit(st); on_disk = json.loads(st.state.read_text(encoding="utf-8"))["films"]["ig-01"]
            self.assertEqual((on_disk.get("looked"), on_disk.get("unwatched")), (True, True), "the record on the disk says the look was taken and its list is not watched yet")
            b, out = self.sit(st, again=True)
        self.assertEqual(out["made"], 1); self.assertEqual(st.calls.count("shots one look"), 1)
        self.assertIn((b.folder(b.mine[0]) / "desk/shots.json").read_text(encoding="utf-8"), [x for _, x in st.rendered])

    def test_what_three_strangers_said_is_weighed_when_the_writer_only_says_done(self):
        machine(self); self.timed(); st = Plan(views=[{"fault"}, set()], look="bare", answerer=[[1]])
        b, out = self.sit(st); film = b.mine[0]
        self.assertEqual(out["made"], 1); self.assertEqual((st.calls.count("answerer"), st.calls.count("shots redo")), (1, 1), "the answerer sent it back and it was mended")
        self.assertEqual((self.out[-1], film["redo"]), ("video-1.mp4", 1))
        shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)
        machine(self); self.timed(); st = Plan(views=[{"fault"}], look="bare", answerer=[[]])
        b, out = self.sit(st); film = b.mine[0]
        self.assertEqual((out["made"], st.calls.count("answerer"), st.calls.count("shots redo"), self.out[-1]), (1, 1, 0, "video-0.mp4"), "left by the answerer: the first drawing goes out, with the answerer's reason")
        self.assertNotIn("changed no beat for it", json.dumps(film.get("why_left") or {}), "the reason in the report is the answerer's, not the writer's silence")


if __name__ == "__main__":
    unittest.main()
