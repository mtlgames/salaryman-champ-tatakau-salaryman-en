# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) is done. Last build: none (`tools/build.py` comes in phase 3).
- **Done:**
  - Repo wired (hooks, `rom.sha1`, check, skill wrappers); PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3 and armips fetched.
  - Original disc reaches its title screen from a cold boot (`tools/routes/boot.txt`); `emu.py --selfcheck` passes (boot, scripted input, Lua).
  - Disc unpacked to `work/disc/` (gitignored; command in AGENTS.md). Files: `SLPM_868.20` (EXE, 258,048 bytes, header says load 0x00010000, entry 0x00018668: no 0x80 prefix, so search for pointers in both forms), `TATASALA.BIN` (5.2 MB, presumably the archive holding nearly everything), `OPENING.STR` (21 MB movie), `XA01.XA` and `XA02.XA` (audio), `NULL` (50 MB, presumably padding).
- **Next:** phase 1: encoding, `TATASALA.BIN` format and compression, text ranges, the graphics-text survey, any earlier patch. The EXE's strings name `TATASALA.BIN` and the two XA files but not `OPENING.STR`.
- **Open bugs:**
  - Emulator, not the game's data as far as known: with no input the screen is black from boot to at least frame 14,000. Pressing Start at frame 900 gives the title by frame 1000, so the black part is presumably `OPENING.STR` not drawing. Same on fork releases qa-1, qa-2 and qa-3, with `--debugger`, and with OpenBIOS (2,400-3,000 frames each); stock PCSX-Redux not tried. Find the cause in phase 1, and view the movie outside the emulator (ffmpeg or jPSXdec) for text or voices that need English.
- **Waiting on the user:** non-blocking: keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed. Keys posted to its window never reached the pad, and real keystrokes weren't sent on a shared desktop. The default mapping is there (Enter = Start, X = Cross) and scripted input works.
