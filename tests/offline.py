"""Run the whole offline suite: python -B -X utf8 tests/offline.py [test_order.py [2/4]]. No provider, player, video or real state.
Without a word every file runs in a process of its own, many side by side (about a quarter of a minute on a computer with 32 threads): in one process the files' guards get in each other's way.
The second word runs one share of the tests, so a slow file can be run in parts side by side: 1/4, 2/4, 3/4, 4/4 together are the whole file."""
import atexit, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import safe  # no test may take away a folder that is not its own

SLOW={"test_batch.py": 16, "test_batch_films.py": 10, "test_versions.py": 4, "test_bookkeeping.py": 4, "test_keeping.py": 6, "test_switches.py": 3, "test_order.py": 10, "test_selection.py": 6, "test_production.py": 6, "test_drafts.py": 6, "test_shots.py": 3, "test_completion.py": 3, "test_boundaries.py": 3, "test_deliver.py": 2, "test_story.py": 2, "test_voice_rules.py": 2}  # how many shares a slow file is run in
SIDE=max(8,min(26,(os.cpu_count() or 8)*3//4))

def everything():
    parts=[[f.name,*([f"{i}/{SLOW[f.name]}"] if f.name in SLOW else [])] for f in sorted(HERE.glob("test_*.py")) for i in range(1,SLOW.get(f.name,1)+1)]
    def one(part):
        try:
            got=subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"offline.py"),*part],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=300)
            return part,got.returncode,got.stderr+got.stdout
        except subprocess.TimeoutExpired:
            return part,1,"no answer after five minutes"
    with ThreadPoolExecutor(SIDE) as pool:
        got=list(pool.map(one,parts))
    bad=[g for g in got if g[1]]
    for part,_,said in bad:
        print("==",*part); print(said[-3000:])
    print(f"{len(got)-len(bad)} of {len(got)} parts OK, {sum(int(n) for g in got for n in re.findall(r'^Ran (\d+) test',g[2],re.M))} tests")
    return bool(bad)

def aside():
    """Every test process runs in an empty temporary folder: what a stand-in calls "." is never the skill."""
    room=tempfile.mkdtemp(prefix="suite-"); os.chdir(room)
    atexit.register(lambda: (os.chdir(tempfile.gettempdir()),shutil.rmtree(room,ignore_errors=True)))

if __name__=="__main__":
    aside()
    if len(sys.argv)==1:
        sys.exit(everything())
    pattern=sys.argv[1]
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern=pattern,top_level_dir=str(HERE))
    if len(sys.argv)>2:
        part,parts=map(int,sys.argv[2].split("/"))
        assert 1<=part<=parts, "a share is written 1/4 to 4/4"
        flat=lambda s: [t for x in s for t in flat(x)] if isinstance(s,unittest.TestSuite) else [s]
        suite=unittest.TestSuite(flat(suite)[part-1::parts])
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
