# Skill gotchas

- pipeline.md §Extract (PS1): a MIPS shift such as `0x00081840` can look like a pointer into a KUSEG text pool. Disassemble the referring word before recording a pointer or splitting a field.

- emulator-qa.md / warp.lua.template: `scene_states.py regen` passes no route, so a warp that must press through menus queues the presses itself (`L.press(spec, frames)` at script load, PS1 driver).
- emulator-qa.md §Hooks: a PCSX exec breakpoint in overlay memory also fires in every other overlay loaded at that address; check the instruction bytes at pc before writing registers.

- emulator-qa.md / setup.md: `emu.py --selfcheck` passed here while the idle run was black, because only the Start run must show content. Look at a no-input contact sheet of the original too: it exposed an opening movie PCSX-Redux never draws or leaves.
- setup.md: `emu.py --show` opens no PS1 window. Keys posted with `PostMessage` to the PCSX-Redux window (qa-3, also after WM_ACTIVATE/WM_SETFOCUS) never reach the pad (`pad.getButton` stayed false), so the GUI keyboard check needs a person or real focus.
