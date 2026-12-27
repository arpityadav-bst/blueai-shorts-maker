"""The ledger of remarks and the beats a mending touches (scripts/batch_ledger.py, the switches "remark_ledger" and "touched_beats").
26 Dec 2026, what a stranger found in the mending loop: a mending that was thrown away after three failed corrections still counted as made and stood in
the report as redrawn; a stop between writing the list and saving the record sent the same remarks to the writer again, uncounted; and the check after
a mending looked only at the beats that were sent. 27 Dec, what a second stranger found in the first build of this: see each test's own line.
No provider, player, video or real state."""
import copy, json, shutil, sys, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters"), str(HOME / "tests")]
import test_batch as T, test_keeping as TK, test_look_stops as TL, test_route as TR, test_shots as TS
from test_batch import batch, machine
import batch_cause as W, batch_jobs as J, batch_judge as V, batch_ledger as L, batch_play as P, core, shots as S

FAULT = "Picture fault at 3 s: the crate hides the log"
CHILD = "Never allowed, a character who looks under 18: a boy of about ten at 3 s"
ON = dict(route=True, short_check=True, remark_ledger=True)
OFF = dict(route=True, short_check=True)
SAME1, SAME2 = (copy.deepcopy(b) for b in TS.SHOTS["beats"])
NEW1 = dict(SAME1, do=[dict(s, at=[2.5, 0, 0]) if s.get("who") == "crate" else s for s in SAME1["do"]])  # the crate stands further right
NEW2 = dict(SAME2, do=[dict(s, pose="hold") if s.get("pose") else s for s in SAME2["do"]])  # he holds the log up where he was startled
BAD2 = dict(SAME2, do=[dict(s, pose="fly") if s.get("pose") else s for s in SAME2["do"]])  # a pose the stage does not have: it cannot be played
CRATE = {"crate": {"blocks": [{"shape": "box", "color": "#335577", "size": [1.2, .8, .9], "at": [0, .4, 0]}, {"text": "LOGS", "size": [1, .4], "at": [0, .4, .46]}]}}
SAID = dict(n=1, remark="the crate", answer="he holds the log up above it", beats=[2])
BARE = dict(beats=[NEW2, NEW1], answered=[SAID])  # beat 1 changes and no answer says what for


class Writer(TR.Says):
    """A shot writer whose answers are given: every first list, mending, look, reason and repair takes the next one of its list. An empty list is the usual stand-in."""

    def __init__(self, rounds, **answers):
        super().__init__(rounds); self.script = {k.replace("_", " "): list(v) for k, v in answers.items()}

    def run(self, role, film, prompt, **how):
        key = role[6:].replace(" again", "") or "first"
        if role == "shots check" or role.startswith("shots") and self.script.get(key):
            self.prompts.append((role, prompt)); self.calls.append(role); got = dict(done=True) if role == "shots check" else self.script[key].pop(0)
            return (got if isinstance(got, str) else json.dumps(got)), "session-2"
        return super().run(role, film, prompt, **how)

    def said(self, role):
        return [p for r, p in self.prompts if r == role]


class Played(unittest.TestCase):
    setUp, timed, ready, go = TS.PlayedTest.setUp, TS.PlayedTest.timed, TS.PlayedTest.ready, TR.Loop.go

    def rows(self, b, film):
        path = b.folder(film) / L.FILE
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []

    def list_of(self, b, film):
        return core.read(b.folder(film) / "desk/shots.json")

    def report(self, b):
        return (b.root / "films/report.md").read_text(encoding="utf-8")

    def again(self, b):
        shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)


class Ledger(Played):
    def test_a_mending_leaves_one_row_with_its_remarks_their_answers_and_what_really_changed(self):
        stand = Writer([[FAULT], []], redo=[dict(beats=[NEW2, SAME1], answered=[SAID])]); film, b = self.go(stand, **ON); rows = self.rows(b, film)
        self.assertEqual(len(rows), 1); row = rows[0]
        self.assertEqual((row["turn"], row["role"], row["after_viewing"], row["version"], row["laid"]), (1, "shots redo", 1, 0, True))
        self.assertEqual((row["sent"], row["changed"], row["changed_things"], row["no_reason"], row["asked_why"]), ([2, 1], [2], [], [], False), "what was sent the same is not a change, and nobody is asked about it")
        self.assertEqual(row["list"], L.mark(TS.SHOTS), "the mark of the list the answer was made for"); self.assertEqual(row["list_now"], L.mark(self.list_of(b, film))); self.assertNotEqual(row["list"], row["list_now"])
        self.assertEqual([(r["n"], r["beats"], r["answer"]) for r in row["remarks"]], [(1, [2], SAID["answer"])]); self.assertIn("the crate hides the log", row["remarks"][0]["words"])
        self.assertEqual(row["touched"], {"2": "its own steps or camera changed"})
        self.assertEqual([(r["turn"], r["laid"], r["changed"], r["thrown"], r["beats"]) for r in film["ledger"]], [(1, True, True, False, [2])]); self.assertEqual((film["redo"], len(film["seen"])), (1, 2)); self.assertNotIn("laying", film)
        self.assertEqual(stand.calls.count("shots reason"), 0); self.assertIn('"follows": 4', stand.said("shots redo")[0], "the writer is asked to name its beats")
        self.assertRegex(self.report(b), r"- ig-01: 1 mending changed its shot list: 1\) after viewing 1, beat 2, for: .*the crate hides the log.* \(drawn and watched after it\)\.\n")
        self.assertIn("You changed beat 1, 2, because", stand.said("shots check")[0], "the check after it looks at every beat that was sent, as without the ledger")

    def test_without_the_switches_there_is_no_ledger_no_new_word_and_no_new_turn(self):
        stand = Writer([[FAULT], []], redo=[BARE]); film, b = self.go(stand, **OFF)
        self.assertEqual(self.rows(b, film), []); self.assertFalse({"ledger", "laying"} & set(film)); self.assertEqual((stand.calls.count("shots reason"), film["redo"]), (0, 1))
        self.assertNotIn("follows", stand.said("shots redo")[0]); self.assertNotIn("ALSO DRAWN", stand.said("shots check")[0]); self.assertNotIn("mending turn of the shot writer", self.report(b))
        self.assertEqual(self.list_of(b, film)["beats"], [NEW1, NEW2])

    def test_a_changed_beat_nobody_gave_a_reason_for_is_asked_about_once_and_never_refused(self):
        why = dict(follows=2, beats=[1])
        for tag, reason, beats, bare, how in (("it names the reason", dict(answered=[why]), [NEW1, NEW2], [], "answered"), ("the beat changed by accident and the writer takes it back", dict(back=[1]), [SAME1, NEW2], [], "answered"),
                                              ("it names none: the whole answer stays in and the report says so", dict(answered=[]), [NEW1, NEW2], [1], "answered"),
                                              ("it gives no usable answer: the whole answer stays in", "I would rather not say", [NEW1, NEW2], [1], "no usable answer")):
            stand = Writer([[FAULT], []], redo=[BARE], reason=[reason, reason]); film, b = self.go(stand, **ON); rows = self.rows(b, film); row = rows[0]; asked = stand.said("shots reason")[0]
            self.assertEqual((len([c for c in stand.calls if c == "shots reason"]), len(rows)), (1, 1), tag); self.assertIn("it changes beat 1, and", asked, "only the beat without a reason is asked about")
            self.assertEqual(self.list_of(b, film)["beats"], beats, tag); self.assertEqual((row["asked_why"], row["no_reason"], row["laid"], row["reason"], film["redo"]), (True, bare, True, how, 1), tag)
            self.assertEqual((row["changed"], film["ledger"][0]["beats"], row["corrected"]), ([b_["n"] for b_ in (NEW1, NEW2) if b_ in beats], row["changed"], ["1"] if "back" in str(reason) else []), tag)
            self.assertEqual("Changed with no reason given: 1." in self.report(b), bool(bare), tag)
            if isinstance(reason, str): self.assertIn("gave no usable answer", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))
            if "answered" in (reason if isinstance(reason, dict) else {}) and not bare: self.assertEqual([a for a in row["answers"] if a.get("follows")][0]["beats"], [1])
            self.again(b)

    def test_the_question_says_that_the_change_stays_and_never_nudges_a_writer_to_undo_a_better_shot(self):
        """27 Dec 2026: the first wording offered "name the reason, or take the change back" as two equal ways out. Lighter must never mean flatter."""
        stand = Writer([[FAULT], []], redo=[BARE], reason=[dict(answered=[dict(n=1, beats=[1])])]); film, b = self.go(stand, **ON); asked = stand.said("shots reason")[0]
        for part in ("Your answer is in the film as you sent it, and it stays.", "A change you made on purpose because it makes the film better is reason enough", "Only something that changed by accident", "Never take back a change you meant.", '{"n": the number of the remark'):
            self.assertIn(part, asked)
        self.assertNotIn("or take the change back", asked); self.assertNotIn("own look", asked, "a usual mending has no look of its own")
        self.assertLess(asked.index("Say what each was for"), asked.index('"back"'), "the reason comes first, taking back last"); self.assertIn("Whatever you change stays in.", stand.said("shots redo")[0]); self.again(b)
        look = dict(beats=[NEW2, NEW1], answered=[SAID]); stand = Writer([[FAULT], []], one_look=[look], reason=[dict(answered=[dict(n="own look", beats=[1])])]); film, b = self.go(stand, one_look=True, **ON)
        self.assertIn('What you changed for your own look as its director gets {"n": "own look"', stand.said("shots reason")[0]); self.assertEqual(self.rows(b, film)[0]["no_reason"], []); self.again(b)
        stand = Writer([[FAULT], []], redo=[dict(beats=[NEW2, NEW1], answered=[dict(SAID, n=None)])], reason=[dict(answered=[])]); film, b = self.go(stand, short_check=True, remark_ledger=True)
        self.assertIn('{"remark": "which remark, in a few words"', stand.said("shots reason")[0], "remarks without numbers are not asked for by number")

    def test_a_changed_thing_needs_a_reason_like_a_beat(self):
        stand = Writer([[FAULT], []], redo=[dict(things=CRATE, answered=[dict(n=1, answer="a blue crate")])], reason=[dict(answered=[dict(n=1, things=["crate"])])]); film, b = self.go(stand, **ON); row = self.rows(b, film)[0]
        self.assertIn("the thing crate", stand.said("shots reason")[0]); self.assertEqual((row["changed"], row["changed_things"], row["no_reason"], row["remarks"][0]["things"]), ([], ["crate"], [], ["crate"]))
        self.assertIn("no beat and the thing crate", self.report(b))

    def test_nothing_is_asked_back_when_a_remark_breaks_the_film_or_the_brand(self):
        stand = Writer([[CHILD], []], redo=[dict(beats=[NEW2, NEW1], answered=[dict(n=1, answer="he is a grown man now")])]); film, b = self.go(stand, **ON); row = self.rows(b, film)[0]
        self.assertEqual(stand.calls.count("shots reason"), 0); self.assertEqual((row["asked_why"], row["no_reason"], row["changed"], row["laid"]), (False, [1, 2], [1, 2], True)); self.assertEqual(self.list_of(b, film)["beats"], [NEW1, NEW2])

    def test_the_one_look_is_a_turn_like_any_other_and_its_own_changes_are_a_reason(self):
        look = dict(beats=[NEW2, NEW1], answered=[SAID, dict(n="own look", answer="the crate out of his way", beats=[1])])
        stand = Writer([[FAULT], []], one_look=[look]); film, b = self.go(stand, one_look=True, **ON); row = self.rows(b, film)[0]
        self.assertEqual((row["role"], row["changed"], row["no_reason"], row["asked_why"], film["redo"], film["looked"], len(film["seen"])), ("shots one look", [1, 2], [], False, 1, True, 2))
        self.assertEqual([a["own"] for a in row["answers"] if a.get("own")], ["own look"]); self.assertIn('"n": "own look"', stand.said("shots one look")[0]); self.assertEqual(stand.calls.count("shots redo"), 0)
        self.again(b)
        stand = Writer([[], []], one_look=[dict(beats=[NEW1], answered=[dict(n="own look", answer="the crate out of his way", beats=[1])])]); film, b = self.go(stand, one_look=True, **ON)
        self.assertEqual((film["redo"], len(film["seen"]), film["ledger"][0]["why"]), (0, 2, ["its writer's own look at the first drawing"]), "a look that had no remark to mend is no mending, with the ledger as without")

    def test_the_report_says_what_really_happened_and_an_answer_that_changed_nothing_is_no_mending(self):
        """27 Dec 2026: the whole list sent back as it was stood in the report as "mended and drawn anew 1 time"."""
        stand = Writer([[FAULT], []], redo=[dict(copy.deepcopy(TS.SHOTS), answered=[dict(n=1, answer="it is right as it is")])]); film, b = self.go(stand, **ON); row = self.rows(b, film)[0]
        self.assertEqual((row["laid"], row["changed"], film["ledger"][0]["changed"], film["redo"], len(film["seen"])), (True, [], False, 1, 2), "counted, drawn and watched as ever: only the words are true now")
        self.assertIn("- ig-01: 0 mendings changed its shot list. 1 answer sent the list again and changed nothing.\n", self.report(b))

    def test_beats_that_changed_while_the_list_was_corrected_are_looked_at_as_well(self):
        """The mending cannot be played, and the correction that makes it play changes another beat too: the check after it must see that beat."""
        stand = Writer([[FAULT], []], redo=[dict(beats=[BAD2], answered=[SAID])], repair=[dict(beats=[NEW2, NEW1])]); film, b = self.go(stand, **ON); row = self.rows(b, film)[0]
        self.assertEqual((row["sent"], row["changed"], row["changed_while_corrected"], row["no_reason"], row["asked_why"]), ([2], [1, 2], [1], [], False), "a correction is no change the writer owes a reason for")
        self.assertIn("You changed beat 1, 2, because", stand.said("shots check")[0])


class Thrown(Played):
    """Silent path one: three corrections fail and the list that already played is put back."""

    def test_a_mending_that_could_not_be_played_is_not_counted_and_not_called_redrawn(self):
        bad = dict(beats=[BAD2], answered=[SAID]); stand = Writer([[FAULT], []], redo=[bad, dict(beats=[NEW2], answered=[SAID])], repair=[bad, bad, bad]); film, b = self.go(stand, **ON); rows = self.rows(b, film)
        self.assertEqual([c for c in stand.calls if c in ("shots redo", "shots repair", "shots check")], ["shots redo", "shots repair", "shots repair", "shots repair", "shots redo", "shots check"], "its remarks go to the writer once more, and only the mending that holds is checked")
        self.assertEqual((film["redo"], len(film["seen"])), (1, 2), "one mending was made and one new drawing watched: the list that was put back is neither")
        self.assertEqual([x["how"] for x in film["tried"]], ["redrawn (beat 2)"]); self.assertEqual([x["what"].split(".")[0] for x in film["trail"]], [L.NOT_USED, "redrawn, beat 2"])
        self.assertEqual([(r["laid"], bool(r.get("not_played")), r["changed"]) for r in rows], [(False, True, []), (True, False, [2])]); self.assertEqual(rows[0]["list"], rows[0]["list_now"])
        self.assertIn("so none of it was used", stand.said("shots redo")[1], "the writer is told that its answer was not used"); self.assertNotIn("none of it was used", stand.said("shots redo")[0])
        self.assertIn("could not be played after three corrections and was not used", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))
        self.assertIn("1 mending changed its shot list", self.report(b)); self.assertIn(" 1 was written and thrown away, because the player could not play it.", self.report(b))

    def test_without_the_route_it_is_the_same(self):
        bad = dict(beats=[BAD2], answered=[SAID]); stand = Writer([[FAULT], []], redo=[bad, dict(beats=[NEW2], answered=[dict(SAID, n=None)])], repair=[bad, bad, bad]); film, b = self.go(stand, short_check=True, remark_ledger=True); rows = self.rows(b, film)
        self.assertEqual((stand.calls.count("shots redo"), stand.calls.count("shots check"), film["redo"], len(film["seen"])), (2, 1, 1, 2)); self.assertEqual([(r["laid"], r["changed"]) for r in rows], [(False, []), (True, [2])])
        self.assertEqual([r["words"] for r in rows[1]["remarks"]], [FAULT], "remarks without numbers are read in their order"); self.assertEqual(self.list_of(b, film)["beats"], [SAME1, NEW2])

    def test_a_second_one_uses_up_a_mending_so_that_nothing_goes_round_for_ever(self):
        bad = dict(beats=[BAD2], answered=[SAID]); stand = Writer([[FAULT], []], redo=[bad] * 4, repair=[bad] * 12); film, b = self.go(stand, **ON)
        self.assertEqual((stand.calls.count("shots redo"), stand.calls.count("shots check"), film["redo"], len(film["seen"])), (2, 0, 1, 1), "asked twice, never drawn or watched for it, and the film goes out as it was watched")
        self.assertNotIn("redrawn", json.dumps([film.get("tried"), film.get("trail")])); self.assertEqual(self.list_of(b, film)["beats"], [SAME1, SAME2])
        self.assertFalse({"redone", "redone_for", "redone_things", "unwatched"} & set(film), "nothing on the record says that a beat was changed or waits to be watched")
        self.assertIn("0 mendings changed its shot list. 2 were written and thrown away", self.report(b)); self.assertEqual([x["what"] for x in film["trail"]][:2], [L.NOT_USED] * 2, "the trail of the remark says what was tried, both times")

    def test_a_look_that_could_not_be_played_is_followed_by_the_usual_mending(self):
        bad = dict(beats=[BAD2], answered=[SAID]); stand = Writer([[FAULT], []], one_look=[bad], repair=[bad, bad, bad], redo=[dict(beats=[NEW2], answered=[SAID])]); film, b = self.go(stand, one_look=True, **ON)
        self.assertEqual((stand.calls.count("shots one look"), stand.calls.count("shots redo"), film["redo"], film["looked"], len(film["seen"])), (1, 1, 1, True, 2))
        self.assertEqual([x["how"] for x in film["tried"]], ["redrawn (beat 2)"]); self.assertEqual([(r["role"], r["laid"]) for r in self.rows(b, film)], [("shots one look", False), ("shots redo", True)])
        self.assertEqual(film["trail"][0]["what"], L.NOT_USED, "it never reads as a look that left every beat as it was: the writer did change something, the player could not play it")
        self.assertNotIn("answerer", stand.calls[:stand.calls.index("shots redo")], "so nobody weighs remarks the writer is said to have left")


class Mender(TL.Plan):
    """The stand-in of test_look_stops with a shot writer whose mendings are given, one after another; the last one is sent for every later mending."""

    def __init__(self, answers=None, reason=None, repair=None, **k):
        super().__init__(**k); self.answers = list(answers or [dict(beats=[NEW2], answered=[SAID])]); self.reason = reason or dict(answered=[dict(follows=2, beats=[1])]); self.repair = repair

    def run(self, role, film, prompt, **how):
        if role not in ("shots redo", "shots reason") and not (role == "shots repair" and self.repair): return super().run(role, film, prompt, **how)
        self.tick(role); self.got.append((role, prompt)); self.calls.append(role)
        return json.dumps(self.repair if role == "shots repair" else self.reason if role == "shots reason" else self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]), "s"


class Stopped(unittest.TestCase):
    """Silent path two: the list is written, and the batch dies or pauses before the round's record is."""
    setUp = T.BatchTest.setUp
    ready, timed, sit, since = TS.PlayedTest.ready, TS.PlayedTest.timed, TL.Stops.sit, TL.Stops.since

    def disk(self, st):
        return json.loads(st.state.read_text(encoding="utf-8"))["films"]["ig-01"]

    def cut(self, how, build=ON):
        """A film with a fault for the shot writer and a line gone too soon. The batch stops inside the cheap cure, right after the mending was laid in."""
        machine(self); self.timed(); n = []; real = W.mend; st = Mender(views=[{"fault", "soon"}, set()])
        def mend(*a):
            n.append(1)
            if len(n) == 1:
                if how == "kill": st.snap = st.state.read_bytes()
                raise J.Limit(f"stand-in for a {how} inside the cheap cures", "plan")
            return real(*a)
        with patch.object(W, "mend", mend):
            b, out = self.sit(st, build); disk = self.disk(st); k = len(st.calls); b, out = self.sit(st, build, again=True)
        return st, b, out, disk, k

    def test_a_kill_after_the_list_was_written_never_sends_the_same_remarks_again(self):
        st, b, out, disk, k = self.cut("kill"); film = b.mine[0]
        self.assertEqual((disk["redo"], disk.get("unwatched"), [r["laid"] for r in disk["ledger"]]), (1, True, [True]), "the record on the disk knows the mending the moment the list is written")
        self.assertEqual((out["made"], st.calls.count("shots redo"), film["redo"]), (1, 1, 1), "started again, the remarks are not sent a second time and the mending is counted once")
        self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], "the mended list is checked, drawn and watched")
        self.assertIn((b.folder(film) / "desk/shots.json").read_text(encoding="utf-8"), [x for _, x in st.rendered], "the list on the desk is one that was drawn"); self.assertEqual(self.out[-1], "video-1.mp4")
        self.assertEqual(len((b.folder(film) / L.FILE).read_text(encoding="utf-8").splitlines()), 1)

    def test_a_limit_inside_the_cheap_cures_never_loses_a_mending_of_any_film(self):
        st, b, out, disk, k = self.cut("limit"); film = b.mine[0]
        self.assertEqual((out["made"], st.calls.count("shots redo"), film["redo"]), (1, 1, 1)); self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], "the mended list is checked, drawn and watched")
        self.assertIn((b.folder(film) / "desk/shots.json").read_text(encoding="utf-8"), [x for _, x in st.rendered]); self.assertEqual(self.out[-1], "video-1.mp4")

    def test_a_kill_between_the_list_and_the_record_is_found_out_when_the_film_is_taken_up_again(self):
        """27 Dec 2026: what was left of silent path two. The batch dies after shots.json is written and before the record: the mending is in the film
        and stands in no row and no count, and the same remarks were sent again."""
        machine(self); self.timed(); st = Mender(views=[{"fault"}, set()]); real = P.Player.take; hit = []
        def take(player, data):
            got = real(player, data)
            if player.film.get("laying") and not hit: hit.append(1); st.snap = st.state.read_bytes(); raise J.Limit("stand-in for a kill right after the list was written", "plan")
            return got
        with patch.object(P.Player, "take", take):
            b, out = self.sit(st, ON); disk = self.disk(st); k = len(st.calls); desk = core.read(b.folder(b.mine[0]) / "desk/shots.json"); b, out = self.sit(st, ON, again=True)
        film = b.mine[0]; rows = [json.loads(x) for x in (b.folder(film) / L.FILE).read_text(encoding="utf-8").splitlines()]
        self.assertEqual((disk["redo"], disk.get("ledger"), disk["laying"]["list"], desk["beats"][1]), (0, None, L.mark(TS.SHOTS), NEW2), "on the disk: the mended list, and a record that only knows a mending was about to be laid in")
        self.assertEqual((out["made"], st.calls.count("shots redo"), film["redo"]), (1, 1, 1), "the remarks are not sent a second time, and the mending is counted once")
        self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"]); self.assertIn("You changed beat 2, because", [p for r, p in st.got if r == "shots check"][-1]); self.assertEqual(self.out[-1], "video-1.mp4")
        self.assertEqual([(r["laid"], r["changed"], r["beats"], r.get("recovered")) for r in film["ledger"]], [(True, True, [2], True)]); self.assertEqual([(r["turn"], r["recovered"], r["list"]) for r in rows], [(1, True, L.mark(TS.SHOTS))]); self.assertNotIn("laying", film)

    def test_a_stop_while_the_list_is_being_corrected_loses_no_paid_answer(self):
        """The mending cannot be played as sent, and the batch pauses or dies in its first correction. The list on the desk is still the old one. The writer's
        answer lies on the record, so it is laid in when the film is taken up again: the same remarks are not sent, and paid for, a second time."""
        for how in ("limit", "kill"):
            machine(self); self.timed(); st = Mender(answers=[dict(beats=[BAD2], answered=[SAID])], repair=dict(beats=[NEW2]), views=[{"fault"}, set()], stop=(("shots repair", 1), how))
            b, out = self.sit(st, ON); disk = self.disk(st); k = len(st.calls); b, out = self.sit(st, ON, again=True); film = b.mine[0]
            self.assertEqual((disk["redo"], disk["laying"]["data"], disk["laying"]["list"], disk.get("ledger")), (0, dict(beats=[BAD2]), L.mark(TS.SHOTS), None), how)
            self.assertEqual((out["made"], st.calls.count("shots redo"), film["redo"], "laying" in film), (1, 1, 1, False), f"{how}: asked once, counted once")
            self.assertEqual(self.since(st, k)[:3], ["shots repair", "shots check", "viewer"], f"{how}: corrected, checked, drawn and watched"); self.assertEqual(core.read(b.folder(film) / "desk/shots.json")["beats"], [SAME1, NEW2], how)
            self.assertEqual([(r["laid"], r["changed"], r["beats"], r.get("recovered")) for r in film["ledger"]], [(True, True, [2], None)], how); self.assertEqual(self.out[-1], "video-1.mp4", how)
            shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)

    def test_a_stop_while_the_writer_is_asked_what_a_change_was_for_costs_nothing(self):
        """27 Dec 2026: the question came before the answer was laid in, so a limit or a kill inside it lost the paid mending, or the paid look."""
        for how, role, build in (("limit", "shots redo", ON), ("kill", "shots redo", ON), ("limit", "shots one look", dict(ON, one_look=True))):
            machine(self); self.timed(); st = Mender(answers=[BARE], views=[{"fault"}, set()], look="change", stop=(("shots reason", 1), how))
            real = TL.Plan.run
            def run(self_, role_, film, prompt, **more):  # the look of this film is the same unnamed change
                if role_ != "shots one look": return real(self_, role_, film, prompt, **more)
                self_.tick(role_); self_.got.append((role_, prompt)); self_.calls.append(role_); return json.dumps(BARE), "s"
            with patch.object(TL.Plan, "run", run):
                b, out = self.sit(st, build); disk = self.disk(st); k = len(st.calls); b, out = self.sit(st, build, again=True)
            film = b.mine[0]; tag = f"{how} in the question after {role}"
            self.assertEqual((disk["redo"], disk.get("unwatched"), [(r["role"], r["laid"], r["beats"]) for r in disk["ledger"]], "laying" in disk), (1, True, [(role, True, [1, 2])], False), tag)
            self.assertEqual((out["made"], st.calls.count(role), st.roles.get("shots reason"), film["redo"]), (1, 1, 1, 1), f"{tag}: the paid turn is in the film and is not paid again, and the question is not asked a second time")
            self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], tag); self.assertEqual(self.out[-1], "video-1.mp4", tag); self.assertEqual(film["ledger"][0]["no_reason"], [1], tag)
            if how == "limit": self.assertEqual(json.loads((b.folder(film) / L.FILE).read_text(encoding="utf-8").splitlines()[0])["reason"], "the batch stopped while the writer was asked")
            shutil.rmtree(self.home / "runs/t1/batch"); shutil.rmtree(b.stages)

    def test_a_kill_right_after_a_mending_turn_that_changed_nothing_goes_on_as_if_nothing_had_stopped(self):
        """27 Dec 2026: started again, the answerer was asked once more about the same viewing and the writer got the remark a second time with no viewing between."""
        machine(self); self.timed(); st = Mender(answers=[dict(beats=[NEW2], answered=[SAID]), dict(answered=[dict(n=1, answer="it is right as it is")])], views=[{"fault"}, {"fault"}, set()], answerer=[[1], [1], [1]]); real = L.write; n = []
        def write(B, film, row, again=False):
            n.append(1)
            if len(n) == 2: st.snap = st.state.read_bytes(); raise J.Limit("stand-in for a kill right after the record of a mending turn, before its row is in the file", "plan")
            real(B, film, row, again)
        with patch.object(L, "write", write):
            b, out = self.sit(st, ON); disk = self.disk(st); k = len(st.calls); b, out = self.sit(st, ON, again=True)
        film = b.mine[0]
        self.assertEqual((disk["redo"], disk.get("unwatched"), [(r["laid"], r["changed"]) for r in disk["ledger"]]), (2, True, [(True, True), (False, False)]))
        self.assertEqual(self.since(st, k)[:2], ["shots check", "viewer"], "as without a stop: the film is drawn and watched before anybody is asked again"); self.assertEqual((out["made"], st.calls.count("shots redo")), (1, 2))
        rows = [json.loads(x) for x in (b.folder(film) / L.FILE).read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["turn"], r.get("from_the_record")) for r in rows], [(1, None), (2, True)], "the row that never reached the file is written from the record when the film is taken up again")


LONG = [dict(n=i, say="A line of words", show=f"picture {i}", feel="plain", start_s=2.0 * (i - 1), end_s=2.0 * i, say_at=2.0 * (i - 1) + .1) for i in range(1, 13)]  # twelve beats of two seconds
FIRST = dict(TS.SHOTS, beats=[SAME1] + [dict(n=i, cam=[dict(t=0, see=["bob"])], do=[dict(t=.2, who="bob", pose="hold" if i % 2 else "rest")]) for i in range(2, 13)])
POSE = lambda i: dict(n=i, cam=[dict(t=0, see=["bob"])], do=[dict(t=.2, who="bob", pose="startle")])


class Touched(Played):
    def test_the_check_after_a_mending_also_looks_at_the_beats_code_finds_touched(self):
        for on, beats in ((True, [1, 2]), (False, [1])):
            stand = Writer([[FAULT], []], redo=[dict(beats=[NEW1], answered=[dict(SAID, beats=[1])])]); film, b = self.go(stand, touched_beats=on, **OFF); check = stand.said("shots check")[0]
            self.assertEqual(core.read(b.folder(film) / "looks/v1-narrow/look.json")["beats"], beats, on); self.assertIn("You changed beat 1,", check)
            self.assertEqual("ALSO DRAWN, found by code: beat 2. You did not send it, but your changes reach it: beat 2: it follows beat 1, which changed." in check, on)
            self.again(b)

    def test_a_changed_thing_brings_every_beat_it_stands_in_and_never_fewer_beats_than_before(self):
        for on in (True, False):
            stand = Writer([[FAULT], []], redo=[dict(things=CRATE, answered=[dict(SAID, beats=[], things=["crate"])])]); film, b = self.go(stand, touched_beats=on, **OFF); check = stand.said("shots check")[0]
            self.assertEqual(core.read(b.folder(film) / "looks/v1-narrow/look.json")["beats"], [1, 2], "no beat was sent: the whole film is looked at, as ever")
            self.assertEqual("beat 1: it uses crate, which changed; beat 2: crate, which changed, stands in it." in check, on)
            self.again(b)

    def test_nothing_is_added_and_no_film_is_lost_when_the_watched_list_cannot_be_read(self):
        stand = Writer([[FAULT], []], redo=[dict(beats=[NEW1], answered=[SAID])])
        with patch.object(L, "touched", lambda *a: 1 / 0): film, b = self.go(stand, touched_beats=True, **OFF)
        self.assertEqual(core.read(b.folder(film) / "looks/v1-narrow/look.json")["beats"], [1]); self.assertIn("could not be worked out", (b.dir / "faults.jsonl").read_text(encoding="utf-8"))

    def long(self, stand, **build):
        """A film of twelve beats, and every set of frames the check asks to be drawn, cut to as many as it really draws."""
        TS.machine(self); TK.voiced(self); drawn = []
        def draw(folder, key, wanted, out, platform, most=36, **how): drawn.append(sorted({int(f) for f in wanted})[:most]); return ["look-1.jpg"]
        self.enterContext(patch.object(batch.F, "draw", draw)); self.enterContext(patch.object(batch.F, "timed", lambda b, takes: [dict(x) for x in LONG]))
        self.enterContext(patch.object(V, "watched", lambda self_, film, video, *a, **k: ((stand.rounds.pop(0) if stand.rounds else []), "a man and a log", True)))
        path = self.home / "runs/t1/batch.json"; core.write_json(path, dict(core.read(path), build=build), replace=True)
        b = batch.Batch("t1", lanes=1, jobs=stand, only=["ig-01"]); stand.films = lambda: b.mine; self.ready(b); self.assertEqual(b.go()["made"], 1); film = b.s["films"]["ig-01"]
        return film, b, drawn[-1], core.read(b.folder(film) / "looks/v1-narrow/look.json")["beats"]

    def test_in_a_long_film_no_beat_the_check_names_is_left_without_a_picture(self):
        """27 Dec 2026: the check draws 36 pictures and took the first ones in time. With the touched beats added, the beats the writer had changed near the
        end of a film lost their pictures, while the prompt said they were drawn. A film of two beats could never show it."""
        redo = dict(beats=[POSE(2), POSE(11)], things=CRATE, answered=[dict(SAID, beats=[2, 11], things=["crate"])]); span = lambda n: range((n - 1) * 60, n * 60)
        film, b, kept, beats = self.long(Writer([[FAULT], []], first=[FIRST], redo=[redo]), touched_beats=True, **OFF)
        self.assertEqual(beats, list(range(1, 13)), "the crate changed and stands in every beat"); self.assertLessEqual(len(kept), 36)
        self.assertEqual([n for n in beats if not any(f in span(n) for f in kept)], [], "every beat the check names has a picture")
        self.assertGreaterEqual(min(sum(f in span(n) for f in kept) for n in (2, 11)), 4, "the beats that were sent keep their pictures first"); self.again(b)
        film, b, kept, beats = self.long(Writer([[FAULT], []], first=[FIRST], redo=[redo]), **OFF)
        self.assertEqual(beats, [2, 11]); self.assertTrue(all(any(f in span(n) for f in kept) for n in (2, 11)), "without the switch this check is small and whole, and is drawn as ever"); self.again(b)
        wide = dict(beats=[POSE(n) for n in range(2, 13)], answered=[dict(SAID, beats=list(range(2, 13)))]); film, b, kept, beats = self.long(Writer([[FAULT], []], first=[FIRST], redo=[wide]), **OFF)
        self.assertEqual(beats, list(range(2, 13))); self.assertLessEqual(len(kept), 36)
        self.assertEqual([n for n in beats if not any(f in span(n) for f in kept)], [], "27 Dec 2026, for every film whatever its switches: a mending of many beats leaves none of them without a picture")

    def test_which_pictures_are_drawn_when_the_check_wants_more_than_it_draws(self):
        spans = {n: ((n - 1) * 90, n * 90 - 1) for n in range(1, 22)}; at = lambda f: f // 90 + 1; part = lambda n, k: round(spans[n][0] + (spans[n][1] - spans[n][0]) * k)
        want = lambda beats: sorted({part(n, k) for n in beats for k in (.02, .1, .3, .5, .7, .95)}); way = lambda **build: NS(B=NS(build=build))
        beats, sent = [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 15, 16, 17, 19, 21], [2, 7, 8, 9, 15]; frames = want(beats); self.assertEqual(len(frames), 96)
        got, most = L.pictures(way(touched_beats=True), frames, spans, beats, set(sent)); count = lambda n: sum(at(f) == n for f in got)
        self.assertEqual((len(got), most, sorted({at(f) for f in got})), (36, 36, beats), "36 pictures, and every beat has one"); self.assertTrue(set(got) <= set(frames))
        self.assertEqual(([count(n) for n in sent], [count(n) for n in beats if n not in sent]), ([5] * 5, [1] * 11), "the beats that were sent share what room is left, evenly"); self.assertTrue(all({part(n, .5), part(n, .95)} <= set(got) for n in sent), "each with its middle and its end")
        self.assertEqual(sorted({at(f) for f in sorted(frames)[:36]}), [1, 2, 3, 4, 6, 7], "what the first 36 in time show: nothing after beat 7")
        self.assertEqual(L.pictures(way(), frames, spans, beats, set(sent)), (got, 36), "the same for a film with no switch at all")
        few = want([2, 7]); self.assertEqual(L.pictures(way(touched_beats=True), few, spans, [2, 7], {2, 7}), (few, 36), "a check that fits is drawn as it is")
        wide = {n: ((n - 1) * 30, n * 30 - 1) for n in range(1, 41)}; all_ = sorted({round(a + (z - a) * k) for a, z in wide.values() for k in (.1, .5, .95)})
        got, most = L.pictures(way(touched_beats=True), all_, wide, list(wide), {3}); self.assertEqual((len(got), most, len({f // 30 for f in got})), (40, 40, 40), "more than 36 beats: a sheet more, never a beat without a picture")
        many = {n: ((n - 1) * 90, n * 90 - 1) for n in range(1, 25)}; got, most = L.pictures(way(), sorted({round(a + (z - a) * k) for a, z in many.values() for k in (.1, .5, .95)}), many, list(many), set(many)); two = [n for n in many if sum(at(f) == n for f in got) > 1]
        self.assertEqual((len(got), most, len(two), two[0], two[-1]), (36, 36, 12, 1, 24), "24 changed beats: a second picture for every other one from the first to the last, never for the first ones only")
        self.assertEqual((L.thin(range(10), 3), L.thin(range(10), 1), L.thin(range(10), 0), L.thin(range(3), 5)), ([0, 4, 9], [5], [], [0, 1, 2]))


class Parts(unittest.TestCase):
    """The pieces by themselves, without a batch."""

    def test_a_second_set_of_ideas_never_takes_the_rows_of_the_first(self):
        """`tries` begins anew when a film gets more ideas and stands still when its idea is swapped; `idea_no` counts on."""
        old, new = dict(idea=1, turn=1), dict(idea=5, turn=1)
        self.assertEqual(L.mine(dict(tries=1, idea_no=5, ledger=[old, new])), [new]); self.assertEqual(L.mine(dict(tries=1, ledger=[old, new])), [old])
    OLD = dict(bed="warm", things={"bob": {"is": "worker"}, "ann": {"is": "worker"}, "quilt": {"blocks": [{"shape": "box", "color": "#FFFFFF", "size": 1, "at": [0, 0, 0]}]}},
               beats=[dict(n=1, cam=[dict(t=0, see=["bob"])], do=[dict(t=0, who="bob", at=[0, 0, 0]), dict(t=0, who="ann", at=[3, 0, 0])]), dict(n=2, do=[dict(t=0, who="bob", go=[1, 0, 0], gait="walk")]),
                      dict(n=3, cam=[dict(t=0, see=["ann.face"])], do=[dict(t=0, who="ann", pose="hold")]), dict(n=4, cam=[dict(t=0, see=["quilt"])], do=[dict(t=0, who="quilt", at={"by": "ann", "off": [1, 0, 0]})]),
                      dict(n=5, cam=[dict(t=0, see=["bob"])], do=[dict(t=0, who="bob", pose="rest")]), dict(n=6, cam=[dict(t=0, see=["ann"])], do=[dict(t=0, who="ann", face="bob")])])

    def change(self, n=None, **new):
        got = copy.deepcopy(self.OLD)
        if n: got["beats"][n - 1].update(new)
        return got

    def test_what_differs_is_found_by_comparing_and_never_by_what_was_sent(self):
        new = self.change(2, do=[dict(t=0, who="bob", go=[2, 0, 0], gait="walk")]); new["things"]["quilt"] = None; new = S.merged(self.OLD, dict(new, beats=new["beats"] + [dict(n=7, do=[])]))
        self.assertEqual(L.differs(self.OLD, new), ([2, 7], ["quilt"])); self.assertEqual(L.differs(self.OLD, S.merged(self.OLD, dict(beats=copy.deepcopy(self.OLD["beats"])))), ([], []))

    def test_a_beat_touches_the_one_after_it_and_the_next_one_that_shows_whom_it_left_otherwise(self):
        got = L.touched(self.OLD, self.change(2, do=[dict(t=0, who="bob", go=[2, 0, 0], gait="walk")]))
        self.assertEqual(got, {2: "its own steps or camera changed", 3: "it follows beat 2, which changed", 5: "it shows bob, left otherwise by beat 2"})
        self.assertEqual(L.touched(self.OLD, self.change(3, do=[dict(t=.5, who="ann", pose="hold")])), {3: "its own steps or camera changed", 4: "it follows beat 3, which changed"}, "the same pose a little later leaves her as before")
        self.assertEqual(L.touched(self.OLD, copy.deepcopy(self.OLD)), {})

    def test_two_steps_whose_times_are_swapped_leave_somebody_otherwise(self):
        """27 Dec 2026: what a beat leaves behind was read without the times of its steps, so the same two steps the other way round counted as the same end."""
        two = lambda a, z: [dict(t=a, who="bob", pose="rest"), dict(t=z, who="bob", pose="hold")]; old = self.change(2, do=two(0, 1))
        self.assertEqual(L.leaves(old["beats"][1]), {"bob": [("pose", "hold")]}); self.assertEqual(L.leaves(dict(do=two(1, 0))), {"bob": [("pose", "rest")]})
        self.assertEqual(L.touched(old, self.change(2, do=two(1, 0))), {2: "its own steps or camera changed", 3: "it follows beat 2, which changed", 5: "it shows bob, left otherwise by beat 2"})
        self.assertEqual(L.touched(old, self.change(2, do=two(0, .5))), {2: "its own steps or camera changed", 3: "it follows beat 2, which changed"}, "the same order at other times ends the same")
        ride = lambda a, z: dict(n=2, do=[dict(t=a, who="log", ride="bob"), dict(t=z, who="log", release="stay")]); self.assertNotEqual(L.leaves(ride(0, 1)), L.leaves(ride(1, 0)), "let go and then taken up is not taken up and then let go")
        frame = lambda n, t: {"word": 40, "end": 59}.get(t, round(t * 30) if isinstance(t, (int, float)) else 0); word = lambda t: dict(n=2, do=[dict(t="word", who="bob", pose="rest"), dict(t=t, who="bob", pose="hold")])
        self.assertEqual((L.leaves(word(1.5), frame), L.leaves(word(1), frame)), ({"bob": [("pose", "hold")]}, {"bob": [("pose", "rest")]}), "with the film's clock, a time in words is held against a time in seconds")

    def test_a_camera_lasts_until_the_next_one(self):
        self.assertEqual(sorted(L.touched(self.OLD, self.change(1, cam=[dict(t=0, see=["bob"], **{"from": "left"})]))), [1, 2, 3], "beat 2 has no camera of its own, so beat 1's runs through it")

    def test_a_thing_belongs_to_the_whole_film(self):
        """27 Dec 2026: a changed thing brought only the beats that name it. A crate three times as big stands in every picture after the beat that placed it."""
        new = self.change(); new["things"]["ann"] = {"is": "worker", "set": {"axe": True}}; got = L.touched(self.OLD, new)
        self.assertEqual(sorted(got), [1, 2, 3, 4, 5, 6]); self.assertEqual((got[1], got[2], got[5]), ("it uses ann, which changed", "ann, which changed, stands in it", "ann, which changed, stands in it"))
        new = self.change(); new["things"]["quilt"] = {"blocks": [{"shape": "box", "color": "#FFFFFF", "size": 3, "at": [0, 0, 0]}]}
        self.assertEqual(L.touched(self.OLD, new), {4: "it uses quilt, which changed", 5: "quilt, which changed, stands in it", 6: "quilt, which changed, stands in it"}, "from the beat that places it, never before")
        new["beats"][4] = dict(new["beats"][4], do=[*new["beats"][4]["do"], dict(t=1, who="quilt", hide=True)]); old = copy.deepcopy(self.OLD); old["beats"][4] = copy.deepcopy(new["beats"][4])
        self.assertEqual(sorted(L.touched(old, new)), [4, 5], "hidden in beat 5, it is in no picture of beat 6")
        self.assertEqual(L.stands(new["beats"])["quilt"], {4, 5}); self.assertEqual(L.stands(self.OLD["beats"]), {"bob": {1, 2, 3, 4, 5, 6}, "ann": {1, 2, 3, 4, 5, 6}, "quilt": {4, 5, 6}})
        self.assertEqual(L.names(self.OLD["beats"][5]), {"ann", "bob"}); self.assertEqual(L.names(dict(do=[dict(who="log", ride=dict(on="bob", at="hands")), dict(who="cat", ride="cart")])), {"log", "bob", "cat", "cart"})

    def test_the_remarks_are_read_as_the_writer_was_shown_them(self):
        tail = "\n\nAlso said, about how the people or the place are drawn:\n- his head\n\nWHAT CARRIES THIS FILM:\n- the moment: the log"
        self.assertEqual(L.remarks("1. first\n2. second" + tail), [(1, "first"), (2, "second")]); self.assertEqual(L.remarks("- first\n- second" + tail), [(1, "first"), (2, "second")])
        self.assertEqual(L.remarks("- (they had no remark to mend)" + tail), []); self.assertEqual(L.remarks(""), [])
        self.assertTrue(L.breaks(L.remarks("1. THIS MUST BE GONE: the film cannot go out with it. " + CHILD))); self.assertFalse(L.breaks(L.remarks("1. " + FAULT)))

    def test_answers_are_read_loosely_and_a_change_is_taken_back_only_on_the_writers_word(self):
        rows = L.entries([dict(n="2", answer=" moved  it ", beats=["3", 4, True, None], things="quilt"), dict(n="own look", beats=5), dict(follows=4, beats=[5]), "a plain line", dict(remark="no number")])
        self.assertEqual([(r["n"], r.get("own"), r.get("follows"), r["beats"], r["things"]) for r in rows], [(2, None, None, [3, 4], ["quilt"]), (None, "own look", None, [5], []), (None, None, 4, [5], []), (None, None, None, [], [])])
        self.assertEqual(L.unnamed(([3, 5, 9], ["quilt", "sign"]), rows), ([9], ["sign"])); self.assertEqual(L.unnamed(([3, 5, 9, 10], ["quilt", "sign"]), rows, ([9], [])), ([9], []), "what changed while the list was corrected owes no reason"); self.assertEqual(L.entries("left as it is"), [])
        changed = ([2, 3], ["quilt", "lamp"]); was = self.OLD["beats"]
        self.assertEqual(L.second(self.OLD, changed, dict(back=[2, "quilt", "lamp", "nobody", 5], answered=[dict(n=1, beats=[3]), "x"])), (dict(beats=[was[1]], things=dict(quilt=self.OLD["things"]["quilt"], lamp=None)), [dict(n=1, beats=[3])]),
                         "what it takes back returns to how it stood, a thing that was new goes, and what never changed is not touched")
        self.assertEqual(L.second(self.OLD, changed, dict(answered=[dict(n=1, beats=[2, 3])]))[0], {}, "a reason alone changes nothing in the list")
        self.assertEqual(L.second(self.OLD, changed, dict(back=["2"], beats=[dict(n=2, do=[1])]))[0], dict(beats=[dict(n=2, do=[1])]), "a beat sent again is what counts")

    def way(self, folder, **build):
        """A film and its player as far as the ledger needs them."""
        film = dict(slot="ig-01", tries=1, redo=0, session="s", seen=[dict(video="video-0.mp4")]); asked = []
        B = NS(build=dict(remark_ledger=True, **build), note=lambda *a, **k: None, save=lambda: None, folder=lambda f: Path(folder))
        way = NS(B=B, film=film, key="ig-01", shots=copy.deepcopy(self.OLD), asked=asked)
        way.ask = lambda role, prompt: asked.append(role) or dict(answered=[])
        way.take = lambda data: setattr(way, "shots", S.merged(way.shots, data))
        return way

    def test_a_turn_handed_to_a_writer_who_never_saw_the_film_is_asked_nothing_back(self):
        new = self.change(2, do=[dict(t=0, who="bob", go=[2, 0, 0])])["beats"][1]
        with TemporaryDirectory() as folder:
            way = self.way(folder); way.film["session"] = None; self.assertIn("follows", L.asks(way)); L.laid(way, "shots redo", dict(beats=[new]), [], "1. " + FAULT); self.assertEqual(way.asked, [])
            way = self.way(folder); L.asks(way); said, held = L.laid(way, "shots redo", dict(beats=[new]), [], "1. " + FAULT); self.assertEqual((way.asked, held), (["shots reason"], True))
            self.assertEqual((way.film["redo"], way.film["unwatched"], way.film["redone"], L.counted(way), L.counted(way)), (1, True, [2], True, False), "counted once, by whoever writes the record first")
            way = self.way(folder); L.asks(way); said, held = L.laid(way, "shots redo", dict(), [dict(n=1, answer="left")], "1. " + FAULT)
            self.assertEqual((held, way.film["redo"], way.film.get("unwatched"), L.counted(way), way.film["ledger"][-1]["laid"]), (False, 1, True, True, False), "a mending turn that changed nothing uses up a mending and is followed by a drawing, as ever")
            way = self.way(folder); L.laid(way, L.LOOK, dict(), [dict(n=1, answer="left")], "1. " + FAULT); self.assertEqual((way.film["redo"], way.film["looked"], way.film.get("unwatched"), L.counted(way)), (0, True, None, False), "a look that changed nothing is no mending")
            way = self.way(folder); L.laid(way, L.LOOK, dict(beats=[dict(new)]), [dict(n="own look", beats=[2])], "- (they had no remark to mend)"); self.assertEqual((way.film["redo"], way.film["unwatched"], L.counted(way)), (0, True, False), "nor is one that had no remark to mend")
            self.assertEqual(L.asks(NS(B=NS(build={}), film={})), "", "nothing is added to a prompt without the switch")

    def test_an_answer_kept_on_the_record_is_laid_in_once_and_never_breaks_the_film_at_every_start(self):
        new = self.change(2, do=[dict(t=0, who="bob", go=[2, 0, 0])])["beats"][1]; note = lambda way, **more: dict(dict(list=L.mark(way.shots), idea=1, viewing=0, role="shots redo", n=1, data=dict(beats=[new]), said=[dict(n=1, beats=[2])], fix="1. " + FAULT), **more)
        with TemporaryDirectory() as folder:
            way = self.way(folder); way.film["laying"] = note(way); self.assertEqual(L.resumed(way, "x"), "x"); film = way.film
            self.assertEqual((way.shots["beats"][1], film["redo"], film["unwatched"], [(r["laid"], r["beats"]) for r in film["ledger"]], "laying" in film, L.counted(way), way.asked), (new, 1, True, [(True, [2])], False, False, []), "laid in from the record, counted there, and nobody is asked")
            self.assertEqual(L.resumed(way), None); self.assertEqual((film["redo"], len(film["ledger"])), (1, 1), "nothing is done twice")
            for other in (dict(idea=2), dict(viewing=7)):
                way = self.way(folder); way.film["laying"] = note(way, **other); L.resumed(way); self.assertEqual((way.film["redo"], "laying" in way.film, "ledger" in way.film), (0, False, False), "a note of another idea or another viewing is let go")
            way = self.way(folder); way.film["laying"] = note(way); way.take = lambda data: 1 / 0; notes = []; way.B.note = lambda file, **row: notes.append(row["fault"]); L.resumed(way)
            self.assertEqual((way.film["redo"], "laying" in way.film, "ledger" in way.film, len(notes)), (0, False, False, 1), "an answer that breaks the checker is let go: its remarks go to the writer again"); self.assertIn("could not be laid in when the film was taken up again", notes[0])
            way = self.way(folder); way.film["laying"] = note(way); way.take = lambda data: (_ for _ in ()).throw(J.Limit("the plan's limit", "plan"))
            with self.assertRaises(J.Limit): L.resumed(way)
            self.assertIn("laying", way.film, "a pause keeps the answer for the next start")
            way = self.way(folder); L.resumed(way); self.assertEqual(way.film.get("ledger"), None, "nothing happens to a film nobody was mending")

    def test_a_writer_is_told_that_its_answer_was_not_used_only_after_the_same_viewing_and_for_the_same_remarks(self):
        """27 Dec 2026: the sentence went by the last row. A mending thrown away after viewing 2 made the mending after viewing 3 read "your last answer to
        these remarks was not used", and a film told anew with a narrator paid a mending for the first one it threw away."""
        row = lambda version, why="the crate hides the log", **more: dict(dict(idea=1, thrown=True, laid=False, version=version, why=[why]), **more)
        with TemporaryDirectory() as folder:
            way = self.way(folder); film = way.film; film["ledger"] = [row(0)]; fix = "1. the crate hides the log"
            self.assertIn("none of it was used", L.asks(way, fix=fix)); self.assertIn("none of it was used", L.asks(way), "nothing to hold it against: the viewing decides")
            self.assertNotIn("none of it was used", L.asks(way, fix="1. his hand misses the log"), "other remarks of the same viewing")
            film["seen"] += [dict(video="video-1.mp4"), dict(video="video-2.mp4")]; self.assertNotIn("none of it was used", L.asks(way, fix=fix), "the film has been drawn and watched since")
            film["ledger"] = [row(0), dict(row(2), thrown=False, laid=True)]; self.assertNotIn("none of it was used", L.asks(way, fix=fix), "the last turn was laid in")
            film["ledger"] = [row(0), row(0, idea=0), row(2)]; way.thrown = True; self.assertTrue(L.thrown(way.B, film, way, [])); self.assertEqual(film["redo"], 0, "the first one after this viewing: the one after viewing 0, before the film was told anew, counts for nothing here")
            film["ledger"].append(row(2)); way.thrown = True; self.assertTrue(L.thrown(way.B, film, way, [])); self.assertEqual(film["redo"], 1, "a second one after the same viewing uses up a mending")
            self.assertFalse(L.thrown(way.B, film, way, []), "said once"); way.thrown = True; self.assertFalse(L.thrown(NS(build={}), film, way, []), "and never without the switch")

    def test_the_report_has_one_plain_line_for_each_film_and_none_without_a_ledger(self):
        row = dict(idea=2, turn=1, role="shots redo", after_viewing=1, version=0, laid=True, thrown=False, beats=[3, 4], things=["quilt"], no_reason=[4], why=["a", "b", "c", "d", "e"])
        rows = [dict(row, idea=1), row, dict(row, laid=False, thrown=True), dict(row, laid=False, beats=[], things=[], no_reason=[]), dict(row, changed=False, beats=[], things=[]), dict(row, version=1, after_viewing=2, why=[], no_reason=[])]
        films = [dict(slot="ig-01", tries=2, ledger=rows, seen=[dict(video="video-0.mp4"), dict(video="video-1.mp4")]), dict(slot="ig-02", tries=1), dict(slot="ig-03", tries=3, ledger=[row])]
        got = L.report(films); self.assertEqual(got[:3], ["", "## What each mending turn of the shot writer really did", ""]); self.assertEqual(len(got), 4, "one line, for the one film whose idea has rows")
        self.assertEqual(got[3], "- ig-01: 2 mendings changed its shot list: 1) after viewing 1, beat 3, 4 and the thing quilt, for: a | b | c | d | and 1 more (drawn and watched after it); 2) after viewing 2, beat 3, 4 and the thing quilt. "
                                 "1 answer sent the list again and changed nothing. 1 was written and thrown away, because the player could not play it. 1 turn sent nothing to change. Changed with no reason given: 4.")
        self.assertEqual(L.report([dict(slot="ig-02", tries=1)]), [])


if __name__ == "__main__":
    unittest.main()
