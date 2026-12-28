"""check.py: the repo's one-command check, run by the pre-commit hook. Exit 0 only when every step passes.

pytest without the `slow` marker (disc builds and emulator runs), the text lint, the graphics and movie text checks, and
the checks of a patched English archive (insert_check.py --archive)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (["-m", "pytest", "-q", "-m", "not slow", "tests"], ["tools/batches.py", "lint"], ["tools/gfx.py", "check"],
         ["tools/movie.py", "check"], ["tools/insert_check.py", "--archive"])

if __name__ == "__main__":
    # One at a time: the tests and the graphics and movie checks start worker processes, together they run out of memory.
    sys.exit(max([subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode != 0 for step in STEPS]))
