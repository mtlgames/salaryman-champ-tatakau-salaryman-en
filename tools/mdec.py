"""PS1 movie frames (STR, bitstream version 3): coefficients in and out, so an edit touches only its own macroblocks.

    python -X utf8 tools/mdec.py MOVIE.STR [N]    re-encode every Nth frame unchanged and compare with the file

MOVIE.STR: 2336-byte sectors as dumpsxiso writes them. A frame is a list of macroblocks, column by column, each six
blocks (Cr, Cb, Y top left, top right, bottom left, bottom right) of 64 levels in zigzag order; level 0 is the DC,
the block's mean brightness. Notes: docs/re/movies.md.
"""
import struct
import sys
from pathlib import Path

import numpy as np

SECTOR, DATA, HEAD, CHUNK = 2336, 8, 32, 2016  # subheader, video chunk header, picture bytes in a sector

# MPEG-1 AC codes: (code, length) in the order run 0 level 1..40, run 1 level 1..18, ...
AC_CODES = [
    (0x3, 2), (0x4, 4), (0x5, 5), (0x6, 7), (0x26, 8), (0x21, 8), (0xa, 10), (0x1d, 12), (0x18, 12), (0x13, 12),
    (0x10, 12), (0x1a, 13), (0x19, 13), (0x18, 13), (0x17, 13), (0x1f, 14), (0x1e, 14), (0x1d, 14), (0x1c, 14),
    (0x1b, 14), (0x1a, 14), (0x19, 14), (0x18, 14), (0x17, 14), (0x16, 14), (0x15, 14), (0x14, 14), (0x13, 14),
    (0x12, 14), (0x11, 14), (0x10, 14), (0x18, 15), (0x17, 15), (0x16, 15), (0x15, 15), (0x14, 15), (0x13, 15),
    (0x12, 15), (0x11, 15), (0x10, 15), (0x3, 3), (0x6, 6), (0x25, 8), (0xc, 10), (0x1b, 12), (0x16, 13), (0x15, 13),
    (0x1f, 15), (0x1e, 15), (0x1d, 15), (0x1c, 15), (0x1b, 15), (0x1a, 15), (0x19, 15), (0x13, 16), (0x12, 16),
    (0x11, 16), (0x10, 16), (0x5, 4), (0x4, 7), (0xb, 10), (0x14, 12), (0x14, 13), (0x7, 5), (0x24, 8), (0x1c, 12),
    (0x13, 13), (0x6, 5), (0xf, 10), (0x12, 12), (0x7, 6), (0x9, 10), (0x12, 13), (0x5, 6), (0x1e, 12), (0x14, 16),
    (0x4, 6), (0x15, 12), (0x7, 7), (0x11, 12), (0x5, 7), (0x11, 13), (0x27, 8), (0x10, 13), (0x23, 8), (0x1a, 16),
    (0x22, 8), (0x19, 16), (0x20, 8), (0x18, 16), (0xe, 10), (0x17, 16), (0xd, 10), (0x16, 16), (0x8, 10), (0x15, 16),
    (0x1f, 12), (0x1a, 12), (0x19, 12), (0x17, 12), (0x16, 12), (0x1f, 13), (0x1e, 13), (0x1d, 13), (0x1c, 13),
    (0x1b, 13), (0x1f, 16), (0x1e, 16), (0x1d, 16), (0x1c, 16), (0x1b, 16)]
AC_LEVELS = [40, 18, 5, 4, 3, 3, 3] + [2] * 10 + [1] * 15  # highest level per run
ESCAPE, END = "000001", "10"
DC_LUMA = ["100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"]
DC_CHROMA = ["00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"]
ZIGZAG = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7,
                   14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39,
                   46, 53, 60, 61, 54, 47, 55, 62, 63])
MATRIX = np.array([8, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27,
                   29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56,
                   69, 27, 29, 35, 38, 46, 56, 69, 83])

RUNS = [(run, level) for run, top in enumerate(AC_LEVELS) for level in range(1, top + 1)]
AC = {}  # (run, signed level) -> bits
for (_run, _level), (_code, _len) in zip(RUNS, AC_CODES):
    AC[_run, _level] = f"{_code:0{_len}b}0"
    AC[_run, -_level] = f"{_code:0{_len}b}1"


def prefix_table(codes, width):
    """codes {bits: value} -> list by the next `width` bits: (value, length)"""
    table = [None] * (1 << width)
    for bits, value in codes.items():
        free = width - len(bits)
        start = int(bits, 2) << free
        for i in range(start, start + (1 << free)):
            table[i] = value, len(bits)
    return table


AC_TABLE = prefix_table({**{bits: key for key, bits in AC.items()}, END: "end", ESCAPE: "escape"}, 17)
DC_TABLES = [prefix_table({bits: n for n, bits in enumerate(t)}, 8) for t in (DC_CHROMA, DC_CHROMA, DC_LUMA)]


# ---- bits <-> levels -----------------------------------------------------------------------------------------------

def parse(data, blocks):
    """(quantiser scale, levels: int array blocks x 64)"""
    _, magic, scale, version = struct.unpack_from("<4H", data)
    if magic != 0x3800 or version != 3:
        raise ValueError(f"not a version 3 frame: {magic:x} {version}")
    words = np.frombuffer(data[8:len(data) & ~1], "<u2").astype(">u2").tobytes()
    bits = bin(int.from_bytes(b"\1" + words, "big"))[3:] + "0" * 32
    out = np.zeros((blocks, 64), np.int32)
    last, pos = [128, 128, 128], 0
    for b in range(blocks):
        kind = min(b % 6, 2)
        size, n = DC_TABLES[kind][int(bits[pos:pos + 8], 2)]
        pos += n
        if size:
            v = int(bits[pos:pos + size], 2)
            pos += size
            last[kind] += v if v >> (size - 1) else v - (1 << size) + 1
        row = out[b]
        row[0] = last[kind]
        i = 0
        while True:
            key, n = AC_TABLE[int(bits[pos:pos + 17], 2)]
            pos += n
            if key == "end":
                break
            if key == "escape":
                run, level = int(bits[pos:pos + 6], 2), int(bits[pos + 6:pos + 16], 2)
                pos += 16
                key = run, level - 1024 if level & 512 else level
            i += key[0] + 1
            row[i] = key[1]
    return scale, out


def block_bits(row, diff, kind):
    size = abs(diff).bit_length()
    out = [(DC_LUMA if kind == 2 else DC_CHROMA)[size]]
    if size:
        out.append(f"{diff if diff > 0 else diff + (1 << size) - 1:0{size}b}")
    at = 0
    for i in np.nonzero(row[1:])[0] + 1:
        level, run = int(row[i]), int(i) - at - 1
        at = int(i)
        out.append(AC.get((run, level)) or f"{ESCAPE}{run:06b}{level & 1023:010b}")
    out.append(END)
    return "".join(out)


def emit(scale, levels):
    """The frame's bytes, before padding to its sectors."""
    last, out, codes = [128, 128, 128], [], 0
    for b, row in enumerate(levels):
        kind = min(b % 6, 2)
        out.append(block_bits(row, int(row[0]) - last[kind], kind))
        last[kind] = int(row[0])
    codes = 2 * len(levels) + int(np.count_nonzero(levels[:, 1:]))
    size = (codes + 1) // 2  # 32-bit words of run/level codes the CPU unpacks for the decoder chip
    size = (size + 31) // 32 * 32
    bits = "".join(out) + "1111111111"  # end of frame
    bits += "0" * (-len(bits) % 32)
    words = np.frombuffer(int(bits, 2).to_bytes(len(bits) // 8, "big"), ">u2").astype("<u2").tobytes()
    return struct.pack("<4H", size & 0xFFFF, 0x3800, scale, 3) + words


# ---- levels <-> picture --------------------------------------------------------------------------------------------

_k = np.arange(8)
DCT = np.cos((2 * _k[None] + 1) * _k[:, None] * np.pi / 16) / 2
DCT[0] /= np.sqrt(2)


def planes(scale, levels, w, h):
    """float Y, Cb, Cr"""
    step = MATRIX[ZIGZAG] * scale / 8
    step[0] = 8
    coef = np.zeros((len(levels), 64))
    coef[:, ZIGZAG] = levels * step
    pix = DCT.T @ coef.reshape(-1, 8, 8) @ DCT
    mw, mh = w // 16, h // 16
    pix = pix.reshape(mw, mh, 6, 8, 8)
    cr, cb = (pix[:, :, n].transpose(1, 2, 0, 3).reshape(h // 2, w // 2) for n in (0, 1))
    y = pix[:, :, 2:].reshape(mw, mh, 2, 2, 8, 8).transpose(1, 2, 4, 0, 3, 5).reshape(h, w)
    return y, cb, cr


def to_rgb(y, cb, cr):
    cb, cr = (np.repeat(np.repeat(c, 2, 0), 2, 1) - 128 for c in (cb, cr))
    rgb = np.stack([y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb], -1)
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


def from_rgb(rgb, scale):
    """Levels of a whole picture at a quantiser scale."""
    h, w = rgb.shape[:2]
    r, g, b = (rgb[..., n].astype(float) for n in range(3))
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb, cr = (b - y) / 1.772 + 128, (r - y) / 1.402 + 128
    cb, cr = (c.reshape(h // 2, 2, w // 2, 2).mean((1, 3)) for c in (cb, cr))
    mw, mh = w // 16, h // 16
    pix = np.zeros((mw, mh, 6, 8, 8))
    for n, c in enumerate((cr, cb)):
        pix[:, :, n] = c.reshape(mh, 8, mw, 8).transpose(2, 0, 1, 3)
    pix[:, :, 2:] = y.reshape(mh, 2, 8, mw, 2, 8).transpose(3, 0, 1, 4, 2, 5).reshape(mw, mh, 4, 8, 8)
    coef = (DCT @ pix.reshape(-1, 8, 8) @ DCT.T).reshape(-1, 64)[:, ZIGZAG]
    step = MATRIX[ZIGZAG] * scale / 8
    step[0] = 8
    levels = coef / step
    levels = np.where(np.abs(levels) < 0.6, 0, np.rint(levels)).astype(np.int32)  # small dead zone: fewer bits
    levels[:, 0] = np.clip(np.rint(coef[:, 0] / 8), 0, 255)
    return np.clip(levels, -511, 511)


def touched(mask):
    """Macroblock numbers (column by column) that a boolean picture mask touches."""
    h, w = mask.shape
    return np.nonzero(mask.reshape(h // 16, 16, w // 16, 16).any((1, 3)).T.reshape(-1))[0]


def replace(data, rgb, mask, w, h, limit):
    """Frame bytes with the macroblocks under `mask` taken from `rgb`, at most `limit` bytes long."""
    first, old = parse(data, w * h // 256 * 6)
    blocks = (touched(mask)[:, None] * 6 + np.arange(6)).reshape(-1)
    for scale in range(first, 40):  # too long: drop the finest detail of the edited part, then coarsen the frame
        levels = old.copy()
        if scale != first:
            levels[:, 1:] = np.trunc(old[:, 1:] * first / scale + np.sign(old[:, 1:]) * 0.4)
        fresh = from_rgb(rgb, scale)[blocks]
        for keep in (64, 36, 21):
            levels[blocks] = np.where(np.arange(64) < keep, fresh, np.where(np.abs(fresh) > 1, fresh, 0))
            out = emit(scale, levels)
            if len(out) <= limit:
                return out
    raise ValueError(f"{len(out)} bytes, {limit} fit")


# ---- sectors -------------------------------------------------------------------------------------------------------

def frames(movie):
    """[[sector numbers]] of each frame's video chunks"""
    out = {}
    for n in range(len(movie) // SECTOR):
        at = n * SECTOR
        if not movie[at + 2] & 4 and movie[at + DATA:at + DATA + 2] == b"\x60\x01":
            out.setdefault(struct.unpack_from("<I", movie, at + DATA + 8)[0], []).append(n)
    return [out[k] for k in sorted(out)]


def head(movie, sectors):
    """(bytes used, width, height)"""
    return struct.unpack_from("<IHH", movie, sectors[0] * SECTOR + DATA + 12)


def frame(movie, sectors):
    return b"".join(movie[n * SECTOR + DATA + HEAD:n * SECTOR + DATA + HEAD + CHUNK] for n in sectors)


def put(movie, sectors, data):
    """Write a frame's bytes back into its sectors (movie: bytearray); the rest of the last sectors is zero."""
    used = len(data)
    data = data.ljust(len(sectors) * CHUNK, b"\0")
    for i, n in enumerate(sectors):
        at = n * SECTOR
        struct.pack_into("<I", movie, at + DATA + 12, used)
        movie[at + DATA + 20:at + DATA + 28] = data[:8]  # the frame's first words, repeated in every chunk header
        movie[at + DATA + HEAD:at + DATA + HEAD + CHUNK] = data[i * CHUNK:(i + 1) * CHUNK]
        movie[at:at + SECTOR] = checksums(movie[at:at + SECTOR])


EDC = []
for _i in range(256):
    _v = _i
    for _ in range(8):
        _v = _v >> 1 ^ (0xD8018001 if _v & 1 else 0)
    EDC.append(_v)
GF = [(i << 1 ^ (0x11D if i & 128 else 0)) & 255 for i in range(256)]
GF_BACK = [0] * 256
for _i in range(256):
    GF_BACK[_i ^ GF[_i]] = _i


def parity(src, majors, minors, major_step, minor_step):
    out, size = bytearray(majors * 2), majors * minors
    for major in range(majors):
        index = (major >> 1) * major_step + (major & 1)
        a = b = 0
        for _ in range(minors):
            v = src[index]
            index += minor_step
            if index >= size:
                index -= size
            a = GF[a ^ v]
            b ^= v
        a = GF_BACK[GF[a ^ 0] ^ b]
        out[major], out[major + majors] = a, a ^ b
    return bytes(out)


def checksums(sector):
    """A form 1 sector (2336 bytes) with its error detection and correction codes."""
    v = 0
    for byte in sector[:DATA + 2048]:
        v = v >> 8 ^ EDC[(v ^ byte) & 255]
    body = bytes(4) + bytes(sector[:DATA + 2048]) + struct.pack("<I", v)  # the address counts as zero in mode 2
    p = parity(body, 86, 24, 2, 86)
    q = parity(body + p, 52, 43, 86, 88)
    return (body + p + q)[4:]


def main(argv):
    movie = Path(argv[0]).read_bytes()
    shots = frames(movie)[::int(argv[1]) if len(argv) > 1 else 1]
    bad = 0
    for sectors in shots:
        used, w, h = head(movie, sectors)
        data = frame(movie, sectors)
        copy = bytearray(b"".join(movie[n * SECTOR:(n + 1) * SECTOR] for n in sectors))
        want = bytes(copy)
        out = emit(*parse(data, w * h // 256 * 6))
        same = out == data[:len(out)] and not any(data[len(out):])
        put(copy, range(len(sectors)), out)
        if not same or bytes(copy) != want:
            bad += 1
            if bad < 4:
                n = next((i for i, (a, b) in enumerate(zip(out, data)) if a != b), len(out))
                print(f"sector {sectors[0]}: picture same: {same}, first difference {n} of {len(out)}, used {used}; "
                      f"sectors same: {bytes(copy) == want}")
    print(f"{len(shots) - bad} of {len(shots)} frames identical")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
