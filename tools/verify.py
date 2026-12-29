"""What a patched TATASALA.BIN must be, against the original. insert_check.py runs it on the built disc (phase 7) and on
a temporary patched archive (pre-commit hook).

- the archive table: every entry in its own slot, sectors back to back, the file covered exactly;
- only the entries the build patches changed; in code and table entries only the allowed ranges, and every changed byte
  backed by a logged write whose original and new bytes are really there (romdiff.py);
- the quiz engine: the assembled instructions and the font are in entry 165, its hooks replaced the expected bytes, no
  branch lands in what they overwrote, nothing still points at the old rank array;
- the results tower: the MIPS references decoded, the tile table and the packed map compared cell by cell;
- every grown entry still fits its load buffer (docs/loads.tsv);
- script fields and drawings are the current ones, every line fits its box, and jp_left.py finds no Japanese in the
  EXE and the overlays beyond docs/jp_known.tsv.
"""
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import english
import gfx
import lz
import markers

ROOT = Path(__file__).resolve().parents[1]
SECTOR = english.SECTOR
BASE = 0x6B880  # load address of the overlays, entry 165 among them (KUSEG, tools/quiz.asm)
QUIZ = 165
FONT_AT, OLD_RANKS = 0x6B24, 803  # entry 165: the font sits where the 73 x 11 byte rank array was
RETIRED = (0x5B38, 0x6020 + 0x208)  # entry 165: the old two-byte converter, now rank names and draw_pair
DEAD = (0x4E6C, 0x4EC8)  # entry 165: skipped since the hook at 0x4E54 jumps past it; nothing may branch in
OLD_TILES = 0x5CCB0  # RAM: the tower's original tile table
UNPACK_BUFFER = 0x17D000


def table(data):
    """The raw slots of the archive table (arc.table drops the empty ones and with them the numbering)."""
    return [struct.unpack_from("<II", data, 8 * i) for i in range(SECTOR // 8)]


def entries(data):
    """[bytes] by the game's entry number; an empty slot gives b""."""
    slots = table(data)
    last = max((i for i, slot in enumerate(slots) if slot != (0, 0)), default=-1)
    return [data[off:off + size] for off, size in slots[:last + 1]]


def layout(original, built):
    problems, end = [], SECTOR
    for i, (old, (off, size)) in enumerate(zip(table(original), table(built))):
        if (old == (0, 0)) != ((off, size) == (0, 0)):
            problems.append(f"table slot {i}: {'used' if old == (0, 0) else 'empty'}, unlike the original")
        elif (off, size) != (0, 0):
            if off != end or size % SECTOR:
                problems.append(f"table slot {i}: offset {off:#x} size {size:#x}, expected sectors from {end:#x}")
            end = off + size
    if end != len(built):
        problems.append(f"the table covers {end:#x} bytes of {len(built):#x}")
    return problems


def allowed(original, spans):
    """{entry: {(offset, length)}} for the entries that hold code or tables: the only bytes the build may change.
    spans: what quiz.asm writes (markers.asm_writes). Worked out here, not taken from the build's log."""
    out = {29: set(), QUIZ: {(at, len(new)) for at, new in spans}}
    for entry, i, row in markers.scripts():
        out[entry].add(markers.field(i, row))
    for name, (number, offset, stride, slots, *_) in gfx.RANK_TABLES.items():
        out.setdefault(int(number), set()).update((offset + stride * rank, 2 * slots) for rank in range(73))
    out[20] = {(0x0C + 12 * slot, 2) for slot in range(len(gfx.GAME_OVER))}
    out[english.SPEECH] = {(at - english.SPEECH_AT, 4) for at in english.SPEECH_CODE}
    six = {(english.TILE_TABLE - english.OVERLAY, english.TILE_ROOM)}
    six |= {(start, 8 * (len(items) + 1)) for start, items in gfx.title_lists(original[6])}
    out[6] = six | {(at, 4) for at in [*unpack_sites(original[6]), 0x611EC - english.OVERLAY, 0x611F0 - english.OVERLAY]}
    return out


def art_entries():
    return {int(name[:3]) for name in gfx.blocks()} | {5}


def romdiff(folder, old, new, *args):
    (folder / "old").write_bytes(old)
    (folder / "new").write_bytes(new)
    said = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/romdiff.py", folder / "old", folder / "new",
                           *args], capture_output=True, text=True)
    return (said.stdout + said.stderr).strip()[:400] if said.returncode else ""


def ranges(original, built, spans, folder):
    """Nothing changed outside the entries and byte ranges the build has business with."""
    if len(original) != len(built):
        return [f"TATASALA.BIN: {len(built)} entries, was {len(original)}"]
    permitted = allowed(original, spans)
    problems = [f"entry {n:03d}: changed, the build has no business there" for n, (a, b) in enumerate(zip(original, built))
                if a != b and n not in permitted and n not in art_entries()]
    for n, inside in sorted(permitted.items()):
        if len(original[n]) != len(built[n]):
            problems.append(f"entry {n:03d}: size changed")
            continue
        said = romdiff(folder, original[n], built[n], *[f"{at:X}-{at + size - 1:X}" for at, size in sorted(inside)])
        if said:
            problems.append(f"entry {n:03d}: {said}")
    return problems


def written(original, built, logs, folder):
    """The build's write logs against both archives (romdiff.py --writes)."""
    problems = []
    for n in sorted(allowed_numbers()):
        log = logs / f"{n:03d}.txt"
        if not log.is_file():
            problems.append(f"entry {n:03d}: no write log")
        elif said := romdiff(folder, original[n], built[n], "--writes", log):
            problems.append(f"entry {n:03d} writes: {said}")
    return problems


def allowed_numbers():
    return {6, 20, 29, english.SPEECH, QUIZ,*(int(spec[0]) for spec in gfx.RANK_TABLES.values())}


# ---- MIPS ------------------------------------------------------------------------------------------------------------

def words(data):
    return struct.unpack(f"<{len(data) // 4}I", data[:len(data) // 4 * 4])


def signed(value):
    return (value & 0xFFFF) - (0x10000 if value & 0x8000 else 0)


def branch_target(word, at):
    """Where the jump or branch at overlay offset `at` goes, as an overlay offset; None for any other instruction."""
    op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
    if op in (2, 3):
        return ((word & 0x3FFFFFF) << 2) - (BASE & 0x0FFFFFFF)
    if op in (4, 5, 20, 21) or op in (6, 7, 22, 23) and not rt or op == 1 and rt in (0, 1, 16, 17) or op == 17 and rs == 8:
        return at + 4 + 4 * signed(word)
    return None


def address(word_lui, word_low):
    """The address a lui and the addiu, ori, load or store that completes it build."""
    low = word_low & 0xFFFF if word_low >> 26 == 0x0D else signed(word_low)
    return ((word_lui & 0xFFFF) << 16) + low


def references(data):
    """{(offset, address)}: every lui with a later use of its register, and every aligned word that is a pointer."""
    code, out = words(data), set()
    for i, word in enumerate(code):
        out.add((4 * i, word & 0x1FFFFFFF))
        if word >> 26 != 0x0F:
            continue
        register = word >> 16 & 31
        for j in range(i + 1, min(i + 17, len(code))):
            low = code[j]
            op, rs, rt = low >> 26, low >> 21 & 31, low >> 16 & 31
            if rs == register and (op in (0x09, 0x0D) or 0x20 <= op <= 0x2E):
                out.add((4 * j, address(word, low) & 0x1FFFFFFF))
            if op in (0x09, 0x0D, 0x0F, *range(0x20, 0x27)) and rt == register:
                break
    return out


# ---- the quiz engine -------------------------------------------------------------------------------------------------

def engine(original, built, spans):
    """original, built: entry 165."""
    problems = []
    for at, new in spans:
        if built[at:at + len(new)] != new:
            problems.append(f"entry 165 at {at:#x}: not the assembled quiz.asm")
        if at not in markers.HOOKS or not markers.original_holds(original, at, len(new), markers.HOOKS[at]):
            problems.append(f"entry 165 at {at:#x}: the hook does not replace the expected original bytes")
    if sorted(at for at, _ in spans) != sorted(markers.HOOKS):
        problems.append("quiz.asm does not write exactly the known hook sites")
    font = markers.font()
    if built[FONT_AT:FONT_AT + len(font)] != font:
        problems.append("entry 165: the font is not the current one")
    covered = [(at, at + len(new)) for at, new in spans]
    gone = [range(*RETIRED), range(*DEAD)]  # code that never runs again
    for i, word in enumerate(words(original)):
        at = 4 * i
        target = branch_target(word, at)
        if target is None or any(at in r for r in gone) or any(a <= at < b for a, b in covered):
            continue
        # a branch to the first instruction of a hook runs the hook; into its middle, or into dead code, it breaks
        if any(target in r for r in gone) or any(a < target < b for a, b in covered):
            problems.append(f"entry 165 at {at:#x}: branches into the overwritten {target:#x}")
    old = range(BASE + FONT_AT, BASE + FONT_AT + OLD_RANKS)
    problems += [f"entry 165 at {at:#x}: still refers to the old rank array ({to:#x})"
                 for at, to in sorted(references(built)) if to in old]
    return problems


# ---- the results tower -----------------------------------------------------------------------------------------------

def unpack_sites(entry6):
    """Offsets in the original entry 006 of lui a0, addiu a0, lui a1, lw a1: the call that unpacks the tower map."""
    lui, addiu, a0, a1 = english.LUI, english.ADDIU, english.A0, english.A1
    old = (english.imm(lui, 0, a0, 7), english.imm(addiu, a0, a0, -0x4FF0), english.imm(lui, 0, a1, 7),
           english.imm(english.LW, a1, a1, -0x4FF8))
    near = range(0x5F000 - english.OVERLAY, 0x5F060 - english.OVERLAY, 4)
    found = [[at for at in near if struct.unpack_from("<I", entry6, at)[0] == word] for word in old]
    if any(len(sites) != 1 for sites in found):
        raise ValueError("the tower map unpack instructions are not where they were")
    return [sites[0] for sites in found]


def decoded(entry6, lui_at, low_at, op, register):
    """The address built by the two instructions, or None if they are no longer that pair."""
    high, low = (struct.unpack_from("<I", entry6, at)[0] for at in (lui_at, low_at))
    pair = high >> 16 == english.LUI << 10 | register and low >> 16 == op << 10 | register << 5 | register
    return address(high, low) if pair else None


def tower(original, built, block, cells):
    """original: entry 006; built: (entry 006, entry 005); block, cells: gfx.entries()' 005z and map."""
    entry6, entry5 = built
    at = (8 + struct.unpack_from("<I", entry5, 4)[0] + 15) & ~15
    where = english.TOWER_BLOCK + at
    a0_high, a0_low, a1_high, a1_low = unpack_sites(original)
    problems = []
    for name, sites, op, register, want in (
            ("map data", (a0_high, a0_low), english.ADDIU, english.A0, where + 8),
            ("map size", (a1_high, a1_low), english.LW, english.A1, where),
            ("tile table", (0x611EC - english.OVERLAY, 0x611F0 - english.OVERLAY), english.ADDIU, english.V0,
             english.TILE_TABLE)):
        got = decoded(entry6, *sites, op, register)
        if got != want:
            problems.append(f"tower: the {name} reference gives {got and hex(got)}, not {want:#x}")
    problems += [f"tower: entry 006 at {a:#x} still refers to the old tile table"
                 for a, to in sorted(references(entry6)) if to == OLD_TILES]
    if lz.decompress(entry5)[0] != block:
        problems.append("tower: entry 005's first block is not the current drawing")
    try:
        packed = lz.decompress(entry5[at:])[0]
    except ValueError as error:
        return problems + [f"tower: no packed map behind the block ({error})"]
    if packed != cells.astype("<i2").tobytes():
        problems.append("tower: the packed map is not the current one")
    count = int(cells.max()) + 1
    if int(cells.min()) < 0 or count > len(gfx.Block(block).sprites):
        problems.append("tower: a map cell names a tile that does not exist")
    start = english.TILE_TABLE - english.OVERLAY
    if entry6[start:start + english.TILE_ROOM] != struct.pack(f"<{count}h", *range(count)).ljust(english.TILE_ROOM, b"\0"):
        problems.append("tower: the tile table is wrong")
    return problems


# ---- sizes, text, drawings -------------------------------------------------------------------------------------------

def load_addresses():
    """{entry: {RAM address it is read to: {scenes}}} from docs/loads.tsv (tools/loads.py)."""
    loads = {}
    for line in (ROOT / "docs/loads.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            number, at, scenes = line.split("\t")
            loads.setdefault(int(number), {})[int(at, 16) & 0x1FFFFF] = set(scenes.split(","))
    return loads


def overlays():
    """The entries that are code or layout tables: read to the address of an overlay."""
    return sorted(n for n, at in load_addresses().items() if at.keys() & {english.OVERLAY, BASE})


def buffers(original, built):
    """A grown entry is read in whole sectors into a fixed buffer. It must end before the next buffer that any scene
    reading it also uses (the unpack buffer at the latest)."""
    loads = load_addresses()
    problems = []
    for n, (old, new) in enumerate(zip(original, built)):
        if len(new) <= len(old):
            continue
        if n not in loads:
            problems.append(f"entry {n:03d}: grew, and docs/loads.tsv does not say where it is loaded")
        for at, scenes in sorted(loads.get(n, {}).items()):
            used = [s for other in loads.values() for s, there in other.items() if there & scenes]
            room = min((s for s in [*used, UNPACK_BUFFER] if s > at), default=0x200000) - at
            if len(new) > room:
                problems.append(f"entry {n:03d}: {len(new):#x} bytes read into {at:#x}, room for {room:#x}")
    return problems


def text_and_art(built, made):
    problems = []
    for entry, i, row in markers.scripts():
        at, size = markers.field(i, row)
        if built[entry][at:at + size] != markers.encode(row, english.text(i, row)).ljust(size, b"\0"):
            problems.append(f"{row['id']}: the disc does not hold the script's English")
    for name, data in made.items():
        number = int(name[:3])
        if name.endswith("z"):
            if lz.decompress(built[number])[0] != data:
                problems.append(f"{name}: the disc does not hold the current drawing")
        elif number != 6 and built[number] != data:  # 006 also carries the tower patch
            problems.append(f"{name}: the disc does not hold the current table")
    for start, items in gfx.title_lists(made["006"]):
        span = slice(start, start + 8 * (len(items) + 1))
        if built[6][span] != made["006"][span]:
            problems.append(f"006: title layout at {start:x} is not the current one")
    return problems


def untouched_sprites(original, built):
    """A sprite with no row in gfx/ decodes as in the original. Doesn't go through the redraw code."""
    problems = []
    drawn = gfx.covered()
    for name in gfx.blocks():
        number = int(name[:3])
        old, new = (gfx.Block(lz.decompress(side[number])[0]) for side in (original, built))
        redrawn = drawn.get(name, set())
        for i, sprite in enumerate(old.sprites):
            if i in redrawn:
                continue
            other = new.sprites[i] if i < len(new.sprites) else None
            if (other is None or (other.x, other.y, other.palette) != (sprite.x, sprite.y, sprite.palette)
                    or not np.array_equal(other.pixels, sprite.pixels) or new.colours(other) != old.colours(sprite)):
                problems.append(f"{name} sprite {i}: changed, and no row in gfx/ redraws it")
    return problems


def japanese(files, folder):
    """jp_left.py on each {name: bytes}. docs/jp_known.tsv lists what is not text: file, offset, the bytes there, why.
    A row counts only while the file still holds those bytes."""
    rows = [line.split("\t") for line in (ROOT / "docs/jp_known.tsv").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    problems = []
    for name, data in files.items():
        known = [off for file, off, held, reason in rows if file == name and reason
                 and data[int(off, 16):int(off, 16) + len(held) // 2].hex() == held]
        (folder / name).write_bytes(data)
        (folder / "known").write_text("".join(f"{off}\n" for off in known), encoding="utf-8")
        said = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/jp_left.py", folder / name, "--sjis",
                               "--limit", "0", "--known", folder / "known"], capture_output=True, text=True,
                              encoding="utf-8")
        if said.returncode:
            hits = [line for line in (said.stdout + said.stderr).splitlines() if line.startswith(("0x", "Trace"))]
            problems.append(f"{name}: {len(hits)} Japanese runs, first: {'; '.join(hits[:3]) or said.stderr[-300:]}")
    return problems


def archive(original_data, built_data, logs, exe, shots=True):
    """Every check on a patched TATASALA.BIN. logs: the build's write logs; exe: the EXE on the same disc."""
    problems = layout(original_data, built_data)
    if problems:
        return problems
    original, built = entries(original_data), entries(built_data)
    with TemporaryDirectory() as folder:
        folder = Path(folder)
        source = folder / "original.bin"
        source.write_bytes(original_data)
        made, cells, notes = gfx.entries(archive=source)
        problems += notes + untouched_sprites(original, built)
        spans = markers.asm_writes(len(original[QUIZ]), folder)
        problems += ranges(original, built, spans, folder)
        problems += written(original, built, logs, folder)
        problems += engine(original[QUIZ], built[QUIZ], spans)
        problems += tower(original[6], (built[6], built[5]), made["005z"], cells)
        problems += buffers(original, built)
        problems += text_and_art(built, made)
        problems += english.box_problems({row["id"]: english.text(i, row) for _, i, row in markers.scripts()}, shots)
        files = {"SLPM_868.20": exe.read_bytes(), **{f"{n:03d}.bin": built[n] for n in overlays()}}
        problems += japanese(files, folder)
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
