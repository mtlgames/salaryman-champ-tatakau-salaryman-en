# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started. Phases 0-7 are done. Last build: `build/salaryman_en.cue` (2026-12-29,
  `build.py --english`), BIN SHA-1 `2f3f453e472610709a66a6ac686cfdccf5b0a0dd`, cold boot reached the title
  (`work/qa/smoke/final.png`). The xdelta of the phase-6 build was 7.0 MB.
- **Phase 7:** `docs/polish.md` is fully ticked. `tools/gfx.py check` now fails on leftover original strokes, which found
  five sprites with Japanese remnants or damaged art that the reviews had passed; all fixed. Chapter 3 of the story pass
  was reviewed again by codex after the quiz edits (`ok`). `tools/insert_check.py` compares the built disc with the
  original. Not measured by the stroke check: rows cleared with `oval=` or `erase=`; look at them in phase 8.
  The redrawn sprites of this phase have not been seen in the game yet.
  The harness review of phase 7 failed on six Important points, all fixed: the check now lives in `tools/verify.py`
  (table slots, logged writes, hook bytes and branches, tower references and map, load buffers, box widths on the stored
  lines, `jp_left.py` with `docs/jp_known.tsv`), the movie cache records its output's digest, and the pre-commit hook runs
  the same checks on a patched archive (`insert_check.py --archive`). Mutation tests: `tests/test_insert_check.py`.
  `tools/boxes.py` and `tools/jp_left.py` are copies of the skill's scripts, so the hook runs without the skill.
  The second review failed on one Important point, fixed: a damaged `work/unpacked` sprite reached the disc unnoticed.
  `gfx.py` now decodes every block from the original archive being patched, `tree.sha1` pins the `work/disc/tree` files,
  and `verify.untouched_sprites` requires sprites without a `gfx/` row to decode as in the original. Its minor point (the
  loader test read old `work/gfx` files) is fixed too. The disc is byte-identical to the reviewed one.
  The harness re-run of the check then ran out of memory in the drawing pool: OpenBLAS committed about 600 MB in each
  process. `gfx.py` now sets `OPENBLAS_NUM_THREADS=1` (a worker's peak went from 919 to 157 MB); same disc.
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
  - The harness review of phase 6 failed on two Important points, both fixed: the opening movie's play scenes are now English
    (`gfx/footage.tsv`, `tools/footage.py`; list in `docs/re/movies.md`), and `translate_check.py` runs the strict lint and
    fails when the script changed after the story review (`tests/test_translate_check.py`). Its minor points are in `docs/polish.md`.
    The second review failed on one Important point, fixed: a chapter left out of the story manifest was skipped. The check
    now wants exactly one manifest row per chapter, with the current path and hash.
  - Opening movie: codex passed 118 original/English frame pairs (`work/qa/movie/`, not in git); all 911 frames of the built
    disc's movie decode in ffmpeg. Never seen playing (below).
- **Next:** phase 8. Tour every scene from a cold boot (`tools/tour.py`), make contact sheets and a quiz-text view, run
  the visual-QA reviewer (codex, `vqa.py`) and `qa_gate.py`, then `textcover.py`; set the phase-8 check with the real skill path
  (`python -X utf8 tools/skillrun.py qa_gate.py check work/qa/manifest.tsv work/qa/verdicts`).
  - `tools/marker_check.py` (phase 5) writes the marker disc over `build/`: run `build.py --english` after it.
- **Open bugs:**
  - Emulator: the opening movie does not decode in PCSX-Redux (black until Start; no movie frame in VRAM at frame 2000). A translated movie has to be checked outside the emulator (`docs/re/movies.md`).
- **Waiting on the user:** non-blocking:
  - Keyboard input in the PCSX-Redux window (`tools/pcsx/`) is not confirmed; scripted input works.
  - Opening movie: only the changed blocks were re-encoded (3,325 of 9,112 sectors), so the patch holds some re-encoded
    footage. Someone should watch it once on hardware or in DuckStation.
  - Kept Japanese: the title logo (D5; its subtitle now reads "Fighting Salaryman", in the movie too), and scribbles that
    can't be read in the original either (quiz magazine covers, a few signs in the opening movie).
  - Q190 has two right answers in the original (3516 and 3708); the English changes 3708 to 3706. Quiz questions about Japanese readings
    and puns were rebuilt so that they work in English.
  - The memory card title holds only the main title, without the subtitle (21 characters fit).
