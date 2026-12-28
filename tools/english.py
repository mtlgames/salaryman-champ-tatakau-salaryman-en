"""Put the English text and graphics into an unpacked TATASALA.BIN (docs/re/archive.md, docs/re/graphics.md)."""
import struct
from concurrent.futures import ProcessPoolExecutor

import arc
import gfx
import lz
import markers

SECTOR = 2048
OVERLAY = 0x5BDD0  # RAM address of entry 006
TOWER_BLOCK = 0x11F400  # RAM address of entry 005: the packed 005z, then the packed tower map
TOWER_LIMIT = 0x12EE00  # the next buffer
TILE_TABLE = 0x6B008  # RAM: the original packed map's place in entry 006, reused for the longer sprite table
TILE_ROOM = 2168

LUI, ADDIU, LW = 0x0F, 0x09, 0x23
A0, A1, V0 = 4, 5, 2


def text(_, row):
    """English of one script row; format-only rows ("%s%s") stay as they are."""
    return row["en"] or (row["jp"] if row["jp"].isascii() else "")


def imm(op, rs, rt, value):
    return op << 26 | rs << 21 | rt << 16 | value & 0xFFFF


def hi(address):
    return (address + 0x8000) >> 16


def swap(data, address, old, new):
    """Replace one instruction of entry 006, only if it is the one we expect."""
    at = address - OVERLAY
    have, = struct.unpack_from("<I", data, at)
    if have != old:
        raise ValueError(f"{address:06x}: {have:08x}, expected {old:08x}")
    struct.pack_into("<I", data, at, new)


def tower(entry6, block, cells):
    """Move the packed tower map behind the packed 005z block and give the tiles a longer sprite table.
    Returns (entry 006, entry 005)."""
    entry6, block = bytearray(entry6), block + bytes(-len(block) % 16)
    count = int(cells.max()) + 1
    if 2 * count > TILE_ROOM:
        raise ValueError(f"{count} tower tiles")
    at = TILE_TABLE - OVERLAY
    entry6[at:at + TILE_ROOM] = struct.pack(f"<{count}h", *range(count)).ljust(TILE_ROOM, b"\0")
    where = TOWER_BLOCK + len(block)
    find = [struct.unpack_from("<I", entry6, a - OVERLAY)[0] for a in range(0x5F000, 0x5F060, 4)]
    for old, new in ((imm(LUI, 0, A0, 7), imm(LUI, 0, A0, hi(where + 8))),
                     (imm(ADDIU, A0, A0, -0x4FF0), imm(ADDIU, A0, A0, where + 8)),
                     (imm(LUI, 0, A1, 7), imm(LUI, 0, A1, hi(where))),
                     (imm(LW, A1, A1, -0x4FF8), imm(LW, A1, A1, where))):
        if find.count(old) != 1:
            raise ValueError(f"tower map unpack: {old:08x} found {find.count(old)} times")
        swap(entry6, 0x5F000 + 4 * find.index(old), old, new)
    swap(entry6, 0x611EC, imm(LUI, 0, V0, 6), imm(LUI, 0, V0, hi(TILE_TABLE)))
    swap(entry6, 0x611F0, imm(ADDIU, V0, V0, -0x3350), imm(ADDIU, V0, V0, TILE_TABLE))
    entry5 = block + lz.compress(cells.astype("<i2").tobytes())
    if TOWER_BLOCK + len(entry5) > TOWER_LIMIT:
        raise ValueError(f"entry 005 is {len(entry5)} bytes")
    return bytes(entry6), entry5


def repack(entries):
    """The archive with every entry on its own sectors and a new table."""
    head, body = bytearray(SECTOR), bytearray()
    for i, data in enumerate(entries):
        struct.pack_into("<II", head, 8 * i, SECTOR + len(body), len(data) + -len(data) % SECTOR)
        body += data + bytes(-len(data) % SECTOR)
    return bytes(head + body)


def patch(archive):
    """Rewrite the archive in place."""
    markers.patch_archive(archive, text)
    data = archive.read_bytes()
    entries = [data[off:off + size] for off, size in arc.table(data)]
    made, cells, problems = gfx.entries()
    if problems:
        raise ValueError("\n".join(problems))
    packed = sorted(n for n in made if n.endswith("z"))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for name, block in zip(packed, pool.map(lz.compress, [made[n] for n in packed])):
            entries[int(name[:3])] = block
    for name in made.keys() - set(packed):
        entries[int(name)] = made[name]
    entries[6], entries[5] = tower(entries[6], entries[5], cells)
    archive.write_bytes(repack(entries))
