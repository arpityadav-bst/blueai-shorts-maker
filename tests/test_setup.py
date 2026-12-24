"""Local settings, the shared render lock and what a refused lock leaves behind."""
from support import *
import paths


class Setup(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def settings(self,**rows):
        put(self.root/"settings.json",rows)
        return paths.load(self.root/"settings.json")

    def test_settings(self):
        self.assertEqual(paths.load(self.root/"none.json"),{})
        found=self.settings(renderer="tools/renderer",heavy_lock=str(self.root/"lock.py"))
        self.assertEqual(found["renderer"],(self.root/"tools/renderer").resolve())
        self.assertEqual(found["heavy_lock"],(self.root/"lock.py").resolve())
        for bad in (dict(rendrer="x"),dict(renderer=""),dict(renderer=None)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.settings(**bad)

    def test_a_new_computer_is_told_once_what_it_lacks_and_nothing_is_fetched_without_a_yes(self):
        import io, json, contextlib; sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import setup
        with patch.object(setup.shutil,"which",return_value=None),patch.object(setup.importlib.util,"find_spec",return_value=None),patch.object(setup,"speaks",return_value=False),\
             patch.object(setup,"model_here",return_value=False),patch.object(setup,"run") as ran,patch.object(sys,"argv",["setup.py"]):
            out=io.StringIO()
            with contextlib.redirect_stdout(out): setup.main()
            got=json.loads(out.getvalue())
        self.assertIn("npm install -g @anthropic-ai/claude-code",got["say"])  # the missing command is said at the start, not after the downloads
        self.assertEqual(got["status"],"ASK"); self.assertGreater(got["megabytes"],500); ran.assert_not_called()
        for part in ("git","ffmpeg","node","Python parts"): self.assertTrue(any(part in x for x in got["missing"]),part)

    def test_shared_lock_order(self):
        tool=self.root/"lock.py"
        tool.write_text("",encoding="utf-8")
        seen=[]
        def tool_call(args,**_):
            seen.append(args[3])
            return NS(returncode=0,stdout="",stderr="")
        with patch.object(studio,"HEAVY_LOCK",tool),patch.object(studio.subprocess,"run",side_effect=tool_call):
            with self.assertRaisesRegex(RuntimeError,"render failed"):
                with studio.heavy("one, render"):
                    seen.append("work")
                    raise RuntimeError("render failed")
        self.assertEqual(seen,["take","work","free"])

    def test_refused_lock_starts_nothing(self):
        tool=self.root/"lock.py"
        tool.write_text("",encoding="utf-8")
        refuse=NS(returncode=1,stdout="NOT TAKEN: HELD by another",stderr="")
        with patch.object(studio,"HEAVY_LOCK",tool),patch.object(studio.subprocess,"run",return_value=refuse) as run:
            with self.assertRaisesRegex(studio.Busy,"HELD by another"):
                with studio.heavy("one, render"):
                    self.fail("Worked without the lock")
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.args[0][-2:],["--wait","0"])
        with patch.object(studio,"HEAVY_LOCK",self.root/"gone.py"),self.assertRaisesRegex(studio.Busy,"not there"):
            with studio.heavy("one, render"):
                self.fail("Worked without the lock")

    def test_own_lock_refuses_second_render(self):
        with patch.object(studio,"HEAVY_LOCK",None),patch.object(studio.tempfile,"gettempdir",return_value=str(self.root)):
            with studio.heavy():
                with self.assertRaises(studio.Busy):
                    with studio.heavy():
                        self.fail("Two renders at once")
            with studio.heavy():
                pass

    def test_busy_clears_marker_and_failure_keeps_it(self):
        op=self.root/"sample-build.json"
        put(op,dict(operation="sample"))
        with patch.object(media_flow,"produce",side_effect=studio.Busy("taken")):
            with self.assertRaises(studio.Busy):
                media_flow.attempt(None,"ig-01","sample",op)
        self.assertFalse(op.exists())
        put(op,dict(operation="sample"))
        with patch.object(media_flow,"produce",side_effect=ValueError("crashed halfway")):
            with self.assertRaises(ValueError):
                media_flow.attempt(None,"ig-01","sample",op)
        self.assertTrue(op.exists())

    def test_build_is_its_own_project(self):
        modules=self.root/"node_modules"
        for file in (modules/"typescript/bin/tsc",studio.browser_path(modules)):
            file.parent.mkdir(parents=True)
            file.write_text("",encoding="utf-8")
        with patch.object(studio,"RUNTIME",self.root):
            folder,_=studio.stage(NS(brief=self.root/"brief.json"),"yt-01",dict(build="b",frames=30),({},"export default 1",{},{},None))
        self.assertTrue((folder/"package.json").is_file())
        self.assertTrue((folder/"public/baloo-latin-800.woff2").is_file())
