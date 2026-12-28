# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [archive.md](archive.md) | disc files, `TATASALA.BIN`, LZ compression, free space | verified; free space untested |
| [text.md](text.md) | Shift-JIS text, English quiz renderer, rank tables and card title | verified by marker boots and table tests |
| [graphics.md](graphics.md) | `CPT` sprite format and the survey of Japanese drawn as graphics | verified; some tiny sprites unreadable |
| [movies.md](movies.md) | `OPENING.STR` captions, XA audio | movie verified; audio not listened to |
| [flow.md](flow.md) | script VM, stage sequence, debug warp, quiz question choice | verified |

Tools: `tools/arc.py`, `lz.py`, `unpack.py`, `cpt.py`, `mdis.py` (compact MIPS listing), `tools/debug/readpc.lua`
(which code reads an address).
