# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics redraws, not started. Phases 0–5 are done. Last build:
  `build/salaryman_en.cue` (2026-12-29 00:19 AEDT), marker disc, BIN SHA-1
  `39c204f368e4249827e350fd8bbde5932378ceb4`. Cold boot reached the title (`work/qa/markers/smoke/final.png`).
- **Done:**
  - Repo wired; PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3, armips. Cold boot reaches the title (`tools/routes/boot.txt`).
  - Disc unpacked to `work/disc/` (command in AGENTS.md); `python -X utf8 tools/unpack.py` unpacks the archive to `work/unpacked/`.
  - Recon in `docs/re/`: archive and LZ format (`tools/lz.py` roundtrips), sprite format (`tools/cpt.py`), graphics-text survey of all 111 sprite blocks, Shift-JIS text (quiz overlay entry 165, save title), movie captions. Check: `tests/test_recon.py`.
  - Debug tool: `tools/debug/warp.lua` reaches 47 scenes from a cold boot (`tools/debug/scenes.tsv`, states and proof shots in `work/states/`); `tools/debug/quizview.lua` shows any quiz question. How: `docs/re/flow.md`.
  - Identity build: `tools/build.py` unpacks and repacks the original disc in a temporary directory. `tests/test_identity.py` verified all 79,782 raw sectors and the cue. Keep that unedited path when adding patches.
  - Extraction: six files in `script/` cover 1,518 fields (45,042 bytes) in entries 029 and 165, including the winner labels and digits. `tests/test_extract.py` passed against the disc.
  - Marker disc: `python -X utf8 tools/marker_check.py` passed. All fields read back, every printable ASCII glyph and four generated quiz variants checked against cold-boot pixels, save title checked in the BIOS, `boxes.py` clean. See `docs/boxes.tsv`, `docs/re/text.md` and `work/qa/markers/`. The scripts and art still need translating.
- **Next:** phase 6. Prepare batches, glossary, translation and graphics briefs. Use codex for independent reviews. Keep the six fields per question together. The 101 empty lines can be used for reflow.
  - Enforce 22 characters per question row, 26 per answer, 16 for ranks (relocated) and winners, 21 full-width for the save. Check expanded formats with `tools/markers.py`. Keep the identity rebuild available.
  - Rank sprite mappings for 011z/013z/019z are in `docs/re/text.md`. Check where 005z is used. Redraw graphics in `docs/re/graphics.md` and handle movie captions per `docs/re/movies.md`.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - The opening movie has Japanese captions. Subtitling it puts re-encoded footage of the game in the patch. Default unless ruled otherwise: re-encode only the captioned frames, and report the patch size.
