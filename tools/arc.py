"""TATASALA.BIN archive reader. `python -X utf8 tools/arc.py [list|extract OUT]`.

The file starts with a table of (byte offset, byte size) u32 LE pairs, sector aligned; the table ends at the
first entry's offset. Entries that hold such a table themselves are listed as nested (see docs/re/archive.md).
"""
import struct
import sys
from pathlib import Path

ARC = Path(__file__).resolve().parent.parent / "work/disc/tree/TATASALA.BIN"


def table(data):
    """[(offset, size)] of the table at the start of data, or None when it isn't one."""
    if len(data) < 8:
        return None
    first = struct.unpack_from("<I", data)[0]
    if not 8 <= first <= len(data) or first % 4:
        return None
    out, end = [], first
    for pos in range(0, first - 7, 8):
        off, size = struct.unpack_from("<II", data, pos)
        if off == 0 and size == 0:
            continue
        if off < end or off + size > len(data) or off % 4:
            return None
        out.append((off, size))
        end = off + size
    return out or None


def walk(data, prefix=""):
    """Yield (name, offset_in_parent, bytes) for every leaf entry."""
    for i, (off, size) in enumerate(table(data) or []):
        blob = data[off:off + size]
        name = f"{prefix}{i:03d}"
        if table(blob):
            yield from walk(blob, name + "_")
        else:
            yield name, off, blob


def kind(blob):
    head = blob[:8]
    if head[:4] == b"\x10\0\0\0" and head[4:8] in (b"\x08\0\0\0", b"\x09\0\0\0", b"\x02\0\0\0", b"\x03\0\0\0"):
        return "tim"
    if head[:4] == b"pQES":
        return "seq"
    if head[:4] == b"pBAV":
        return "vab"
    if head[:4] == b"\x41\0\0\0":
        return "tmd"
    return "?"


def main():
    data = ARC.read_bytes()
    out = Path(sys.argv[2]) if sys.argv[1:2] == ["extract"] else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    for name, _, blob in walk(data):
        if out:
            (out / f"{name}.{kind(blob).strip('?') or 'bin'}").write_bytes(blob)
        else:
            print(name, len(blob), kind(blob), blob[:16].hex(" ", 4))


if __name__ == "__main__":
    main()
