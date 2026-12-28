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

## English renderer and marker disc (verified)

`python -X utf8 tools/build.py --marker` builds ID strings without changing the script JSON.
`python -X utf8 tools/marker_check.py` also reads the fields back from the raw sectors, boots to the
title, tests both static and generated quiz layouts, saves to a disposable card and opens the Japanese
BIOS browser. It exports `work/qa/markers/text.tsv` with the longest possible substitutions and runs
`boxes.py` against `docs/boxes.tsv`. The pixel test compares white ink with the bitmap for each byte,
including the last pixel row, all printable ASCII, double spaces and the shuffled answer order.

The original quiz overlay calls KanjiFnt (open 0x80040E14, print 0x80040F74, BIOS B0:51h).
The EXE converts half-width input at 0x800419A4, but the overlay at 0x80070664 takes two bytes
per texture and uses floor(strlen/2). Forcing six 30-byte ASCII lines on the original stalled on the
first draw. That test also exceeded the question sprite count. It doesn't isolate the cause.

`tools/quiz.asm` replaces the per-pair call at 0x800706D4 with a 16×15 4bpp TIM at 0x17D000.
It uses two 8 px advances and leaves at least one column clear after every glyph. The upload loop
and both sprite loops round up, drawing a space beside an odd final byte. No VWF or glyph cache.
The 95 bitmaps occupy the old rank array at 0x723A4. The quiz-only fallback for unsupported
kanji (0x713B8..0x71AA7) now holds 73 rank names at stride 17 and the converter at 0x718A0.
Four multiply-by-11 sequences are patched. Archive sizes, EXE, and all six 31-byte fields stay fixed.

### Translation limits

- Printable ASCII 0x20..0x7E. One line per field. Use all three question rows if needed,
  **22 characters per question row and 26 per answer**, including spaces. The six texture
  starts at 0x722BC are 51, 62, 73, 84, 99, 114. The game has room for 78 sprite records
  (0xD8 bytes each) before the counters at +0x41DC. The marker uses 72. Do not use the 30-byte
  capacity as a wrap limit. The question occupies x112..287. The X animation reaches x70
  over the old answer start at x64. The new answer spans x72..279 inside the gold frame.
- `rank` now allows **16** letters despite the original JSON max of 10. `winner` also takes 16.
  `digit` uses one ASCII numeral. Keep the seven `%s` tokens and two format-only templates.
  For `result`, enforce both original byte capacity and the expanded width. The templates at
  0x94, 0xB8 and 0x108 insert a winner, two win digits and a rank respectively. 0xB0
  concatenates digits, 0xE8 passes through a winner or rank. The latter two draw as choices.
  All other templates draw in the question slots. The game builds the six fields at 0x864A8.
- The card title takes 21 full-width characters. Encode from ASCII with `markers.encode`.
  The marker reaches x393 in the 640-wide BIOS view. The 42-byte source limit binds first.
- Quiz IDs are zero-based decimal question number plus 1/2/3 or A/B/C (A is correct).
  W1..W7 are masks, R00..R72 are ranks and T0..TA are template indices in file order.
  Digits identify themselves. The two format-only rows show their arguments. [S] is the save.

The gate checks every field on disc and representative in-game layouts. It doesn't play all 236
questions, test every combination of player scores or translate the surrounding Japanese sprites.
The first visible question is preceded by a separate preparatory draw. For a single question set
both QFIRST and QLAST to the same number. `tools/debug/quiztrace.lua` can force RESULT=0..3
at the variant switch, or TORTURE=1 for the glyph test. These hooks are external to the disc.

### Sprite rank names (verified by tests/test_markers.py)

The quiz and sprite screens use the same rank order. Overlays 010 and 012 contain 73 pointers at
0x1CB8 and 0x152C respectively. Their records start at 0x238 and 0x21C, stride 12, with five
signed halfwords (-1 fills unused positions). In overlay 018, 0x1AF6 has 73 records of five
halfwords, stride 10. At 0x8006C564..580 the code skips values under four and subtracts four
to index the sprite bank. The padding value is 2. All three tables agree for every character.
The 179 sprite images are byte-identical in 011z at 75, 013z at 69 and 019z at 0. Only 167
indices are used. Some repeated kanji have multiple indices. In 005z a visually similar set
starts at 4, with different pixel data. Its consumer remains to be confirmed during graphics QA.
