# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Phases 0-6 are done. Last build: `build/salaryman_en.cue` (2026-12-29 01:41,
  `build.py --english`), BIN SHA-1 `4164d62ec0123f8bbca90bb68bafe78781c7d703`, cold boot reached the title
  (`work/qa/smoke/final.png`). An xdelta against the original is 5.4 MB.
- **Done:**
  - Repo wired; PCSX-Redux qa-3, SCPH-5500 BIOS, mkpsxiso, xdelta3, armips. Cold boot reaches the title (`tools/routes/boot.txt`).
  - Disc unpacked to `work/disc/` (command in AGENTS.md); `python -X utf8 tools/unpack.py` unpacks the archive to `work/unpacked/`.
  - Recon in `docs/re/`: archive and LZ format (`tools/lz.py` roundtrips), sprite format (`tools/cpt.py`), graphics-text survey of all 111 sprite blocks, Shift-JIS text (quiz overlay entry 165, save title), movie captions. Check: `tests/test_recon.py`.
  - Debug tool: `tools/debug/warp.lua` reaches 47 scenes from a cold boot (`tools/debug/scenes.tsv`, states and proof shots in `work/states/`); `tools/debug/quizview.lua` shows any quiz question. How: `docs/re/flow.md`.
  - Identity build: `tools/build.py` unpacks and repacks the original disc in a temporary directory. `tests/test_identity.py` verified all 79,782 raw sectors and the cue. Keep that unedited path when adding patches.
  - Extraction: six files in `script/` cover 1,518 fields (45,042 bytes) in entries 029 and 165, including the winner labels and digits. `tests/test_extract.py` passed against the disc.
  - Marker disc: `python -X utf8 tools/marker_check.py` passed. All fields read back, every printable ASCII glyph and four generated quiz variants checked against cold-boot pixels, save title checked in the BIOS, `boxes.py` clean. See `docs/boxes.tsv`, `docs/re/text.md` and `work/qa/markers/`.
  - Translation: 1,046 script entries, 27 title cards, 353 graphics rows, 24 movie captions. `translate_check.py` passed. Last
    codex reviews: all 7 batches and the graphics table Approved, 4 of 4 story chapters `ok` (`work/qa/story/`, not in git).
    The minor graphics points of that review were applied afterwards and not reviewed again (5 rows).
  - Graphics are already imported by the build. Toured from a cold boot during this phase: all menu and result scenes, all 27
    minigames, both rank parades; no hangs. That was a check by the builder, not the phase-8 visual QA.
  - Opening movie: captions redrawn; all 911 frames of the built disc's movie decode in ffmpeg. Never seen playing (below).
- **Next:** phase 7. Tick off `docs/polish.md` (a changed quiz line needs `batches.py chapters`, a new story review of that
  chapter and a new verdict), run `romdiff.py` for writes outside the allowed ranges, set the phase-7 check.
  - `tools/marker_check.py` (phase 5) writes the marker disc over `build/`: run `build.py --english` after it.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - Opening movie: only the captioned blocks were re-encoded (2,222 of 9,112 sectors), so the patch holds some re-encoded
    footage. Someone should watch it once on hardware or in DuckStation.
  - Kept Japanese: the title logo (D5; its subtitle now reads "Fighting Salaryman"), unreadable smudges on the quiz magazine
    covers, and text inside the gameplay clips of the opening movie.
  - Q190 has two right answers in the original (3516 and 3708); the English changes 3708 to 3706. Quiz questions about Japanese readings
    and puns were rebuilt so that they work in English.
  - The memory card title holds only the main title, without the subtitle (21 characters fit).
