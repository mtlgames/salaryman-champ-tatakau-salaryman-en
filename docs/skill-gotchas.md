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
