# Text stored as characters

Nearly all on-screen Japanese is sprites (`graphics.md`). The scan of the EXE and every unpacked archive
entry found Shift-JIS text in two overlays. The phase 4 scan included unaligned kana runs, NUL-terminated
double-byte runs and the rank names. The EXE kana runs are ordered font data and the compressed entries
are sprite blocks. This scan cannot rule out text constructed one character at a time by code.

## Extraction (verified by `tests/test_extract.py`)

`python -X utf8 tools/extract.py` checks the original track and reads the archive directory at LBA 150.
It writes missing files only. Use `--out work/fresh` for a separate dump and `--lang en` to select the
target column. `tbl/jp.tbl` contains the 992 codes used here. The roundtrip check compares the committed
Japanese and the table decoder with CP932 and rebuilds each field including its terminator and padding.

Each JSON file in `script/` names its archive entry. Row IDs combine the decimal entry number and hex
offset. `offset` is entry-relative in bytes and `max` is the original byte capacity excluding the NUL.
These capacities say nothing about screen widths. Preserve the 101 empty question lines as available
slots for reflow. Preserve the two format-only strings (`%s`, `%s%s`) and the argument order in templates.
Keep all six fields of each zero-based `question` together for translation. Ranges below exclude the end.

## Entry 165 (quiz overlay, uncompressed, 110,592 bytes; about 1,040 zero bytes at the end)

| Offset | What | Format | State |
|---|---|---|---|
| 0x80..0x117 | `result.json`, 11 dynamic quiz templates | NUL-terminated, starts aligned to 4 bytes | sprintf calls to 0x404D4 at overlay offsets 0x14F8..0x1A48 |
| 0x6664..0x66DB | `winner.json`, 7 player combinations | 17 bytes each, masks 1..7 | 0x150C..0x1520 computes 0x71ED3 + 17 × mask |
| 0x66DC..0x66FA | `digit.json`, ０ through ９ for win counts | 3 bytes each | base 0x71F5C at 0x156C and 0x1598 |
| 0x6B24..0x6E47 | `rank.json`, 73 titles from `大富豪` to `借金地獄` | 11 bytes each, NUL-padded | base 0x723A4 at 0x1924 and 0x19F4 |
| 0x1003C..0x1ABB4 | `quiz.json`, 236 questions with 3 lines and 3 answers | 6 fields of 31 bytes, 186 bytes each | base 0x7B8BC at 0xFD8 and 0x22A4. Answer 1 is correct (`flow.md`) |

The overlay base is 0x6B880. Text addresses are built by MIPS instructions. The apparent pointers
to 0x15FC0, 0x16003, 0x16043 and 0x15803 are shift instructions (e.g. `sll v1,t0,1` at 0x11CC).
Leave the byte at 0x117, the alignment byte at 0x66DB and the bytes after the digit and rank arrays
alone. The 14 bytes at 0x6AE4 spell `漱盒蛛氓椒偕澤` but are a glyph lookup. The loop at 0x6110..0x6144
compares a code against each pair and returns the matching index. All seven appear in the quiz.

## Entry 029

The memory card title `サラリーマンチャンプ　たたかうサラリーマン` is at 0x1D0..0x1FB
(`save.json`, 42 bytes plus NUL). The u32 at 0x2F48 points to 0x6BA50. Keep the adjacent
`BISLPM-86820TATASALA` save identifier unchanged.

## Fonts and drawing

- The quiz overlay calls the game's KanjiFnt library (open 0x80040E14, print 0x80040F74), which draws the PS1
  **BIOS kanji font** through `Krom2RawAdd` (B0:51h, stub 0x80041B24, called from 0x80041084). Half-width input
  goes through 0x800419A4, and the EXE has `bad hankaku code`: whether ASCII draws is to be tried in phase 5.
  (verified call sites; on-screen result not yet seen)
- Rank titles are presumably also drawn from the kanji glyph sprites in blocks 005z, 011z, 013z, 019z, whose
  cells follow the titles' characters in order of first appearance. The character-to-cell table is not found yet.
  (guess)

The extracted strings use NUL terminators and seven printf `%s` arguments.
