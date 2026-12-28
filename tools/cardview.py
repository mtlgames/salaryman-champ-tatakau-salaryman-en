"""Boot the Japanese BIOS with the test card and the lid open."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import emu

ROOT = Path(__file__).resolve().parents[1]


def view(card, out):
    out.mkdir(parents=True, exist_ok=True)
    emu.clear_shots(str(out))
    testcard = out / "save.mcd"
    shutil.copyfile(card, testcard)
    # Load a disc, then open the lid. Disable the persistent fastboot option.
    disc = ROOT / "build/salaryman_en.cue"
    exe = ROOT / "tools/pcsx/pcsx-redux.main"
    env = dict(os.environ, CARD_OUT=out.as_posix()+"/", CARD_ROOT=ROOT.as_posix()+"/",
               CARD_DRIVER=(Path(SCRIPTS) / "lua/pcsx_lib.lua").as_posix())
    with emu.emu_slot():
        subprocess.run([exe, "-portable", "-noupdate", "-no-ui", "-headless", "-run",
                        "-loadiso", disc, "-no-fastboot", "-dofile", ROOT / "tools/debug/cardview.lua",
                        "-no-debugger", "-dynarec",
                        "-bios", ROOT / "tools/bios/scph5500.bin", "-memcard1", testcard],
                       cwd=exe.parent, check=True, env=env, timeout=90)
    for shot in out.glob("*.psx"):
        emu.to_png(str(shot))
    if not (out / "final.png").exists():
        raise RuntimeError("BIOS did not reach the card browser")


if __name__ == "__main__":
    view(ROOT / "work/qa/cardsave/memcard1.mcd", ROOT / "work/qa/cardview")
