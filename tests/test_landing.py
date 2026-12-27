"""How a film arrives at the real place ("build": {"landing": ...}) and the blind look at every real clip. No provider, player, real run or real state."""
import safe
import shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / x) for x in ("scripts", "adapters", "studio-kit", "tests")]
import numpy
import batch_judge as V, batch_landing as L, batch_jobs as J, core, endcard, sound
from core import read


def put(path, value):
    core.write_json(path, value, replace=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.home, True)


REAL = dict(file="b.mp4", shows="the real lawn by day", seconds=2.0)
ROW = dict(face="no", young="no", others="no", where="", dull="no")


def db(x):
    return 20 * numpy.log10(numpy.sqrt((x ** 2).mean()) + 1e-9)


class Join(Base):
    def film(self, name, colour, seconds, loud=1):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={colour}:s=270x480:r=30:d={seconds}", "-f", "lavfi", "-i", f"sine=300:d={seconds}", "-af", f"volume={loud}", "-shortest", "-pix_fmt", "yuv420p", str(self.home / name)], check=True); return self.home / name

    def heard(self, file):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), "-ac", "1", "-ar", "24000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        return numpy.frombuffer(raw, "<f4")

    def bright(self, file, at):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(file), "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return max(raw)

    def test_its_sound_begins_under_the_last_drawn_picture_but_never_over_a_word(self):
        film, real = self.film("a.mp4", "red", 4, 0), self.film("b.mp4", "blue", 3); at = 4 - endcard.BLEND; loud = {}
        for name, how in (("today", {}), ("lead", dict(lead=True, said=1)), ("late", dict(lead=True, said=at - .3))):
            out = self.home / f"{name}.mp4"; self.assertEqual(endcard.land(film, real, "Sunny", "resort", seconds=2.0, out=out, **how), 6.0)
            got = self.heard(out); loud[name] = [db(got[int(a * 24000):int(b * 24000)]) for a, b in ((at - .75, at - .35), (at - .2, at), (4, 6))]
        self.assertLess(loud["today"][0], -80); self.assertLess(loud["today"][1], -60); self.assertGreater(loud["lead"][0], -45); self.assertGreater(loud["lead"][1], -35)
        self.assertLess(loud["late"][0], -80, "the last word is still being said"); self.assertGreater(loud["late"][1], -60); self.assertGreater(min(x[2] for x in loud.values()), -35)
        self.assertGreater(self.bright(self.home / "today.mp4", 4.9), 200); self.assertLess(self.bright(self.home / "lead.mp4", 4.9), 150, "the name comes half way through the clip"); self.assertGreater(self.bright(self.home / "lead.mp4", 5.7), 200)
        endcard.land(film, real, "Sunny", "resort", seconds=2.0, out=self.home / "bare.mp4", named=False); self.assertLess(self.bright(self.home / "bare.mp4", 5.7), 150)

    def test_the_music_runs_on_into_the_clip(self):
        for kind in ("warm", "tense", [["war", 0], ["warm", 3]]):
            close, on = sound.bed(kind, 6), sound.bed(kind, 6, home=False); n = sound.SR
            self.assertEqual(len(close), len(on)); self.assertTrue((close[:3 * n] == on[:3 * n]).all(), "only its end is another one")
            self.assertGreater(db(on[int(5 * n):int(5.8 * n)]), -60)
        put(self.home / "cues.json", dict(bed="warm", cues=[])); L.lead_in(self.home); self.assertEqual(read(self.home / "cues.json"), dict(bed="warm", cues=[], lands=True))

    def test_the_run_chooses_and_the_clips_row_is_heard(self):
        b = NS(card=False, clips=dict(instagram=dict(lawn=dict(REAL, name_at=.33, name=False))), cfg={}, build=core.switches({}), root=self.home, brief=dict(brand="Sunny", product_kind="resort")); film = dict(platform="instagram", lands_on="lawn")
        self.assertEqual((L.way(b), L.landing(b, film)["name_at"]), ("today", .33)); ending = V.ending(b, film, dict(platform="instagram"))["after_your_last_frame"]; self.assertNotIn("may lead into it", ending); self.assertIn("the real lawn", ending)
        b.build = core.switches(dict(build=dict(landing="lead"))); self.assertIn("may lead into it", V.ending(b, film, dict(platform="instagram"))["after_your_last_frame"])
        with patch.object(endcard, "land", return_value=9) as land: self.assertEqual(L.join(b, self.home / "a.mp4", L.landing(b, film), "a", True, 3.2), 9)
        said = land.call_args.kwargs; self.assertEqual((said["name_at"], said["named"], said["lead"], said["said"]), (.33, False, True, 3.2))
        b.build = core.switches(dict(build=dict(landing="none"))); self.assertIsNone(L.landing(b, film)); self.assertEqual(V.ending(b, film, dict(platform="instagram")), {}); self.assertEqual(L.clip_of(b, film)["name"], False)

    def test_the_film_that_goes_out_brings_itself_without_its_clip(self):
        att = self.home / "t1"; (att / "desk").mkdir(parents=True); (self.home / "films").mkdir()
        for n in (0, 1): (att / f"video-{n}.mp4").write_bytes(b"joined %d" % n); (att / f"plain-{n}.mp4").write_bytes(b"plain %d" % n)
        film = dict(slot="a", platform="instagram", landed="lead", idea={}, beats=[], plain="old"); b = NS(root=self.home, card=False, clips=dict(instagram=dict(lawn=REAL)), folder=lambda f: att, clean=lambda f: None, save=lambda: None, lock=__import__("threading").RLock())
        with patch.object(V, "chosen", return_value=dict(video="video-0.mp4", long=9, of="x")), patch.object(V, "reasons", return_value=[]), patch.object(V.F, "doubt", return_value=[]), patch.object(V, "landed"): V.deliver(b, film)
        self.assertEqual((att / "plain.mp4").read_bytes(), b"plain 0"); self.assertEqual(film["plain"], core.file_id(self.home / "films/a.mp4"))


class Look(Base):
    def setUp(self):
        super().setUp(); self.asked = []
        for k in ("lawn", "pool", "gate"): (self.home / f"{k}.mp4").write_bytes(k.encode())
        for p in (patch.object(L, "SEEN", self.home / "seen.json"), patch.object(L, "sheet", lambda clip, out: out.write_bytes(b"x"))): p.start(); self.addCleanup(p.stop)
        self.said = dict(opened="yes", clips=dict(lawn=ROW, pool=dict(ROW, face="Yes", where="moment 2, a guest"), gate=dict(ROW, dull="yes")), best=["lawn"])

    def batch(self, *readers):
        def ask(role, who, prompt, need, **k): self.asked.append((role, prompt, sorted(p.name for p in k["folder"].iterdir()))); return self.said
        notes = []; b = NS(build=core.switches(dict(build=dict(readers=list(readers)))), clips=dict(instagram={k: dict(file=str(self.home / f"{k}.mp4"), shows=k) for k in ("gate", "pool", "lawn")}), root=self.home, brief=dict(brand="Sunny", product_kind="resort"), jobs=NS(ask=ask), note=lambda f, **k: notes.append(k)); b.notes = notes; return b

    def test_nobody_looks_unless_the_run_says_so(self):
        b = self.batch(); self.assertEqual(L.looked(b), {}); self.assertEqual((self.asked, list(b.clips["instagram"])), ([], ["gate", "pool", "lawn"]))

    def test_a_clip_that_may_hurt_the_brand_is_not_offered_and_a_look_is_paid_once(self):
        b = self.batch("clip_viewer", "clip_rank"); L.looked(b); self.assertEqual(list(b.clips["instagram"]), ["lawn", "gate"]); self.assertIn("a face somebody could recognise (moment 2, a guest)", b.notes[0]["reason"])
        self.assertEqual(self.asked[0][2], ["gate.jpg", "lawn.jpg", "pool.jpg"]); self.assertEqual(read(self.home / "brief-more.json")["clip_order"], ["lawn", "pool", "gate"])
        b = self.batch("clip_viewer"); L.looked(b); self.assertEqual(len(self.asked), 1); self.assertEqual(list(b.clips["instagram"]), ["gate", "lawn"])
        with self.assertRaisesRegex(ValueError, "not used"): L.usable(dict(file=str(self.home / "pool.mp4")), "pool")
        L.usable(dict(file=str(self.home / "lawn.mp4")), "lawn")

    def test_a_viewer_who_fails_costs_nothing(self):
        self.said = dict(opened="no", clips={}); b = self.batch("clip_viewer"); L.looked(b); self.assertEqual(len(b.clips["instagram"]), 3); self.assertIn("Nobody could look", b.notes[0]["fault"]); self.assertFalse((self.home / "seen.json").is_file())

    def test_the_report_says_which_clip_and_what_has_none(self):
        up = NS(only=[dict(what="the ginger bite", shown_by="no clip"), dict(what="the red cap", shown_by="lawn")]); got = "\n".join(L.report(NS(up=up), [dict(slot="a", landed="lead", lands_on="lawn", lands_why="he runs there"), dict(slot="b", landed=False, lands_on="pool")]))
        self.assertIn("a: ends on lawn, he runs there", got); self.assertNotIn("b:", got); self.assertIn("No real clip shows this yet: the ginger bite", got); self.assertNotIn("red cap", got); self.assertEqual(L.report(NS(), []), [])

    def test_what_a_film_may_end_on_fits_every_kind_of_brand(self):
        text = J.landings("Fresh", dict(tube=dict(shows="a tube"))) + J.PHOTOS
        for word in ("pool", "garden", "resort"): self.assertNotIn(word, text)
        self.assertNotIn(chr(0x2014), text + L.LOOK)


if __name__ == "__main__":
    unittest.main()
