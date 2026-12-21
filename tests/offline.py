"""Run the whole offline suite: python -B -X utf8 tests/offline.py. No provider, player, video or real state."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

if __name__=="__main__":
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern="test_*.py",top_level_dir=str(HERE))
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
