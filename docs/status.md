# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Complete. `python -X utf8 tools/release.py --version 1.0` exited 0 on 2026-12-29.
  Cold boot passed on `build/salaryman_en.cue` (14:32 Sydney time). BIN SHA-1 `8bd364596b203bcd79399db21b8436242e7a3bbe`.
  The patch reproduced the tested BIN byte for byte from the clean dump, passed patchaudit and went into
  `release/Salaryman_Champ_EN_v1.0.zip` with only README.md. ZIP size 7,147,175 bytes,
  SHA-1 `ce38d86aba6095e6f9abbcc240c1ed86cdd440de`. All four story chapters passed and no scenes need a re-tour.
- **Published:** v1.0 on 2026-12-29 at the owner's request (D10):
  https://github.com/mtlgames/salaryman-champ-tatakau-salaryman-en/releases/tag/v1.0
- **Next:** Player bug reports (GitHub issues). `clean.py` ran after the release: before a new build, refetch the
  emulator and tools and unpack the disc again (commands in AGENTS.md). `rom/` and `release/` are kept, and so are the
  states and QA records under `work/`. The v1.0 disc was put back in `build/` from the release patch, because
  `qa_gate.py check` calls every sheet stale without it.
- **Phase 8:** `python -X utf8 tools/qa_check.py` (90 seconds) is the check; `tools/qa_round.py` makes its tours, sheets
  and chunks (`work/qa/`, not in git). Both discs were toured from cold boots: 47 scenes, the 27 games idle and with two
  ways of playing, the forced cases of `tools/debug/cases.tsv` (261 runs a disc), and every quiz question (English disc).
  Results on this disc: all 780 redrawn sprites seen, 1,518 of 1,518 strings shown, no label out of place, 507 of 507
  sheets passed by codex. Some of those passes came on a second look, after the brief had been given the facts about the
  crop or the original (`docs/visual-qa-brief.md`, "Standing non-bugs").
  Fixed in this phase: title cards that used another card's layout list; the wedding speech's replay, whose pieces ran
  into each other (`SPEECH_CODE` in `tools/english.py`); labels placed by their corner that had slid left; signs and
  bubbles whose letters touched the frame; graphics rows the survey had missed; `よーい`, now `GET SET ...`, because the game
  stretches its middle piece and `READY?` came out as `READ Y?`.
  - The tours did not check movie playback or human input. Phase 9 added five interactive agent sessions on this disc.
  - A tour run is kept for a new disc when the program and every archive entry it read are the same (`tools/runs.py`).
    Entries 002 and 004 are read by every scene, so a change there repeats the whole tour (15 to 60 minutes, depending on
    how many emulator slots other projects use).
  - `tools/marker_check.py` (phase 5) writes the marker disc over `build/`: run `build.py --english` after it.
    `insert_check.py` (phase 7) rebuilds the same disc, and fails while an emulator has it open.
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
- **Release evidence:** `docs/bugs.md` records the four quiz and session chapters, menu and curry playtests.
  The project-page shots came from the English tour under `work/qa/raw/` at title 1250, quiz 3840, stamping 3780
  and options 1700. Codex approved all four in `work/qa/page-review.tsv`.
  The preliminary `pre`, `pre2` and `pre3` manifests under `work/qa/` are retired. The final tour covers the
  scene pairs (using a dot in place of @), sprites and 27 title cards. Keep the final and story manifests,
  verdicts and raw runs for release verification.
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
