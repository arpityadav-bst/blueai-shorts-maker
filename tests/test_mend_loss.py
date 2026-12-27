"""What a mending breaks on its way, and what a room has for the night. 27 Dec 2026, one short film: a lamp put aside by the first mending stood before somebody again after the second,
a small spoon that was hidden and shown again came back as a bar across the picture, and everything small had a black edge several times too thick. No provider, browser or player."""
import copy, json, re, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import safe
import test_shots as TS, batch_sight as SI, shots as S

ENDS = {1: 59, 2: 149}; SPANS = {1: (0, 59), 2: (60, 149)}


def made(*steps, first=()):
    """(shot list, play.json) of the small film with these steps in beat 2, and these added to beat 1."""
    shots = copy.deepcopy(TS.SHOTS); shots["beats"][0]["do"] += [dict(m) for m in first]; shots["beats"][1]["do"] += [dict(m) for m in steps]
    return shots, S.build(copy.deepcopy(shots), copy.deepcopy(TS.SCRIPT), TS.VOCAB, "instagram", "Neuphoria")["play"]


class Lost(unittest.TestCase):
    ASIDE = dict(t=1, who="crate", at=[4, 0, 0])

    def rows(self, old, new):
        return SI.dropped(old, new, ENDS, ENDS)

    def test_a_step_that_is_gone_from_a_beat_sent_anew_is_named_with_where_the_thing_stands_now(self):
        got = self.rows(made(self.ASIDE), made(dict(t=1, who="bob", mood="calm")))
        self.assertEqual(len(got), 1); self.assertIn('beat 2: "crate" was at [4, 0, 0]; your beat says nothing of it, so now it is at [1.5, 0, 0]', re.sub(r"\.0\b", "", got[0]))
        self.assertIn("not in the picture", self.rows(made(dict(t=1, who="crate", hide=True)), made(dict(t=1, who="bob", mood="calm")))[0])

    def test_what_was_not_lost_is_not_named(self):
        old = made(self.ASIDE)
        self.assertEqual(self.rows(old, old), [], "the same list"); self.assertEqual(self.rows(old, made(dict(t=.5, who="crate", at=[3, 0, 0]))), [], "it is told where it goes: that is a choice")
        self.assertEqual(self.rows(old, made(dict(t=1, who="bob", mood="calm"), first=[self.ASIDE])), [], "the beat before does it now")
        self.assertEqual(self.rows(old, made(dict(t=1, who="bob", mood="calm"), first=[dict(t=1, who="crate", at=[-3, 0, 1])])), [], "another staging altogether")
        gone = made(dict(t=1, who="bob", mood="calm")); gone[0]["things"].pop("crate"); self.assertEqual(self.rows(old, gone), [], "the thing itself was taken out")
        self.assertEqual(self.rows(made(dict(t=1, who="crate", turn=[0, 1, 0])), made(dict(t=1, who="bob", mood="calm"))), [], "a turn alone is no place")

    def test_a_puff_is_a_choice_too_and_a_step_may_move_into_the_next_beat(self):
        old = made(self.ASIDE); self.assertEqual(self.rows(old, made(dict(t=1, who="crate", poof=True))), []); self.assertEqual(len(self.rows(made(dict(t=1, who="crate", poof=True)), made(dict(t=1, who="bob", mood="calm")))), 1, "a puff that is gone is told")
        play = lambda *pos: dict(tracks=dict(cup=dict(pos=[dict(a=f, to=dict(p=p)) for f, p in pos], size=[dict(a=0, v=1)]))); cast = lambda one, two: dict(things=dict(cup={}), beats=[dict(n=1, do=one), dict(n=2, do=two)]); go = lambda t: dict(t=t, who="cup", at=[4, 0, 0])
        was = (cast([go(1)], []), play((0, [1, 0, 0]), (30, [4, 0, 0]))); now = lambda t: (cast([], [go(t)]), play((0, [1, 0, 0]), (60 + t * 30, [4, 0, 0])))
        self.assertEqual(self.rows(was, now(0)), [], "over the edge into the next beat"); self.assertEqual(len(self.rows(was, now(2))), 1, "much later it is missing for the whole of a beat")
        self.assertIn('was beside bob', self.rows(made(dict(t=1, who="crate", at={"by": "bob", "off": [-3, 0, 0]})), made(dict(t=1, who="bob", mood="calm")))[0])

    def way(self, folder, old, new, **film):
        desk = Path(folder) / "versions/1/desk"; desk.mkdir(parents=True)
        for name, data in zip(("shots.json", "play.json"), old): (desk / name).write_text(json.dumps(data), encoding="utf-8")
        (desk.parent / "version.json").write_text(json.dumps(dict(beats=[dict(n=1, end_s=2.0), dict(n=2, end_s=5.0)])), encoding="utf-8"); notes = []
        return NS(B=NS(note=lambda file, **row: notes.append((file, row))), film=dict(film or dict(seen=[dict(video="video-1.mp4")])), key="ig-01", desk=Path(folder) / "desk", shots=new[0], got=dict(play=new[1])), notes

    def test_the_writers_check_is_told_against_the_version_the_viewers_saw(self):
        with tempfile.TemporaryDirectory() as folder:
            way, notes = self.way(folder, made(self.ASIDE), made(dict(t=1, who="bob", mood="calm"))); said = SI.lost(way, SPANS)
            self.assertIn("LOST ON THE WAY", said); self.assertIn('"crate"', said); self.assertEqual([(f, r["about"]) for f, r in notes], [("decisions.jsonl", "lost in a mending")])
            way.film = dict(seen=[]); self.assertEqual(SI.lost(way, SPANS), "", "nobody has seen a version yet"); way.film = dict(seen=[dict(video="video-7.mp4")]); self.assertEqual(SI.lost(way, SPANS), "", "a version from before versions were kept")

    def test_a_version_that_cannot_be_read_never_costs_the_film(self):
        with tempfile.TemporaryDirectory() as folder:
            way, notes = self.way(folder, made(self.ASIDE), made()); (Path(folder) / "versions/1/desk/play.json").write_text("{", encoding="utf-8")
            self.assertEqual(SI.lost(way, SPANS), ""); self.assertEqual([f for f, _ in notes], ["faults.jsonl"])


class Size(unittest.TestCase):
    def sizes(self, *steps):
        return [r["v"] for r in made(*steps)[1]["tracks"]["crate"]["size"]]

    def test_what_was_hidden_comes_back_as_big_as_it_was(self):
        back = [dict(t=1, who="crate", hide=True), dict(t=2, who="crate", at=[2, 0, 0])]
        self.assertEqual(self.sizes(dict(t=.5, who="crate", size=.2, len=0), *back)[-3:], [.2, 0, .2]); self.assertEqual(self.sizes(*back)[-1], 1, "nothing was ever said of its size")
        self.assertEqual(self.sizes(dict(t=.5, who="crate", size=.2, len=0), back[0], dict(back[1], size=.6))[-1], .6, "a new size is still a new size")
        self.assertEqual(self.sizes(dict(t=.5, who="crate", size=.02, len=.3), *back)[-1], 1, "it shrank away before it was hidden: it does not come back as nothing")


class Kit(unittest.TestCase):
    """What the drawing code must hold. How it looks is seen by people."""
    def test_a_built_thing_gets_an_edge_that_fits_it(self):
        text = (HOME / "studio-kit/src/player.tsx").read_text(encoding="utf-8"); self.assertIn("o={edge(th.box, o.s)}", text); self.assertIn("Math.min(0.03,", text); self.assertIn("K(x)?.room", text)

    def test_the_light_of_a_frame_does_not_hang_on_the_frame_a_tab_began_with(self):
        """Several browser tabs draw one film. What is set once in a tab must never depend on the moment."""
        self.assertRegex((HOME / "studio-kit/src/core.tsx").read_text(encoding="utf-8"), r"environmentIntensity = [^;]*night[^;]*; \}, \[scene, night\]\)")

    def test_the_home_has_its_lamps_on_a_switch_and_nobody_sleeps_in_glasses(self):
        board = json.loads((HOME / "rooms/home/board.json").read_text(encoding="utf-8")); self.assertEqual(list(board["kinds"]["room_lamps"]["set"]), ["lamps"]); self.assertTrue(board["kinds"]["room_lamps"]["room"]); self.assertNotIn("room_lamps", json.dumps(S.parade(board)), "there is nothing to look at")
        code = (HOME / "rooms/home/board.tsx").read_text(encoding="utf-8"); self.assertIn("room: true }", code); self.assertIn("glasses: false", code)
        self.assertIn("room={room ? setAt(room, f) : undefined}", (HOME / "studio-kit/src/player.tsx").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
