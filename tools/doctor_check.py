"""Phase 0 check: the skill's doctor with --guard, plus a smoke boot of the original disc to its title screen.

    python -X utf8 tools/doctor_check.py
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ('python -X utf8 tools/skillrun.py emu.py "rom/Salaryman Champ - Tatakau Salaryman (Japan).cue" '
         '--out work/qa/smoke_jp --route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS, "doctor.py")), str(ROOT),
                             "--guard", "--smoke", SMOKE], cwd=ROOT).returncode)
