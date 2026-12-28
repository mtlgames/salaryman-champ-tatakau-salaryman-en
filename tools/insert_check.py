"""Phase 7 check: the English disc is built from the current text and art, and nothing else on it changed.

    python -X utf8 tools/insert_check.py

1. translate_check.py (text lint with control codes and widths, graphics, movie, story review), the fast tests, and
   docs/polish.md fully ticked.
2. build.py --english, then both discs are unpacked and compared: only TATASALA.BIN and OPENING.STR may differ; in
   TATASALA.BIN only the entries the build patches, and in the code and table entries only the listed byte ranges
   (romdiff.py); in the movie no audio sector and no sector header.
3. Every script field and every redrawn sprite block on the disc is what script/ and gfx/ say now.
"""
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import arc
import build
import english
import gfx
import lz
import markers

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
QUIZ_BASE = 0x8006B880  # load address of entry 165 (tools/quiz.asm)


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode == 0


def sources():
    steps = {"translate_check": ["tools/translate_check.py"], "tests": ["-m", "pytest", "-q", "-m", "not slow", "tests"]}
    problems = [f"{name} failed" for name, step in steps.items() if not run(*step)]
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    return problems + [f"docs/polish.md: not ticked: {line[6:80]}" for line in polish if line.startswith("- [ ]")]


def unpack(cue, into):
    into.mkdir()
    subprocess.run([build.TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", cue], cwd=into, check=True,
                   stdout=subprocess.DEVNULL)
    return {p.name: p for p in (into / "tree").iterdir()}


def entries(path):
    data = path.read_bytes()
    return [data[off:off + size] for off, size in arc.table(data)]


def asm_ranges(size, folder):
    """Every byte quiz.asm can write in entry 165: assembled onto all 00 and onto all FF."""
    touched = set()
    (folder / "latin.bin").write_bytes(markers.font())
    for fill in (0, 0xFF):
        (folder / "165.bin").write_bytes(bytes([fill]) * size)
        subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/quiz.asm", "-erroronwarning"], cwd=folder, check=True)
        touched |= {i for i, byte in enumerate((folder / "165.bin").read_bytes()) if byte != fill}
    return {(i, 1) for i in touched}


def allowed(original, folder):
    """{entry: {(offset, length)}} for the entries that hold code or tables: the only bytes the build may change."""
    out = {29: set(), 165: asm_ranges(len(original[165]), folder)}
    for entry, i, row in markers.scripts():
        out[entry].add(markers.field(i, row))
    for _, table, offset, stride, slots, *_ in ((n, int(s[0]), *s[1:]) for n, s in gfx.RANK_TABLES.items()):
        out.setdefault(table, set()).update((offset + stride * rank, 2 * slots) for rank in range(73))
    out[20] = {(0x0C + 12 * slot, 2) for slot in range(len(gfx.GAME_OVER))}
    six = {(english.TILE_TABLE - english.OVERLAY, english.TILE_ROOM)}
    six |= {(start, 8 * (len(items) + 1)) for start, items in gfx.title_lists(original[6])}
    unpack_old = {english.imm(english.LUI, 0, english.A0, 7), english.imm(english.ADDIU, english.A0, english.A0, -0x4FF0),
                  english.imm(english.LUI, 0, english.A1, 7), english.imm(english.LW, english.A1, english.A1, -0x4FF8)}
    words = [a - english.OVERLAY for a in range(0x5F000, 0x5F060, 4)
             if struct.unpack_from("<I", original[6], a - english.OVERLAY)[0] in unpack_old]
    assert len(words) == 4, "the tower map unpack instructions"
    out[6] = six | {(at, 4) for at in [*words, 0x611EC - english.OVERLAY, 0x611F0 - english.OVERLAY]}
    return out


def art_entries():
    return {int(name[:3]) for name in gfx.blocks()} | {5}


def archive(original, built, folder):
    if len(original) != len(built):
        return [f"TATASALA.BIN: {len(built)} entries, was {len(original)}"]
    ranges = allowed(original, folder)
    problems = [f"entry {n:03d}: changed, the build has no business there" for n, (a, b) in enumerate(zip(original, built))
                if a != b and n not in ranges and n not in art_entries()]
    for n, spans in sorted(ranges.items()):
        if len(original[n]) != len(built[n]):
            problems.append(f"entry {n:03d}: size changed")
            continue
        (folder / "old").write_bytes(original[n])
        (folder / "new").write_bytes(built[n])
        said = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/romdiff.py", folder / "old", folder / "new",
                               *[f"{at:X}-{at + size - 1:X}" for at, size in sorted(spans)]], capture_output=True, text=True)
        if said.returncode:
            problems.append(f"entry {n:03d}: {(said.stdout + said.stderr).strip()[:400]}")
    return problems


def text_and_art(built):
    problems = []
    for entry, i, row in markers.scripts():
        at, size = markers.field(i, row)
        if built[entry][at:at + size] != markers.encode(row, english.text(i, row)).ljust(size, b"\0"):
            problems.append(f"{row['id']}: the disc does not hold the script's English")
    made, _, notes = gfx.entries()
    problems += notes
    for name, data in made.items():
        number = int(name[:3])
        if name.endswith("z"):
            if lz.decompress(built[number])[0][:len(data)] != data:
                problems.append(f"{name}: the disc does not hold the current drawing")
        elif number != 6 and built[number] != data:  # 006 also carries the tower patch; its ranges are checked above
            problems.append(f"{name}: the disc does not hold the current table")
    for start, items in gfx.title_lists(made["006"]):
        span = slice(start, start + 8 * (len(items) + 1))
        if built[6][span] != made["006"][span]:
            problems.append(f"006: title layout at {start:x} is not the current one")
    return problems


def movie(original, built, current):
    old, new = original.read_bytes(), built.read_bytes()
    problems = [] if new == current.read_bytes() else ["OPENING.STR: not the current work/movie build"]
    if len(old) != len(new):
        return problems + ["OPENING.STR: size changed"]
    for at in range(0, len(old), 2336):
        a, b = old[at:at + 2336], new[at:at + 2336]
        if a != b and (a[:8] != b[:8] or a[2] & 0x04):
            return problems + [f"OPENING.STR: sector {at // 2336}: header or audio changed"]
    return problems


def disc():
    build.rebuild(BUILD, english=True)
    with TemporaryDirectory(dir=BUILD) as temp:
        temp = Path(temp)
        old = unpack(build.ORIGINAL.with_suffix(".cue"), temp / "original")
        new = unpack(BUILD / build.CUE, temp / "built")
        if old.keys() != new.keys():
            return [f"files on the disc differ: {sorted(old.keys() ^ new.keys())}"]
        problems = [f"{name}: changed" for name in sorted(old) if name not in ("TATASALA.BIN", "OPENING.STR")
                    and old[name].read_bytes() != new[name].read_bytes()]
        original, built = entries(old["TATASALA.BIN"]), entries(new["TATASALA.BIN"])
        problems += archive(original, built, temp)
        problems += movie(old["OPENING.STR"], new["OPENING.STR"], ROOT / "work/movie/OPENING.STR")
        return problems + text_and_art(built)


def main():
    problems = sources()
    if not problems:  # a disc from text that fails its own checks proves nothing
        problems = disc()
    print("\n".join(problems[:60]))
    print(f"insert check: {len(problems)} problems")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
