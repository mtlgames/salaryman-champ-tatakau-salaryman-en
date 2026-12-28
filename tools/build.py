"""Rebuild the PS1 disc from a fresh dump, leaving work/disc untouched."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/Salaryman Champ - Tatakau Salaryman (Japan).bin"
TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
IMAGE = "salaryman_en.bin"
CUE = "salaryman_en.cue"


def rebuild(output):
    check_rom.check()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        stage = Path(folder)
        # The XML resolves "tree" relative to itself. Keep the cue's FILE local too.
        subprocess.run([TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml",
                        ORIGINAL.with_suffix(".cue")], cwd=stage, check=True)
        subprocess.run([TOOLS / "mkpsxiso.exe", "-y", "-o", IMAGE, "-c", CUE,
                        "layout.xml"], cwd=stage, check=True)
        for name in (IMAGE, CUE):
            (stage / name).replace(output / name)


if __name__ == "__main__":
    rebuild(ROOT / "build")
