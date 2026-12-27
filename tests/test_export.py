"""The one test that runs ffmpeg, on six local frames. The other files block every outside program, this one lifts that for itself."""
import safe
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class Export(unittest.TestCase):
    def test_export_has_phone_colours(self):
        """Full range browser frames once made a finished film fail its own export check."""
        import shutil, subprocess, tempfile
        import studio
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg missing")
        folder = Path(tempfile.mkdtemp())
        sys.local_tools = True
        try:
            run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
            run("-f", "lavfi", "-i", "color=white:s=1080x1920:r=30:d=0.2", "-pix_fmt", "yuvj420p", "-c:v", "libx264", "-preset", "ultrafast", folder / "in.mp4")
            run("-f", "lavfi", "-i", "sine=d=0.2:r=48000", folder / "in.wav")
            studio.encode(folder / "in.mp4", folder / "in.wav", folder / "video.mp4", 6)
            self.assertEqual(sorted(x.name for x in folder.iterdir()), ["in.mp4", "in.wav", "video.mp4"])
            luma = subprocess.check_output(["ffmpeg", "-v", "error", "-i", folder / "video.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"])[0]
            self.assertAlmostEqual(luma, 235, delta=2)
            with self.assertRaises(ValueError):
                studio.encode(folder / "in.mp4", folder / "in.wav", folder / "short.mp4", 90)
            self.assertFalse(list(folder.glob("short*")))
        finally:
            sys.local_tools = False
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__": unittest.main()
