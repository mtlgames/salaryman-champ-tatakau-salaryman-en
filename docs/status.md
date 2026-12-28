# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phases 0 (setup) and 1 (recon) are done. Last build: none (`tools/build.py` comes in phase 3).
- **Done:**
  - Repo wired; PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3, armips. Cold boot reaches the title (`tools/routes/boot.txt`).
  - Disc unpacked to `work/disc/` (command in AGENTS.md); `python -X utf8 tools/unpack.py` unpacks the archive to `work/unpacked/`.
  - Recon in `docs/re/`: archive and LZ format (`tools/lz.py` roundtrips), sprite format (`tools/cpt.py`), graphics-text survey of all 111 sprite blocks, Shift-JIS text (quiz overlay entry 165, save title), movie captions. Check: `tests/test_recon.py`.
- **Next:** phase 2: find how a minigame / scene is chosen (the overlays load at 0x8006B880; the table loader calls 0x800203D4), warp to every minigame, menu, result screen, credits and game over, plus a sprite viewer for the graphics rows. Read `references/emulator-qa.md` §Debug tool.
  - Later: phase 5 decides how English is drawn over the BIOS kanji font (quiz, titles); the title glyph table is still unknown.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - The opening movie has Japanese captions. Subtitling it puts re-encoded footage of the game in the patch. Default unless ruled otherwise: re-encode only the captioned frames, and report the patch size.
