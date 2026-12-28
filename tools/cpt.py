"""CPT sprite blocks (docs/re/graphics.md).

    python -X utf8 tools/cpt.py render OUT [name..]   sprites of work/unpacked/*.bin, one PNG sheet per block
    python -X utf8 tools/cpt.py list name             sprite table of one block

A block is a chain of chunks, each headed: 4-byte tag, u32 0, u32 data offset (from the block start), u32 data
size. CPT = 4bpp pixels; CPL = 16-byte sub-header, then 16-colour 15-bit palettes; CDT = u32 count, u32 count,
u32, u32, then 80-byte sprite records starting u16 width, u16 height, s16 x, s16 y, u32 pixel offset; ANM = ; EOF.
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
TAGS = (b"CPT\0", b"CPL\0", b"CDT\0", b"ANM\0", b"MID\0", b"EOF\0")


def chunks(data):
    """{tag: (offset, size)} of a block, or {} when data isn't one."""
    if data[:4] != b"CPT\0":
        return {}
    out, pos = {}, 0
    while data[pos:pos + 4] in TAGS:
        tag = data[pos:pos + 4]
        off, size = struct.unpack_from("<II", data, pos + 8)
        out[tag[:3].decode()] = (off, size)
        # the next header is the first tag at or after this chunk's data, 16-byte aligned
        nxt = (off + size + 15) & ~15
        if tag == b"EOF\0" or nxt <= pos:
            break
        found = next((p for p in range((off + size) & ~15, len(data) - 15, 16) if data[p:p + 4] in TAGS), None)
        if found is None or found <= pos:
            break
        pos = found
    return out


def sprites(data):
    """[(width, height, x, y, offset in the CPT pixels)]"""
    c = chunks(data)
    if "CDT" not in c or "CPT" not in c:
        return []
    off = c["CDT"][0]
    count = struct.unpack_from("<I", data, off)[0]
    return [struct.unpack_from("<HHhhI", data, off + 16 + 80 * i) for i in range(count)]


def clut_ids(data):
    """Palette number of each sprite (record offset 12; the game can still draw it with another one)."""
    off = chunks(data)["CDT"][0]
    return [struct.unpack_from("<H", data, off + 28 + 80 * i)[0] for i in range(len(sprites(data)))]


def palettes(data):
    c = chunks(data)
    if "CPL" not in c:
        return []
    off, size = c["CPL"]
    out = []
    for p in range(off + 16, off + size - 31, 32):
        cols = struct.unpack_from("<16H", data, p)
        out.append([tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) for v in cols])
    return out


WIDE = 256  # the loader (EXE 0x80028A3C) splits a sprite this wide into two halves


def image(data, sprite, palette=None):
    w, h = sprite[0], sprite[1]
    start = chunks(data)["CPT"][0] + sprite[4]
    raw = data[start:start + w * h // 2]
    idx = bytearray()
    for b in raw:
        idx.append(b & 15)
        idx.append(b >> 4)
    idx = bytes(idx[:w * h]).ljust(w * h, b"\0")
    if w >= WIDE:  # stored as the left half, then the right half
        half = w // 2
        idx = b"".join(idx[half * y:half * (y + 1)] + idx[half * (h + y):half * (h + y + 1)] for y in range(h))
    img = Image.frombytes("P", (w, h), idx)
    pal = palette or [(i * 17,) * 3 for i in range(16)]
    img.putpalette([v for col in pal for v in col])
    return img


def sheet(data, width=1024):
    """All sprites of a block, numbered, in rows."""
    pals, clut = palettes(data), clut_ids(data)
    cells = [(i, image(data, s, pals[clut[i]] if clut[i] < len(pals) else None).convert("RGB"))
             for i, s in enumerate(sprites(data)) if s[0] and s[1]]
    placed, x, y, row = [], 0, 0, 0
    for i, img in cells:
        w = max(img.width, 20) + 4
        if x + w > width and x:
            x, y, row = 0, y + row, 0
        placed.append((i, img, x, y))
        x, row = x + w, max(row, img.height + 14)
    out = Image.new("RGB", (width, max(y + row, 1)), (90, 0, 90))
    draw = ImageDraw.Draw(out)
    for i, img, x, y in placed:
        draw.text((x, y), str(i), fill=(255, 255, 0))
        out.paste(img, (x, y + 12))
    return out


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("render", "list"):
        sys.exit(__doc__)
    if sys.argv[1] == "list":
        for i, s in enumerate(sprites((ROOT / f"work/unpacked/{sys.argv[2]}.bin").read_bytes())):
            print(i, *s)
        return
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted((ROOT / "work/unpacked").glob("*.bin")):
        data = f.read_bytes()
        if (not sys.argv[3:] or f.stem in sys.argv[3:]) and sprites(data):
            sheet(data).save(out / f"{f.stem}.png")


if __name__ == "__main__":
    main()
