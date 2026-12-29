# Game flow: scripts, stages, debug warp

Addresses are RAM addresses for the dump in `rom.sha1`. EXE and overlay data hold them without the 0x80000000 bit.
Verified = the debug tool depends on it (`tools/debug/scenes.tsv`, 47 scenes).

## Script VM (verified)

- 0x80020058 starts a task: a0 = parent, a1 = descriptor, a2 = argument.
- Task 0x000422C0 runs a command list. Its argument is a script struct (word 0 = list, words 1-2 = follow-up lists).
- Command words index the handler table at 0x800422D8 (13 ops). Seen: 0 end; 1 `[task id, arg]` run task;
  2 `[entry, dest]` and 3 `[entry]` load a `TATASALA.BIN` entry; 4 `[n]` sound; 7 and 10 end or jump a list.
- Task ids (table 0x800421A4) used by scripts: 0 entry screen, 2 "N games left", 3 minigame (arg = game number),
  6 final result, 7 game over, 8 credits, 9 name entry, 10 best-10.

## Stage sequence (verified)

- Table 0x80010050: 34 script structs, one per stage of the main mode, ended by 0xFFFFFFFF. 0 = entry screen,
  1-31 = the 27 games (the quiz twice) with "N games left" at 21, 26, 30; 32 = final result, 33 = credits.
- The index is in the task data at +4; 0x800143F8 advances it. It is read at 0x80014514 (v0) and the struct
  pointer is passed to task start at 0x80014530 (a2). `tools/debug/warp.lua` rewrites one or the other.
- Script structs outside the table: 0x000450B0 name entry, 0x000450B8 best-10, 0x000450C0 game over.

## Attract loop (verified by shots)

Idle on the title: banners (entry 15), demo games, rank ladders (entries 11 and 13). The loader functions are at
table 0x80042108.

## Wedding speech replay (verified by draw logs before and after the patch)

Overlay entry 125 at 0x6B880. After the last choice each player's toast slides past from the left: 0x8006D3F0 sets up
six pieces (126z 5-34), centre x -24 for the first and 40, 40, 44, 56, 56 px behind the one before for the rest;
0x8006DBE0 waits 120 frames, then moves each piece 1 px on two frames of three until it is 144 px into the player's
window (96 px wide). THAT'S ALL! comes on a timer, about 540 frames into the slide. English pieces are up to 64 px wide, so the
build sets 66, 72, 72, 72, 72 and moves on seven frames of eight (`SPEECH_CODE` in `tools/english.py`).

## Quiz question choice (verified: forced ids match the records on screen)

Overlay entry 165 picks `id = (59 * rand) >> 14` (0..235) at 0x8006C7E0 and 0x8006DAB4, rejects repeats, then
points at 0x8007B8BC + 186 * id. `tools/debug/quizview.lua` forces the id (at 0x8006C848 and 0x8006DB14). The first
answer in a record is the correct one (seen on ids 200 and 201); the screen shuffles them.

## Using the tool

- A scene: `python -X utf8 tools/skillrun.py emu.py "rom/<dump>.cue" --out work/qa/warp --debugger
  --script tools/debug/warp.lua --var "SCENE='<name>'" --frames N` (names and frame counts: `tools/debug/scenes.tsv`).
- All states and proof shots (about 80 s with 8 jobs): the phase-2 `check` in `docs/status.json`.
- No edited saves: the card holds options and the best-10 table only, and no scene needs one.
- Graphics rows: `python -X utf8 tools/cpt.py render work/sweep/cpt` draws every sprite of every block.
- Which entries a route loads: `tools/debug/loads.lua` (`--debugger`).
