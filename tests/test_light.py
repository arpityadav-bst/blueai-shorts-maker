"""Light (switch "light", 27 Dec 2026): shade where things touch, a shine round fire and lit windows at night, a soft background behind one close face. Off, nothing of it may reach a film. No provider, no browser."""
import json, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import core
import batch_film as F, batch_play as P, batch_tools as T

KIT = Path(__file__).resolve().parents[1] / "studio-kit/src"
INDEX = 'import { Twos } from "./core";\nregisterRoot(Root);\n'


class Light(unittest.TestCase):
    def worn(self, build, old=None, film=None):
        with tempfile.TemporaryDirectory() as d:
            if old is not None: core.write_json(Path(d) / "play.json", old, replace=True)
            film = {} if film is None else film
            return P.dress(film, Path(d), build)

    def test_a_film_without_the_switch_carries_no_word_of_it(self):
        self.assertEqual(self.worn(core.switches({})), dict(life=0, look3d="")); self.assertEqual(self.worn(core.switches(dict(build=dict(light=True)))), dict(life=0, look3d="", light=True))
        self.assertIs(core.read(core.NEW_RUNS).get("light"), True, "the owner said yes on 27 December 2026: new orders start with it")

    def test_a_film_keeps_what_it_was_drawn_with_and_a_look_never_gets_it(self):
        on = core.switches(dict(build=dict(light=True)))
        self.assertNotIn("light", self.worn(on, old=dict(frames=9))); self.assertTrue(self.worn(core.switches({}), old=dict(light=True))["light"])
        self.assertNotIn("light", self.worn(core.switches(dict(build=dict(light=True, look3d="sketch"))))); self.assertEqual(self.worn(on, film=dict(dress=dict(life=0, look3d=""))), dict(life=0, look3d=""))

    def index(self, src="<Alive>", **more):
        """What a build folder's index.tsx says after `stage`."""
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d); (folder / "src").mkdir(); (folder / "src/index.tsx").write_text(INDEX, encoding="utf-8")
            with patch.object(F, "parts_of", return_value=({}, 0, 0)), patch.object(core, "read", return_value=dict(brand="X")), patch.object(F.studio, "stage", return_value=(folder, "tsc")), patch.object(F, "run", return_value=(0, "")), patch.object(F.studio, "RUNTIME", folder):
                F.stage(folder / "brief.json", "film", "b", 9, src, {}, None, **more)
            return (folder / "src/index.tsx").read_text(encoding="utf-8")

    def test_a_coded_film_wears_it_by_one_line_and_none_when_off(self):
        self.assertEqual(self.index(), INDEX); self.assertIn('wear("", true);\nregisterRoot', self.index(light=True)); self.assertIn('wear("noir");\nregisterRoot', self.index(look="noir"))
        with self.assertRaisesRegex(F.Fault, "<Alive>"): self.index(src="<Papa />", light=True)
        self.assertEqual(self.index(src="<Papa />"), INDEX, "off asks for nothing")

    def test_what_the_kit_has_to_keep(self):
        src = {n: (KIT / f"{n}.tsx").read_text(encoding="utf-8") for n in ("light", "looks", "core", "player")}
        self.assertIn("lit = light && !name", src["looks"], "never over a look"); self.assertIn("if (glows()) lightly(s); else draw(s, frame);", src["core"], "off: today's drawing, untouched")
        self.assertIn("gl.setRenderTarget(null); gl.render(scene, camera);  // today's picture", src["light"]); self.assertIn("} finally { for (const u of back.reverse()) u();", src["light"], "the scene gets back what was its own")
        self.assertIn("!data.light || data.look3d || board.sharp", src["player"], "no soft background without the switch, in a look, or where the world itself holds words or people")
        self.assertIn("x.f > s.a - 120", src["player"], "an effect that began long before can still be in the air"); self.assertNotIn("soft", src["player"][src["player"].index("const blend = "):src["player"].index("const shotAt = ")], "a glide is sharp")
        self.assertIn("<mesh userData={{ words: true }}", (KIT / "fine.tsx").read_text(encoding="utf-8")); self.assertIn("much * clearOf(words, cam)", src["light"], "words behind a face are never drawn soft"); self.assertIn("m.color.set(0); back.push(() => m.color.copy(had))", src["light"], "an outline keeps the material that gives it its width")

    def test_a_finished_film_can_be_drawn_again_with_it(self):
        import shorts
        self.assertIn('"--light"', Path(shorts.__file__).read_text(encoding="utf-8")); T.knows("light")


if __name__ == "__main__":
    unittest.main()
