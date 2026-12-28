# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Phases 0 (setup), 1 (recon) and 2 (debug tool) are done. Last build:
  none (`tools/build.py` comes in phase 3).
- **Done:**
  - Repo wired; PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3, armips. Cold boot reaches the title (`tools/routes/boot.txt`).
  - Disc unpacked to `work/disc/` (command in AGENTS.md); `python -X utf8 tools/unpack.py` unpacks the archive to `work/unpacked/`.
  - Recon in `docs/re/`: archive and LZ format (`tools/lz.py` roundtrips), sprite format (`tools/cpt.py`), graphics-text survey of all 111 sprite blocks, Shift-JIS text (quiz overlay entry 165, save title), movie captions. Check: `tests/test_recon.py`.
  - Debug tool: `tools/debug/warp.lua` reaches 47 scenes from a cold boot (`tools/debug/scenes.tsv`, states and proof shots in `work/states/`); `tools/debug/quizview.lua` shows any quiz question. How: `docs/re/flow.md`.
- **Next:** phase 3: `tools/build.py` (call `check_rom.check()` first) repacks the unedited disc byte-identical with mkpsxiso, plus the identity test; record its command in `docs/status.json`.
  - Later: phase 5 decides how English is drawn over the BIOS kanji font (quiz, titles); the title glyph table is still unknown.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - The opening movie has Japanese captions. Subtitling it puts re-encoded footage of the game in the patch. Default unless ruled otherwise: re-encode only the captioned frames, and report the patch size.
