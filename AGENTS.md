# Salaryman Champ: Tatakau Salaryman (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
`tools/skillrun.py NAME.py ...` runs any skill script from any shell.
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check: doctor, guard, smoke of the original disc)
- Build:    `python -X utf8 tools/build.py` -> build/salaryman_en.bin + .cue (identity by default, `--english` for the translation, `--marker` for engine and IDs). Full width check: `python -X utf8 tools/marker_check.py`.
- Identity: `python -X utf8 -m pytest -q tests/test_identity.py` (slow, excluded from pre-commit)
- Extract:  `python -X utf8 tools/extract.py` (original disc to missing files in `script/` only, layout in `docs/re/text.md`)
- Text:     `tools/batches.py` (script), `tools/gfx.py build|sheet|check` (`gfx/*.tsv` to sprites), `tools/movie.py` (opening movie: captions, and `gfx/footage.tsv` for its play scenes). Phase-6 check: `python -X utf8 tools/translate_check.py`; phase 7 (builds and compares the discs): `tools/insert_check.py` (`verify.py` holds the checks; `tools/loads.py` rewrites `docs/loads.tsv`)
- Tour:     `python -X utf8 tools/tour.py build/salaryman_en.cue work/qa/<name> [scene ..] [--cases] [--play mash,slow]` (cold boots; forced screens: `tools/debug/cases.tsv`); every quiz question: `tools/quiztour.py`
- QA check: `python -X utf8 tools/qa_check.py` (phase 8: smoke, sprite and text coverage, centring, visual verdicts). A new build needs `tools/qa_round.py` first (tours, sheets, chunks)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skillrun.py emu.py build/salaryman_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title; original disc: `"rom/Salaryman Champ - Tatakau Salaryman (Japan).cue"`)
- Warp:     `python -X utf8 tools/skillrun.py emu.py build/salaryman_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames N --debugger` (names and N: `tools/debug/scenes.tsv`; all states: phase-2 check in `docs/status.json`; never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version 1.0` (local xdelta and ZIP in `release/`, needs QA records and playtests in `docs/bugs.md`. Never publish without the user.)
- Unpack:   from `work/disc/`: `../../tools/mkpsxiso/*/dumpsxiso.exe -x tree -s layout.xml "../../rom/Salaryman Champ - Tatakau Salaryman (Japan).cue"` (relative `-x`, or the rebuild packs the wrong tree)

## Paths
- Original disc: `rom/Salaryman Champ - Tatakau Salaryman (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). One MODE2/2352 track, boot file `SLPM_868.20`.
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip; gitignored), BIOS `tools/bios/scph5500.bin`. Also `tools/mkpsxiso/` (v2.30), `tools/xdelta3/` (v3.1.0), `tools/armips/` (v0.11.0). Refetch with `tools/skillrun.py fetch_emu.py pcsx|psx-bios|mkpsxiso|xdelta3|armips`; versions in `tools/*/SOURCE.txt`.
- Unpacked disc: `work/disc/tree/`, `work/disc/layout.xml`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Without a Start press the disc sits on a black screen (the opening movie doesn't draw in PCSX-Redux): every route from a cold boot starts with `tools/routes/boot.txt`'s steps.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
