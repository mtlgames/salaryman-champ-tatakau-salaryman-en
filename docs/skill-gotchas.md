# Skill gotchas

- emulator-qa.md §PCSX-Redux: to see the BIOS card browser on qa-3, explicitly pass `-no-fastboot`, mount the disc and call `PCSX.CDRom.openLid()` early. Omitting `-fastboot` alone can leave it enabled in portable settings.
- emulator-qa.md §Screenshots: SCPH-5500's interlaced card browser gave 640×478 shots. Even-divisor sheets sampled only dark scanlines. Check the original PNG at full resolution.
- pipeline.md §Width gate: an animated wrong-answer X crossed the first 7 px of an otherwise clear answer row. Check both sides of every line with feedback visible.

- pipeline.md §Extract (PS1): a MIPS shift such as `0x00081840` can look like a pointer into a KUSEG text pool. Disassemble the referring word before recording a pointer or splitting a field.

- emulator-qa.md / warp.lua.template: `scene_states.py regen` passes no route, so a warp that must press through menus queues the presses itself (`L.press(spec, frames)` at script load, PS1 driver).
- emulator-qa.md §Hooks: a PCSX exec breakpoint in overlay memory also fires in every other overlay loaded at that address; check the instruction bytes at pc before writing registers.

- emulator-qa.md / setup.md: `emu.py --selfcheck` passed here while the idle run was black, because only the Start run must show content. Look at a no-input contact sheet of the original too: it exposed an opening movie PCSX-Redux never draws or leaves.
- setup.md: `emu.py --show` opens no PS1 window. Keys posted with `PostMessage` to the PCSX-Redux window (qa-3, also after WM_ACTIVATE/WM_SETFOCUS) never reach the pad (`pad.getButton` stayed false), so the GUI keyboard check needs a person or real focus.

- graphics.md §Edit and re-import: a rebuilt sprite block can render fine in a viewer and still hang the game: here the chunk finder steps to offset + size without aligning. Compare chunk sizes modulo 4 and 16 with the originals before looking elsewhere.
- graphics.md §Survey: blocks that look like dither noise at 4bpp may be 8bpp pictures with text on them. Try 256 colours before writing "no Japanese".
- platform-ps1.md §FMV: captions in an MDEC movie can be replaced by re-encoding only the touched macroblocks (`tools/mdec.py`, `tools/movie.py` here): 2,222 of 9,112 sectors changed and the whole patch is 5.4 MB.
- platform-ps1.md §FMV: recorded gameplay inside a movie counts as graphics text too (the phase-6 review failed on it). The game's own English sprites can be laid over the footage: find the place by the original sprite, fit one affine colour matrix per scene (a fit per channel gives faded, blotchy letters), and erase all original ink before filling in the ground (`tools/footage.py` here).
- translation.md §Story pass: `qa_gate.py check` compares verdicts with the saved chapter files, not with the script, so an edited line passes on its old review. Write the chapters again into a temporary folder and compare (`tools/translate_check.py` here); use `batches.py lint`, since `check` accepts blank English. It also sees only the chapters the manifest lists: require one row per chapter with the current hash, or a chapter left out of the manifest passes unreviewed.
- graphics.md §Edit and re-import: `gfx.py sheet` here shows `work/gfx`, which only `gfx.py build` refreshes (the disc build draws its own): run `build` first. It also takes any argument as the output folder; `sheet --help` wrote original art into the repo, and `git add -A` picked it up. Stage by name.
- setup.md: 10-12 Python worker processes with numpy and OpenCV used up the Windows paging file ("paging file is too small", broken process pool). Cap pools at 5-6 and don't run two at once.
- graphics.md §Edit and re-import: a redraw drawn "over the original" needs a machine check for leftovers: original pixels of the cleared colours that carry on past the edge of the cleared rect (`cut_strokes` in `tools/gfx.py`). It found five sprites with Japanese remnants or cut art that sheet reviews had passed.
- translation.md §Review: a codex review through `review_agent.py` can lose its shell (`CreateProcessAsUserW failed: 5`) and still finish by reading through its MCP tools; read the whole log before trusting a short report.
- pipeline.md §Checks (load buffers): "a grown entry ends before the next buffer address" is too strict when buffers are reused per scene. Log each archive read's destination (fifth argument, on the stack) and count only the buffers the same scenes use (`tools/loads.py`, `verify.buffers` here).
- tools: `disasm.py dis work/disc/tree/SLPM_868.20 800203d4 60` printed nothing and exited 0 here; a direct capstone script worked. Don't name that script `dis.py`.
- pipeline.md §Checks: a build and its verifier must not draw from the same loose unpacked files: damage there passes both. Decode sources from the original archive being patched, and separately require untouched sprites to decode as in the original.
- emulator-qa.md §Tour: hook the game's own sprite draw instead of looking for sprites in the screenshots. A Lua hook on the object draw handlers logs block, sprite and place at every shot (`tools/debug/drawn.lua`): exact, seconds instead of minutes, blind to palettes and scaling. It showed at once that 16 of 27 title cards used another card's layout list, a bug two reviews and a tour had passed.
- graphics.md §Edit and re-import: lists in a file are not always in the order the game indexes them. Find the pointer table (here 28 pointers, one unused) and assert something tying each list to its art: every list names exactly the sprites of its own block.
- platform-ps1.md: a sprite 256 px or wider needs two primitives; code that allocates one object draws only the left half. Keep redrawn words narrower.
- graphics.md §Survey: render survey sheets in the sprite's own palette and once more with the used colours spread from black to white: a giant 問題 was missed because the sheet showed it nearly black on black.
- emulator-qa.md §Tour: rare text (win and fail stamps, other ranks, multitap labels) can be forced from Lua: rotate the rank table in RAM, reseed the random numbers, or put another sprite into a similar one's place (`ranks.lua`, `swap.lua`).
- tools: `review_agent.py --image` takes one file: repeat the option per picture, or all but the first are dropped.
