# Text stored as characters

Nearly all on-screen Japanese is sprites (`graphics.md`). Character text is Shift-JIS, in two places only
(verified by a scan of the EXE and every unpacked entry for kana and NUL-bounded kanji runs).

## Entry 165 (quiz overlay, uncompressed, 110,592 bytes; about 1,040 zero bytes at the end)

| Offset | What | Format | State |
|---|---|---|---|
| 0x80.. | result and question templates (`%s%s勝して`, `「%s」の役職で` ..) | NUL-terminated, built with sprintf | verified bytes; users not traced |
| first `大富豪` (about 0x6B24) | 73 rank titles, `大富豪` .. `借金地獄` | 11-byte NUL-padded fields (5 characters max) | verified bytes |
| 0x1003C..0x1ABB4 | 236 quiz questions: 3 question lines, 3 answers | 6 fields of 31 bytes (14 characters max), 186 bytes each; unused question lines are empty | verified layout; answer 1 is the right one (`flow.md`) |

Pointers into the block are u32 `0x0006B880 + offset` (e.g. to 0x15FC0, 0x16043).

## Entry 029

The memory card save title `サラリーマンチャンプ　たたかうサラリーマン` (shown by the BIOS card manager).

## Fonts and drawing

- The quiz overlay calls the game's KanjiFnt library (open 0x80040E14, print 0x80040F74), which draws the PS1
  **BIOS kanji font** through `Krom2RawAdd` (B0:51h, stub 0x80041B24, called from 0x80041084). Half-width input
  goes through 0x800419A4, and the EXE has `bad hankaku code`: whether ASCII draws is to be tried in phase 5.
  (verified call sites; on-screen result not yet seen)
- Rank titles are presumably also drawn from the kanji glyph sprites in blocks 005z, 011z, 013z, 019z, whose
  cells follow the titles' characters in order of first appearance. The character-to-cell table is not found yet.
  (guess)

No control codes beyond NUL and the printf `%s`/`%d` forms.
