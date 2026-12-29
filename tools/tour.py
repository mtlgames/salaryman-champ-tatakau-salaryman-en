"""Shoot the debug scenes of one disc, several emulators at a time, each from a cold boot.

    python -X utf8 tools/tour.py CUE OUT [name ..] [--cases] [--play mash,slow] [--every 10] [--jobs 9] [--extra 0] [--fresh]

CUE: "jp" for the original disc, else a path (build/salaryman_en.cue). name: a scene of tools/debug/scenes.tsv, or a
scene@case of tools/debug/cases.tsv; with none named, all scenes. OUT/<name>/ holds the frames, run.log and log.txt, which
lists the sprites on screen at every shot (tools/debug/drawn.lua); tools/gfxcover.py and tools/qasheets.py read those.
--extra N runs the 27 minigames N frames longer than the scene list says (their end and the result screen).
--play adds runs of the minigames with tools/debug/play.lua pressing buttons, into OUT/<scene>@<style>/.
--cases adds the runs of cases.tsv. The cards they need: tools/debug/cards.py.
A run is skipped when OUT/<name>/done names the same settings and disc, so a stopped tour goes on, or another disc on which
everything the run read is the same (tools/runs.py), so a small fix repeats few runs; --fresh redoes all.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from runs import finish, holds

ROOT = Path(__file__).resolve().parents[1]
DEBUG = ROOT / "tools/debug"
JP = ROOT / "rom/Salaryman Champ - Tatakau Salaryman (Japan).cue"
RUN = [sys.executable, "-X", "utf8", str(ROOT / "tools/skillrun.py")]
GAME_FRAMES = 3400  # what scenes.tsv gives the minigames


def table(name):
    lines = (DEBUG / name).read_text(encoding="utf-8").splitlines()
    return [line.split("\t") for line in lines if line and not line.startswith("#")]


def cases():
    """{name: (frames, every, card, [Lua globals])}"""
    out = {}
    for name, frames, every, card, lua in table("cases.tsv"):
        stem, _, numbers = name.partition("*")
        each = [""]
        if numbers:
            spans = [part.split("-") for part in numbers.split(",")]
            each = [n for span in spans for n in range(int(span[0]), int(span[-1]) + 1)]
        for n in each:
            out[f"{stem}{n}"] = int(frames), int(every), card, [v.replace("*", str(n)) for v in lua.split(" ;; ") if v]
    return out


def arguments(card, lua):
    """emu.py arguments of a case."""
    out, names = [], {v.split("=")[0] for v in lua}
    if card == "none":
        lua = [*lua, "NOCARD=true"]
    elif card != "-":
        out += ["--sav", str(ROOT / f"work/saves/{card}.mcd")]
    for script, wanted in (("play.lua", "PLAY"), ("press.lua", "PRESS"), ("ranks.lua", "RANKSHIFT"),
                           ("swap.lua", "SWAP"), ("swap.lua", "SEED")):
        if wanted in names:
            out += ["--script", f"tools/debug/{script}"]
    for v in lua:
        out += ["--var", v]
    return out


def shoot(cue, out, name, frames, every, more, disc, settings):
    folder, scene = out / name, name.split("@")[0]
    done = folder / "done"
    if holds(done, disc, settings, cue.with_suffix(".bin")):
        return name, 0
    if folder.exists():
        shutil.rmtree(folder)  # a longer earlier run would leave its last frames behind
    folder.mkdir(parents=True)
    with open(folder / "run.log", "w", encoding="utf-8") as log:
        code = subprocess.run([*RUN, "emu.py", str(cue), "--out", str(folder), "--debugger", "--script",
                               "tools/debug/warp.lua", "--script", "tools/debug/drawn.lua", "--var", f"SCENE='{scene}'",
                               *more, "--frames", str(frames), "--shot-every", str(every)],
                              cwd=ROOT, stdout=log, stderr=log).returncode
    said = (folder / "log.txt").read_text(encoding="utf-8", errors="replace") if not code else ""
    if not code and f"SCENE_OK {scene} " not in said:
        code = 1
    if not code:
        finish(done, disc, settings, cue.with_suffix(".bin"), said)
    return name, code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cue")
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=9)
    ap.add_argument("--extra", type=int, default=0)
    ap.add_argument("--play", default="")
    ap.add_argument("--cases", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    known, special = {name: int(frames) for name, _, frames in table("scenes.tsv")}, cases()
    if bad := [s for s in a.names if s not in known and s not in special]:
        sys.exit(f"unknown {bad}")
    cue = JP if a.cue == "jp" else (ROOT / a.cue)
    with open(cue.with_suffix(".bin"), "rb") as f:
        disc = hashlib.file_digest(f, "sha1").hexdigest()
    runs = []  # name, frames, every, emulator arguments
    for name in a.names or known:
        if name in known:
            game = known[name] == GAME_FRAMES
            frames = known[name] + (a.extra if game else 0)
            runs.append((name, frames, a.every, []))
            for style in a.play.split(",") if a.play and game else []:
                runs.append((f"{name}@{style}", frames, a.every, arguments("-", [f"PLAY='{style}'"])))
    for name in special if a.cases else [n for n in a.names if n in special]:
        frames, every, card, lua = special[name]
        runs.append((name, frames, every, arguments(card, lua)))
    jobs = []
    for name, frames, every, more in runs:
        if a.cue != "jp":  # the original never changes
            more = [*more, "--script", "tools/debug/entries.lua"]
        used = [DEBUG / "warp.lua", DEBUG / "drawn.lua", *(ROOT / v for v in more if v.endswith(".lua"))]
        tools = hashlib.sha1(b"".join(p.read_bytes() for p in used)).hexdigest()
        cards = [hashlib.sha1(Path(v).read_bytes()).hexdigest() for v in more if v.endswith(".mcd")]
        settings = " ".join([tools, str(frames), str(every), *more, *cards])
        if a.fresh:
            (a.out / name / "done").unlink(missing_ok=True)
        jobs.append((cue, a.out.resolve(), name, frames, every, more, disc, settings))
    jobs.sort(key=lambda j: -j[3])  # the long ones first, so none is left running alone
    with ThreadPoolExecutor(a.jobs) as pool:
        done = list(pool.map(lambda j: shoot(*j), jobs))
    again = [j for j, (_, code) in zip(jobs, done) if code]  # one retry, alone
    failed = [name for name, code in (shoot(*j) for j in again) if code]
    print(f"{len(jobs) - len(failed)} of {len(jobs)} runs in {a.out}" + (f", failed: {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
