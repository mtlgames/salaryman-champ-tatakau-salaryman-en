# Disc, archive, compression

Addresses are RAM addresses for the dump in `rom.sha1`.

## Disc (verified: `dumpsxiso` unpack)

`SLPM_868.20` (EXE, 258,048 bytes; load 0x80010000 after a 0x800 header), `TATASALA.BIN` (all game data),
`OPENING.STR` (movie), `XA01.XA`, `XA02.XA`, `NULL` (50 MB padding at the end). No earlier English patch or
community tool was found by web search (2026-12-28).

## TATASALA.BIN (verified: `tools/arc.py`, table seen in RAM)

- Starts with up to 256 (offset, size) u32 LE pairs, sector aligned, first data at 0x800. 193 entries, the last
  one empty, covering the file exactly. No nesting.
- The game reads this table from the disc into RAM at 0x800553E8 (byte-for-byte match at the title), and the EXE
  holds no copy of the offsets. So entries can move and grow as long as the table is rewritten.
- Loader example: 0x80013AAC calls the CD read (0x800203D4) into 0x80100000, then the decompressor to 0x8017D000.

## Compression (verified: all 111 blocks decompress, consuming exactly their payload size)

LZSS, decompressor at 0x8003B7B8 (a0 = block + 8, a1 = unpacked size, a2 = destination). `tools/lz.py` holds the
format, a decompressor and a compressor whose output is within a few bytes of the original size (roundtrip in
`tests/test_recon.py`). Window in the scratchpad. `tools/unpack.py` writes everything to `work/unpacked/`
(`NNNz.bin` = was compressed).

## Entry types

| Entries | What | State |
|---|---|---|
| the 111 `z` entries | `CPT` sprite blocks (`graphics.md`) | verified |
| 006, 007, then one of every five (008-165) | code overlays and sprite layout tables, loaded at 0x8006B880; pointers inside are 0x0006xxxx (KUSEG, no 0x80 prefix) | verified for 008 (title) and 165; others by the same shape |
| 164, and the odd ones 169-191 | VAB/ADPCM sound bodies | guess (16 zero bytes, then ADPCM-like data) |
| 165 | quiz overlay with the quiz and rank-title text (`text.md`) | verified |

## Free space (candidates only, none tested with a trap byte)

- Disc: an entry can grow freely (rewritten table); later files move, and the game looks them up by name
  (`CdSearchFile`).
- EXE zero runs: 0x8000F87B (1,925 bytes), 0x8004611D (4,203), 0x8004BCAE (1,054), 0x8004E157 (1,705).
- RAM zero at the title: 0x8006C2C3 (189 KB), 0x8009D84F (403 KB), 0x801374B0 (285 KB), 0x8019E000 (400 KB).
  Overlays and load buffers use these later, so measure per scene before claiming any.

## Load buffers (measured with `tools/debug/unpacks.lua` and `gap.lua`)

Packed entries are read to 0x100000 (title cards and others; the next buffer, the instruction banner, is at 0x10FA00),
0x116400 (entry 004), 0x11F400 (entry 005, read once at boot, stays), 0x12EE00 (play screens and others), 0x113880,
0x136B00, 0x13E800 and 0x14E200. The read size comes from the archive table. RAM 0x12C400-0x12EE00 stayed unused in 8
scenes; the packed tower map now sits behind entry 005 and must end before 0x12EE00.

`docs/loads.tsv` (verified: `tools/loads.py`, a warp to all 47 debug scenes) lists where each of 170 entries is read and in
which scenes. The destination is the read routine's fifth argument. A grown entry must end before the next buffer used by
any scene that reads it. "Before the next address in the table" is too strict: 0x12EE00 takes up to 0x13800 in the
original, past the quiz-only block at 0x136B00 (entry 168). The English rank sprites (028, 0xA800 bytes) rely on that.
