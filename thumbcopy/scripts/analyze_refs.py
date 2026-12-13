"""Old name for study.py (kept so older notes still work)."""
import os, runpy, sys
sys.argv[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "study.py")
runpy.run_path(sys.argv[0], run_name="__main__")
