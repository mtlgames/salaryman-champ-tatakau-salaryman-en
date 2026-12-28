"""Shoot the debug scenes of one disc, several emulators at a time, one contact sheet per scene.

    python -X utf8 tools/tour.py CUE OUT [scene ..] [--every 20] [--jobs 6] [--from 1400]

CUE: "jp" for the original disc, else a path (build/salaryman_en.cue). Scenes and frame counts: tools/debug/scenes.tsv;
with none named, all of them. OUT/<scene>/ holds the frames, OUT/<scene>.png the changed ones (frames after --from).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JP = ROOT / "rom/Salaryman Champ - Tatakau Salaryman (Japan).cue"
RUN = [sys.executable, "-X", "utf8", str(ROOT / "tools/skillrun.py")]


def shoot(cue, out, scene, frames, every, start):
    folder = out / scene
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "run.log", "w", encoding="utf-8") as log:
        code = subprocess.run([*RUN, "emu.py", str(cue), "--out", str(folder), "--script", "tools/debug/warp.lua",
                               "--var", f"SCENE='{scene}'", "--frames", str(frames), "--debugger",
                               "--shot-every", str(every)], cwd=ROOT, stdout=log, stderr=log).returncode
        if code == 0:
            code = subprocess.run([*RUN, "sheet.py", str(folder), "--from", str(start), "--changed", "0.02", "--cols", "6",
                                   "--div", "1", "--max", "36", "--out", str(out / f"{scene}.png")],
                                  cwd=ROOT, stdout=log, stderr=log).returncode
    return scene, code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cue")
    ap.add_argument("out", type=Path)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--every", type=int, default=20)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--from", dest="start", type=int, default=1400)
    a = ap.parse_args()
    known = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, frames = line.split("\t")
            known[name] = int(frames)
    if bad := [s for s in a.scenes if s not in known]:
        sys.exit(f"unknown scenes {bad}")
    cue = JP if a.cue == "jp" else (ROOT / a.cue)
    with ThreadPoolExecutor(a.jobs) as pool:
        done = list(pool.map(lambda s: shoot(cue, a.out.resolve(), s, known[s], a.every, a.start), a.scenes or known))
    failed = [s for s, code in done if code]
    print(f"{len(done) - len(failed)} of {len(done)} scenes in {a.out}" + (f", failed: {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
