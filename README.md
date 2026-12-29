# Salaryman Champ: Tatakau Salaryman English translation

Unofficial English fan translation of **Salaryman Champ: Tatakau Salaryman** (PlayStation, Success / Konami, 2001).
Fight your way from Debt Hell to Tycoon in 27 minigames for one to three players.

![Title](docs/screenshots/01-title.png) ![Quiz](docs/screenshots/02-quiz.png)
![Stamping game](docs/screenshots/03-stamping.png) ![Options](docs/screenshots/04-options.png)

**[Download the English patch v1.0](../../releases/latest)**. This repository contains the translation and tools.
You need your own dump of the Japanese game. Please share only the patch.

[Report a bug](../../issues/new/choose) with your emulator, patch version and a screenshot or savestate.

## Translation status

| Part | Status |
|---|---|
| Menus, instructions, results and staff credits | English |
| All 27 games, rank titles and signs | English |
| 236 quiz questions and generated questions about your session | English |
| Name entry and saves | English labels and original uppercase keyboard |
| Title and opening movie | Japanese logo with English subtitle, English captions and recorded gameplay |
| Music and voices | Original audio, no English dub |

Progress: [docs/status.md](docs/status.md).

## Apply the patch

Use the single-track [Japanese disc SLPM-86820](http://redump.org/discs/quicksearch/slpm-86820/).
Check the BIN before patching.

- `Salaryman Champ - Tatakau Salaryman (Japan).bin`
- 187,647,264 bytes, CRC32 1CB61BD1, SHA-1 a3aea9a68e8b0661699294058f38b86e86c1d76c
- MD5 `8301784761f831c664a562681690ff92`

Extract the ZIP and use xdelta3 on a copy of the Japanese BIN. The enclosed README lists the patched hashes.

```sh
xdelta3 -d -B 187647264 -s "Salaryman Champ - Tatakau Salaryman (Japan).bin" Salaryman_Champ_EN_v1.0.xdelta salaryman_en.bin
```

Save these lines in `salaryman_en.cue` beside the new BIN.

```text
FILE "salaryman_en.bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

Cold boot the new CUE. Loading an older savestate can bring back the previous disc's graphics and code.
Press Start to skip the opening, then Start at the title. Circle confirms menu choices.

## Known issues and changes

- Tested with PCSX-Redux qa-3 and the Japanese SCPH-5500 BIOS. The opening stays black in this emulator until
  you press Start. The translated movie was checked as decoded frames. Hardware playback is unverified.
- As in the original, badges sometimes cover quiz text and Press Start can overlap the copyright line.
  Tiny, illegible decorative print on magazine covers and signs remains as drawn.
- The memory card browser's 21-character limit leaves room for the main title only.
- Some wordplay was adapted for English. Q190 now offers 3706 in place of 3708 so only 3516 is divisible by four.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

On Windows, use Python 3.12+, the translate-retro-game skill and a Japanese PlayStation BIOS.
See [AGENTS.md](AGENTS.md) for tool versions and paths. Put the original BIN and CUE in `rom/` and
your BIOS at `tools/bios/scph5500.bin`. From PowerShell in the repository root, run

```powershell
git config core.hooksPath tools/hooks
python -m pip install numpy pillow opencv-python pytest
python -X utf8 tools/check_rom.py
foreach ($tool in 'mkpsxiso','armips','pcsx') { python -X utf8 tools/skillrun.py fetch_emu.py $tool }
New-Item -ItemType Directory -Force work/disc
Push-Location work/disc
../../tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x tree -s layout.xml "../../rom/Salaryman Champ - Tatakau Salaryman (Japan).cue"
Pop-Location
python -X utf8 tools/marker_check.py
python -X utf8 tools/build.py --english
python -X utf8 tools/check.py
```

Boot `build/salaryman_en.cue`. The marker step produces the width checks needed on a fresh checkout.
The [release check](docs/status.json) also requires the local emulator tours and review verdicts.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Success's and Konami's and is included
only so the translation can be checked against it. Salaryman Champ: Tatakau Salaryman is (c) Success / Konami; this
project is not affiliated with them. Do not share patched discs.

The mtlgames translation project used extensive AI assistance from Claude and OpenAI Codex. Corrections are welcome.
