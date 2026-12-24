"""The narrator without any engine: word times, captions, and a voice that no longer matches its script."""
import sys, unittest
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("adapters", "tests")]
import voice
from support import *


class Voice(unittest.TestCase):
    line = "So you plant a tree. But monsters smell it!"
    spoken = [(w, 1.0, 4.0) for w in line.split()]
    heard = [(w, 1 + i * .3, 1.2 + i * .3) for i, w in enumerate("So you plant a tree but monster smell it".split())]

    def test_words_get_their_second(self):
        times, share, missed = voice.align(self.spoken, self.heard)
        self.assertEqual([round(t, 1) for t in times], [1, 1.3, 1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.4])
        self.assertAlmostEqual(share, 8 / 9)
        self.assertEqual(missed, ["monsters"])
        # nothing heard: the words are spread over their own line, in order
        times, share, _ = voice.align(self.spoken, [])
        self.assertEqual((share, times == sorted(times), times[0] >= 1, times[-1] < 4), (0, True, True, True))

    def test_captions_follow_and_never_overlap(self):
        two = self.spoken + [("Run!", 5.0, 5.6)]
        line = lambda text: [(w, 0.0, 3.0) for w in text.split()]
        for text in ("Toh tumne hi bola tha,", "Arre, yeh toh ud rahi hai!", "Ab pakadne ke liye kisi ka kuch nahi hai."):  # 24 Dec: "tha," and "hai." stood on the screen alone
            groups = [[w for w, _ in c["w"]] for c in voice.captions(line(text), [i * .3 for i in range(len(text.split()))])]
            self.assertGreater(len(groups[-1]), 1, text); self.assertEqual([w for g in groups for w in g], text.split())
        caps = voice.captions(two, voice.align(two, self.heard + [("run", 5.05, 5.5)])[0])
        self.assertEqual(" ".join(w for c in caps for w, _ in c["w"]), self.line + " Run!")
        self.assertTrue(all(len(c["w"]) <= 5 and c["a"] < c["b"] for c in caps))
        self.assertTrue(all(x["b"] <= y["a"] for x, y in zip(caps, caps[1:])))
        self.assertEqual(len({c["a"] for c in caps}), len(caps))


class Bound(Base):
    def test_an_old_voice_stops_the_build(self):
        beats = [dict(start_s=i * 3, end_s=i * 3 + 3, spoken=f"line {i}") for i in range(4)]
        put(self.f / "voice.json", dict(wav="x", lines=[], caps=[]))
        (self.f / "voice.wav").write_bytes(b"sound")
        run = core.Run("sim")
        with self.assertRaisesRegex(ValueError, "The voice is not this script"):
            production.narration(run, "ig-01", dict(beats=beats))
        put(self.f / "voice.json", dict(wav=file_id(self.f / "voice.wav"), lines=[[b["start_s"], b["end_s"], b["spoken"]] for b in beats], caps=[1]))
        run = core.Run("sim")
        self.assertEqual(production.narration(run, "ig-01", dict(beats=beats))[1], [1])
        self.assertEqual(production.narration(run, "ig-01", dict(beats=[dict(b, spoken="") for b in beats])), (None, None))

    def test_a_narrated_template_takes_only_the_spoken_words(self):
        beat = dict(spoken="So you build a house.", caption="So you build a house.")
        fits = lambda spec, **row: production.template_copy("t", {}, spec, dict(beats=[dict(beat, **row)]))
        self.assertTrue(fits(dict(words="voice", fixed_copy=[], copy_fields=[])))
        self.assertFalse(fits(dict(words="voice", fixed_copy=[], copy_fields=[]), caption="Another line"))
        self.assertFalse(fits(dict(fixed_copy=[], copy_fields=[])))


if __name__ == "__main__": unittest.main()
