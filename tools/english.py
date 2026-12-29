"""Put the English text and graphics into an unpacked TATASALA.BIN (docs/re/archive.md, docs/re/graphics.md)."""
import struct
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import arc
import boxes
import gfx
import lz
import markers

ROOT = Path(__file__).resolve().parents[1]

SECTOR = 2048
OVERLAY = 0x5BDD0  # RAM address of entry 006
TOWER_BLOCK = 0x11F400  # RAM address of entry 005: the packed 005z, then the packed tower map
TOWER_LIMIT = 0x12EE00  # the next buffer
TILE_TABLE = 0x6B008  # RAM: the original packed map's place in entry 006, reused for the longer sprite table
TILE_ROOM = 2168

LUI, ADDIU, LW = 0x0F, 0x09, 0x23
A0, A1, V0 = 4, 5, 2

# The wedding speech (entry 125) replays each player's toast: six pieces slide past, each a fixed distance behind the
# one before, 1 px on two frames of three. The English pieces are up to 64 px wide where most originals were 24 to 48:
# wider distances, and seven frames of eight, so that the last piece still ends where the original's does.
SPEECH, SPEECH_AT = 125, 0x6B880
SPEECH_CODE = {  # RAM address: (original instruction, new one)
    0x6D500: (0x26D0FFD8, 0x26D0FFBE), 0x6D514: (0x26D0FFD8, 0x26D0FFBE),  # addiu s0, s6, -66 (was -40)
    0x6D640: (0x26D0FFD8, 0x26D0FFB8), 0x6D654: (0x26D0FFD8, 0x26D0FFB8),  # -72 (was -40)
    0x6D780: (0x26D0FFD4, 0x26D0FFB8), 0x6D794: (0x26D0FFD4, 0x26D0FFB8),  # -72 (was -44)
    0x6D8C0: (0x26D0FFC8, 0x26D0FFB8), 0x6D8D4: (0x26D0FFC8, 0x26D0FFB8),  # -72 (was -56)
    0x6DB08: (0x26C3FFC8, 0x26C3FFB8),  # addiu v1, s6, -72 (was -56)
    0x6DC30: (0x3C095555, 0x3C092000), 0x6DC34: (0x35295556, 0x35290000),  # frame / 8 (was / 3) by multiplying
    0x6DC94: (0x00031040, 0x000310C0), 0x6DC98: (0x00431021, 0),  # v0 = quotient * 8 (was * 3)
}


def text(_, row):
    """English of one script row; format-only rows ("%s%s") stay as they are."""
    return row["en"] or (row["jp"] if row["jp"].isascii() else "")


def imm(op, rs, rt, value):
    return op << 26 | rs << 21 | rt << 16 | value & 0xFFFF


def hi(address):
    return (address + 0x8000) >> 16


def swap(data, address, old, new, writes):
    """Replace one instruction of entry 006, only if it is the one we expect."""
    at = address - OVERLAY
    have, = struct.unpack_from("<I", data, at)
    if have != old:
        raise ValueError(f"{address:06x}: {have:08x}, expected {old:08x}")
    struct.pack_into("<I", data, at, new)
    writes.append((6, at, struct.pack("<I", old), struct.pack("<I", new), f"tower@{address:x}"))


def speech(entry):
    """(entry 125 with SPEECH_CODE, the writes)."""
    data, writes = bytearray(entry), []
    for address, (old, new) in SPEECH_CODE.items():
        at = address - SPEECH_AT
        have, = struct.unpack_from("<I", data, at)
        if have != old:
            raise ValueError(f"{address:06x}: {have:08x}, expected {old:08x}")
        struct.pack_into("<I", data, at, new)
        writes.append((SPEECH, at, struct.pack("<I", old), struct.pack("<I", new), f"speech@{address:x}"))
    return bytes(data), writes


def tower(entry6, block, cells):
    """Move the packed tower map behind the packed 005z block and give the tiles a longer sprite table.
    Returns (entry 006, entry 005, the writes into entry 006)."""
    writes = []
    entry6, block = bytearray(entry6), block + bytes(-len(block) % 16)
    count = int(cells.max()) + 1
    if 2 * count > TILE_ROOM:
        raise ValueError(f"{count} tower tiles")
    at = TILE_TABLE - OVERLAY
    table = struct.pack(f"<{count}h", *range(count)).ljust(TILE_ROOM, b"\0")
    writes.append((6, at, bytes(entry6[at:at + TILE_ROOM]), table, "tower tile table"))
    entry6[at:at + TILE_ROOM] = table
    where = TOWER_BLOCK + len(block)
    find = [struct.unpack_from("<I", entry6, a - OVERLAY)[0] for a in range(0x5F000, 0x5F060, 4)]
    for old, new in ((imm(LUI, 0, A0, 7), imm(LUI, 0, A0, hi(where + 8))),
                     (imm(ADDIU, A0, A0, -0x4FF0), imm(ADDIU, A0, A0, where + 8)),
                     (imm(LUI, 0, A1, 7), imm(LUI, 0, A1, hi(where))),
                     (imm(LW, A1, A1, -0x4FF8), imm(LW, A1, A1, where))):
        if find.count(old) != 1:
            raise ValueError(f"tower map unpack: {old:08x} found {find.count(old)} times")
        swap(entry6, 0x5F000 + 4 * find.index(old), old, new, writes)
    swap(entry6, 0x611EC, imm(LUI, 0, V0, 6), imm(LUI, 0, V0, hi(TILE_TABLE)), writes)
    swap(entry6, 0x611F0, imm(ADDIU, V0, V0, -0x3350), imm(ADDIU, V0, V0, TILE_TABLE), writes)
    entry5 = block + lz.compress(cells.astype("<i2").tobytes())
    if TOWER_BLOCK + len(entry5) + -len(entry5) % SECTOR > TOWER_LIMIT:  # the read is whole sectors
        raise ValueError(f"entry 005 is {len(entry5)} bytes")
    return bytes(entry6), entry5, writes


def repack(entries):
    """The archive with every entry on its own sectors and a new table."""
    head, body = bytearray(SECTOR), bytearray()
    for i, data in enumerate(entries):
        struct.pack_into("<II", head, 8 * i, SECTOR + len(body), len(data) + -len(data) % SECTOR)
        body += data + bytes(-len(data) % SECTOR)
    return bytes(head + body)


def box_problems(values, shots=True):
    """boxes.py on the fields as the disc holds them (markers.widths: stored line breaks, widest substitutions).
    values: {id: English}. shots=False: don't ask for the measuring shots, which a fresh clone lacks."""
    rows = [list(map(str, row)) for row in markers.widths(values)]
    said = boxes.problems(rows, boxes.read_tsv(ROOT / "docs/boxes.tsv", 4), ROOT)
    return [p for p in said if shots or "no shot file" not in p]


def table_writes(original, made, block, tables, cells):
    """[(entry, offset, original bytes, new bytes, writer)] for everything written into the layout and code tables."""
    spans = [(6, start, 8 * (len(items) + 1), made["006"], "title layout")
             for start, items in gfx.title_lists(original[6])]
    for name, (table, offset, stride, slots, *_) in gfx.RANK_TABLES.items():
        spans += [(int(table), offset + stride * rank, 2 * slots, made[table], f"rank {name}") for rank in range(73)]
    spans += [(20, 0x0C + 12 * slot, 2, made["020"], "game over") for slot in range(len(gfx.GAME_OVER))]
    out = [(e, at, original[e][at:at + size], new[at:at + size], writer) for e, at, size, new, writer in spans]
    return out + tower(made["006"], block, cells)[2]


def write_log(folder, writes):
    """One NNN.txt per entry, in romdiff.py's --writes format."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.txt"):
        old.unlink()
    for entry in sorted({w[0] for w in writes}):
        lines = [f"{at:X} {old.hex()} {new.hex()} {writer}\n" for e, at, old, new, writer in writes if e == entry]
        (folder / f"{entry:03d}.txt").write_text("".join(lines), encoding="utf-8", newline="\n")


def patch(archive, log=None, shots=True):
    """Rewrite the archive in place. log: folder for the write logs."""
    wide = box_problems({row["id"]: text(i, row) for _, i, row in markers.scripts()}, shots)
    if wide:
        raise ValueError("\n".join(wide))
    data = archive.read_bytes()
    original = [data[off:off + size] for off, size in arc.table(data)]
    made, cells, problems = gfx.entries(archive=archive)  # drawn from this archive while it is still original
    if problems:
        raise ValueError("\n".join(problems))
    writes = []
    markers.patch_archive(archive, text, writes)
    data = archive.read_bytes()
    entries = [data[off:off + size] for off, size in arc.table(data)]
    packed = sorted(n for n in made if n.endswith("z"))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for name, block in zip(packed, pool.map(lz.compress, [made[n] for n in packed])):
            entries[int(name[:3])] = block
    for name in made.keys() - set(packed):
        entries[int(name)] = made[name]
    block = entries[5]
    entries[6], entries[5], _ = tower(entries[6], block, cells)
    entries[SPEECH], moved = speech(entries[SPEECH])
    archive.write_bytes(repack(entries))
    if log:
        write_log(log, writes + moved + table_writes(original, made, block, gfx.RANK_TABLES, cells))
