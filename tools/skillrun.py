"""skillrun.py: run one of the skill's scripts from any shell, with no $(...) in the command.

    python -X utf8 tools/skillrun.py emu.py build/salaryman_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke

Same arguments, same exit code as the script itself."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    script = Path(SCRIPTS, sys.argv[1])
    if not script.is_file():
        sys.exit(f"no such skill script: {script}")
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(script), *sys.argv[2:]]).returncode)
