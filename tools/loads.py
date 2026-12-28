"""Where the game loads each archive entry, from a warp to every debug scene (tools/debug/unpacks.lua).

    python -X utf8 tools/loads.py      writes docs/loads.tsv (entry, load address, scenes); verify.py reads it

Runs the original disc: the addresses are the game's code, which the English build leaves alone."""
import csv
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/loads"
READ = re.compile(r"READ f\d+ entry (\d+) dst=([0-9a-f]{8})")


def scene(row):
    name, _, frames = row
    out = OUT / name
    subprocess.run([sys.executable, "-X", "utf8", "tools/skillrun.py", "emu.py", str(build.ORIGINAL.with_suffix(".cue")),
                    "--out", str(out), "--debugger", "--script", "tools/debug/warp.lua", "--var", f"SCENE='{name}'",
                    "--script", "tools/debug/unpacks.lua", "--frames", frames], cwd=ROOT, stdout=subprocess.DEVNULL,
                   stderr=subprocess.STDOUT, timeout=600)
    found = {(int(n), int(a, 16)) for log in out.rglob("*") if log.suffix in (".txt", ".log")
             for n, a in READ.findall(log.read_text(encoding="utf-8", errors="replace"))}
    print(name, len(found), flush=True)
    return name, found


def main():
    lines = (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
    rows = [r for r in csv.reader(lines, delimiter="\t") if r and not r[0].startswith("#")]
    with ThreadPoolExecutor(8) as pool:
        where = {}
        for name, found in pool.map(scene, rows):
            for read in found:
                where.setdefault(read, []).append(name)
    table = ROOT / "docs/loads.tsv"
    table.write_text("# entry\tload address\tscenes: every read seen by tools/loads.py over tools/debug/scenes.tsv\n" +
                     "".join(f"{n:03d}\t{a:08x}\t{','.join(names)}\n" for (n, a), names in sorted(where.items())),
                     encoding="utf-8", newline="\n")
    print(f"{len({n for n, _ in where})} entries, {len(where)} rows")


if __name__ == "__main__":
    main()
