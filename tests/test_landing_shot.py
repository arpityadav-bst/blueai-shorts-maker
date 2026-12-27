"""Real footage at the end of a film plays at its own speed and only ever shows one shot (26 Dec 2026: no warp, and a cut that ended on the next shot of its reel)."""
import safe
import sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "scripts"), str(HOME / "adapters")]
import endcard


class OneShot(unittest.TestCase):
    def tool(self, long, marks):
        def run(cmd, **how):
            if cmd[0] == "ffprobe": return NS(stdout=f"{long}\n", stderr="")
            return NS(stdout="", stderr="".join(f"[Parsed_showinfo_1 @ 0] n:{i} pts:{i} pts_time:{t} duration:1\n" for i, t in enumerate(marks)))
        return run

    def test_a_stray_picture_of_the_next_shot_is_never_shown_or_held(self):
        with patch.object(endcard.subprocess, "run", self.tool(.893, [.857143])):
            self.assertEqual(endcard.shot("pool.mp4", 0.0, .77), (0.0, .77), "the part that was asked for lies inside one shot")
            self.assertEqual(endcard.shot("pool.mp4", 0.0, 2.75), (0.0, .817), "more was asked for than one shot holds: it ends a little before the next one")
            self.assertEqual(endcard.shot("pool.mp4"), (0.0, .817))

    def test_a_stray_first_picture_is_left_out_and_the_longest_shot_is_taken(self):
        with patch.object(endcard.subprocess, "run", self.tool(.857, [.0357143])):
            self.assertEqual(endcard.shot("tea.mp4", 0.0, .77), (.036, .734))
        with patch.object(endcard.subprocess, "run", self.tool(4.0, [1.0, 1.5])):
            self.assertEqual(endcard.shot("three.mp4", 0.0, 4.0), (1.5, 2.5), "the longest of three")

    def test_one_shot_a_photo_and_a_file_nobody_can_read_are_taken_as_they_are(self):
        with patch.object(endcard.subprocess, "run", self.tool(1.7, [])):
            self.assertEqual(endcard.shot("lawn.mp4", 0.0, 1.2), (0.0, 1.2)); self.assertEqual(endcard.shot("lawn.jpg", 0.0, 3), (0.0, 3))
        with patch.object(endcard.subprocess, "run", self.tool("N/A", [])):
            self.assertEqual(endcard.shot("odd.mp4", 0.5, 2), (0.5, 2))

    def test_nothing_slows_or_invents_a_picture(self):
        code = (HOME / "scripts/endcard.py").read_text(encoding="utf-8")
        self.assertNotIn("minterpolate=", code.split("def land(")[1].split("def add(")[0], "no picture between two real ones is made up")
        self.assertNotIn("/{speed}", code, "real footage is never slowed")


if __name__ == "__main__":
    unittest.main()
