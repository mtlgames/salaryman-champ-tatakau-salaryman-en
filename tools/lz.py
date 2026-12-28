"""The game's LZSS (decompressor at EXE 0x8003B7B8; docs/re/archive.md).

Block: u32 unpacked size, u32 payload size, payload. Payload: u32 n, then flag words (n-4 bytes), then the
literal/match bytes (from payload+n). Flags are u32 LE words read from bit 31 down: 1 = match, 2 bytes big-endian
(10-bit ring position, 6-bit length-3); 0 = literal. Ring of 1024 zeros, first write at 0x3BE.
"""
import struct

RING, MAXLEN, MINLEN = 1024, 66, 3
START = RING - MAXLEN


def decompress(block):
    """(unpacked bytes, payload bytes actually consumed). Raises ValueError when block isn't one."""
    if len(block) < 12:
        raise ValueError("short")
    usize, csize, n = struct.unpack_from("<III", block)
    if not (0 < usize <= 0x200000 and 4 <= n <= csize <= len(block) - 8 and n % 4 == 0):
        raise ValueError("header")
    ring = bytearray(RING)
    out = bytearray()
    flags, data, pos = 12, 8 + n, START
    word, bit = 0, 0
    while len(out) < usize:
        if not bit:
            if flags + 4 > 8 + n:
                raise ValueError("flags overrun")
            word, bit, flags = struct.unpack_from("<I", block, flags)[0], 0x80000000, flags + 4
        if data >= len(block):
            raise ValueError("data overrun")
        if word & bit:
            v = block[data] << 8 | block[data + 1]
            data += 2
            src, length = v >> 6, (v & 0x3F) + MINLEN
            for i in range(length):
                c = ring[(src + i) & (RING - 1)]
                out.append(c)
                ring[pos] = c
                pos = (pos + 1) & (RING - 1)
        else:
            c = block[data]
            data += 1
            out.append(c)
            ring[pos] = c
            pos = (pos + 1) & (RING - 1)
        bit >>= 1
    if len(out) != usize:
        raise ValueError("match past the end")
    return bytes(out), data - 8


def compress(raw):
    """A block decompress() and the game read back as raw. Greedy; matches never reach into the unwritten ring."""
    heads = {}
    flags, data = [], bytearray()
    i, word, count, size = 0, 0, 0, len(raw)
    while i < size:
        best, best_at = 0, 0
        key = raw[i:i + MINLEN]
        if len(key) == MINLEN:
            limit = min(MAXLEN, size - i)
            # RING - MAXLEN back at most: the source bytes are never overwritten while the match copies.
            for j in reversed(heads.get(key, ())):
                if i - j > RING - MAXLEN:
                    break
                k = MINLEN
                while k < limit and raw[j + k] == raw[i + k]:
                    k += 1
                if k > best:
                    best, best_at = k, j
                    if k == limit:
                        break
        step = best if best >= MINLEN else 1
        if best >= MINLEN:
            word |= 0x80000000 >> count
            v = ((START + best_at) & (RING - 1)) << 6 | (best - MINLEN)
            data += bytes((v >> 8, v & 0xFF))
        else:
            data.append(raw[i])
        for p in range(i, i + step):
            heads.setdefault(raw[p:p + MINLEN], []).append(p)
        i += step
        count += 1
        if count == 32:
            flags.append(word)
            word, count = 0, 0
    if count:
        flags.append(word)
    n = 4 + 4 * len(flags)
    payload = struct.pack("<I", n) + struct.pack(f"<{len(flags)}I", *flags) + bytes(data)
    return struct.pack("<II", size, len(payload)) + payload
