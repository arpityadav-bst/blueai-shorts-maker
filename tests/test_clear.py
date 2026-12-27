"""No clean up can take away the skill (core.clear, studio.drop, and the net under every test). On 27 Dec 2026 one did: it was handed "." and the skill was the current folder.
Every test here works on a made up skill in a temporary folder and has rmtree replaced: nothing real is ever at stake, even when a guard is broken."""
import ast, os, shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import safe, support
import batch_sight, core, studio

SKILL = Path(core.__file__).resolve().parents[1]


class Clear(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.home, True); here = os.getcwd(); self.addCleanup(os.chdir, here); self.gone = []
        self.skill = self.home / "kit/skill"
        for x in ("scripts", "state/brand-notes", "runs/one/ig-01/desk", "renderer/v3-local/batch-one-ig-01-t1", "work/x"): (self.skill / x).mkdir(parents=True)
        for what in (patch.object(core, "__file__", str(self.skill / "scripts/core.py")), patch.object(core, "BI", self.home / "kit/brand"), patch.object(studio, "RUNTIME", self.skill / "renderer"), patch.object(shutil, "rmtree", lambda p, *a, **k: self.gone.append(Path(p).resolve()))): what.start(); self.addCleanup(what.stop)

    def test_a_clean_up_refuses_the_skill_the_current_folder_and_all_that_holds_them(self):
        s = self.skill; os.chdir(s); never = [".", "", s, s / "scripts", s / "scripts/..", s.parent, self.home, Path(s.anchor), s / "runs", s / "state", s / "work", s / "runs/one", s / "runs/one/films", s / "runs/one/films/ig-01", s / "runs/one/ig-01", s / "runs/one/batch", s / "runs/one/batch/ig-01", s / "runs/one/bought/ig-01", s / "state/stages/fox/plain", s / "state/brand-notes", s / "state/brand-notes/kept/old/x", s / "state/stages", s / "state/stages/fox", s / "studio-kit/src/a/b", self.home / "kit/brand", self.home / "kit/brand/scripts", tempfile.gettempdir(), Path(s.anchor) / "Users/none/such/folder", s / "renderer", s / "renderer/v3-local", s / "references/none-yet", ".."]
        for x in never:
            with self.subTest(x=str(x)):
                with self.assertRaises(ValueError): core.clear(x)
                self.assertFalse(studio.drop(x))
        os.chdir(s / "runs/one/ig-01/desk")
        for x in (".", "..", s / "runs/one"):
            with self.assertRaises(ValueError): core.clear(x)
        self.assertEqual(self.gone, [])

    def test_what_may_go_goes(self):
        s = self.skill; os.chdir(self.home / "kit"); desk = s / "runs/one/ig-01/desk"; build = s / "renderer/v3-local/batch-one-ig-01-t1"
        also = [desk, s / "runs/one/batch/mend-x", s / "runs/one/batch/ig-01/t1/desk", s / "state/stages/fox/plain.part", self.home / "elsewhere/run/desk"]
        for x in also: core.clear(x)
        self.assertEqual(self.gone, also)
        self.assertTrue(studio.drop(build)); self.assertEqual(self.gone[-1], build); self.assertFalse(studio.drop(desk), "a run's folder is no build"); self.assertEqual(len(self.gone), 6)

    def test_runs_on_another_drive_are_cleared_and_kept_the_same_way(self):
        """`runs` may be a link. Made up here: resolve() sends it elsewhere, as a junction does."""
        far = Path(self.skill.anchor) / "far/runs"; real = Path.resolve; link = self.skill / "runs"
        def resolve(p, *a, **k): p = real(p, *a, **k); return far / p.relative_to(link) if p == link or link in p.parents else p
        with patch.object(Path, "resolve", resolve):
            core.clear(link / "one/batch/ig-01/t1/desk"); self.assertEqual(self.gone, [far / "one/batch/ig-01/t1/desk"])
            for x in ("", "one", "one/films/a", "one/batch/ig-01"):
                with self.assertRaises(ValueError): core.clear(link / x)

    def test_the_picture_check_never_takes_away_a_folder_that_is_no_build(self):
        """The very line that did it: `mapped` with a stand-in that returns the current folder."""
        os.chdir(self.skill); way = support.NS(film=dict(slot="ig-01", tries=1), got=dict(play=dict(cams=[dict(a=0, b=9)])), script=dict(frames=9), key="k", B=support.NS(root=self.home / "r"), home=self.home, desk=self.home, photos={})
        with patch.object(batch_sight.F, "stage", lambda *a: Path(".")):
            with self.assertRaises(Exception): batch_sight.mapped(way)
        self.assertEqual(self.gone, [])
        with patch.object(batch_sight.F, "stage", lambda *a: self.skill / "renderer/v3-local/batch-one-ig-01-t1"):
            with self.assertRaises(Exception): batch_sight.mapped(way)
        self.assertEqual(self.gone, [self.skill / "renderer/v3-local/batch-one-ig-01-t1"])


class Net(unittest.TestCase):
    def test_no_test_can_remove_what_is_not_its_own(self):
        for x in (SKILL, SKILL / "scripts", SKILL / "runs/any", SKILL / "state", safe.builds(), SKILL.parent, ".", tempfile.gettempdir(), Path.home() / "none-such"):
            with self.subTest(x=str(x)), self.assertRaises(AssertionError): safe.kept_safe("shutil.rmtree", (x, None))
        safe.kept_safe("shutil.rmtree", (safe.ROOM / "a", None)); safe.kept_safe("shutil.rmtree", (safe.builds() / "any", None))
        self.assertNotEqual(Path.cwd().resolve(), SKILL)

    def test_no_test_can_write_into_the_skill(self):
        for name in ("state/brand-notes/none-such.md", "runs/none-such.json", "none-such.txt"):
            with self.subTest(name=name), self.assertRaises(AssertionError): (SKILL / name).write_text("x", encoding="utf-8")
        with self.assertRaises(AssertionError): (SKILL / "none-such").mkdir()
        with self.assertRaises(AssertionError): os.rename(SKILL / "SKILL.md", self.id())
        with self.assertRaises(AssertionError): os.remove(SKILL / "none-such.txt")
        self.assertTrue((SKILL / "SKILL.md").read_text(encoding="utf-8"))

    def test_the_net_is_really_under_shutil(self):
        victim = SKILL / "runs/no-such-folder-for-this-test"; self.assertFalse(victim.exists())
        with self.assertRaises(AssertionError): shutil.rmtree(victim, ignore_errors=True)

    def test_every_folder_is_taken_away_by_a_guard_or_is_the_programs_own_temporary_one(self):
        """A new rmtree in the skill has to be a folder the same file made with mkdtemp, or a fixed folder below one ("out/look")."""
        for file in [*(SKILL / "scripts").glob("*.py"), *(SKILL / "adapters").glob("*.py")]:
            tree = ast.parse(file.read_text(encoding="utf-8-sig")); inside = {n: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f)}  # the innermost function wins: walk goes from outside in
            for call in (n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "rmtree"):
                what = ast.unparse(call.args[0]); made = [n for n in ast.walk(inside.get(call, tree)) if isinstance(n, ast.Assign) and "mkdtemp(" in ast.unparse(n.value) and what in {x.id for y in n.targets for x in ast.walk(y) if isinstance(x, ast.Name)}]
                below = what.startswith("folder / 'out"); self.assertTrue(made or below or (file.name, what) in {("core.py", "folder"), ("studio.py", "folder")}, f"{file.name}:{call.lineno} removes {what}: use core.clear, or studio.drop for a build")

    def test_the_net_lies_under_every_test_however_it_is_started(self):
        names = {p.stem: ast.parse(p.read_text(encoding="utf-8-sig")) for p in (SKILL / "tests").glob("*.py")}
        used = {s: {a.name for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(t) if isinstance(n, ast.ImportFrom)} for s, t in names.items()}
        reach = lambda s, seen=(): s == "safe" or s in used and s not in seen and any(reach(m, (*seen, s)) for m in used[s])
        for s in names:
            if s.startswith("test_") or s in ("offline", "support"): self.assertTrue(reach(s), f"tests/{s}.py needs `import safe`")


if __name__ == "__main__": unittest.main()
