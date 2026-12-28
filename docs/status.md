# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phases 0–4 are done. Last build:
  `build/salaryman_en.cue` (2026-12-28 23:51 AEDT), original Japanese, BIN SHA-1
  `a3aea9a68e8b0661699294058f38b86e86c1d76c`. Cold boot reached the title (`work/qa/smoke/final.png`).
- **Done:**
  - Repo wired; PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3, armips. Cold boot reaches the title (`tools/routes/boot.txt`).
  - Disc unpacked to `work/disc/` (command in AGENTS.md); `python -X utf8 tools/unpack.py` unpacks the archive to `work/unpacked/`.
  - Recon in `docs/re/`: archive and LZ format (`tools/lz.py` roundtrips), sprite format (`tools/cpt.py`), graphics-text survey of all 111 sprite blocks, Shift-JIS text (quiz overlay entry 165, save title), movie captions. Check: `tests/test_recon.py`.
  - Debug tool: `tools/debug/warp.lua` reaches 47 scenes from a cold boot (`tools/debug/scenes.tsv`, states and proof shots in `work/states/`); `tools/debug/quizview.lua` shows any quiz question. How: `docs/re/flow.md`.
  - Identity build: `tools/build.py` unpacks and repacks the original disc in a temporary directory. `tests/test_identity.py` verified all 79,782 raw sectors and the cue. Keep that unedited path when adding patches.
  - Extraction: `tools/extract.py` reads the original track. Six files in `script/` cover 1,518 fields (45,042 bytes) in entries 029 and 165, including the winner labels and digits. `tests/test_extract.py` passed against the disc. No English has been inserted.
- **Next:** phase 5. Test the quiz font with ASCII, trace the rank-title sprites, build the marker disc and measure each text group with cold-boot shots for `boxes.py`. The rank-title glyph table is still unknown.
  - See `docs/re/text.md` for fixed byte limits, indexed fields, printf arguments, data exclusions and corrected code references. Keep the identity rebuild available. The 101 empty lines are reflow space.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - The opening movie has Japanese captions. Subtitling it puts re-encoded footage of the game in the patch. Default unless ruled otherwise: re-encode only the captioned frames, and report the patch size.
