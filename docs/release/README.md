# Salaryman Champ — Fighting Salaryman

Unofficial English patch v{VERSION} for the Japanese PlayStation game **Salaryman Champ: Tatakau Salaryman**.
This package contains an xdelta patch and this guide. Supply your own disc dump. Please share only the patch.

## Check your disc

Use the single-track [Japanese edition SLPM-86820](http://redump.org/discs/quicksearch/slpm-86820/).
The BIN filename is `Salaryman Champ - Tatakau Salaryman (Japan).bin`.

- Original BIN — {BASE}
- Original MD5 — `8301784761f831c664a562681690ff92`
- English BIN — {PATCHED}

## Apply the patch

1. Keep the original BIN and CUE together in a safe place. Extract the ZIP into a separate folder.
2. In an xdelta3 patcher, select the Japanese BIN as the source and the included .xdelta as the patch.
   Save the output as `salaryman_en.bin`. For the command line, put a copy of the source BIN beside the patch and run

   ```sh
   xdelta3 -d -B 187647264 -s "Salaryman Champ - Tatakau Salaryman (Japan).bin" Salaryman_Champ_EN_v{VERSION}.xdelta salaryman_en.bin
   ```

3. Save the following three lines as `salaryman_en.cue` beside the new BIN.

   ```text
   FILE "salaryman_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```

4. Cold boot the new CUE. A state from another disc or patch can restore old code and graphics.
   Press Start to skip the opening, then Start at the title. Circle confirms menu choices.

## Translation status

| Part | English patch |
| --- | --- |
| Menus, instructions, results and staff credits | English |
| 27 minigames, rank titles and signs | English |
| Quiz | All 236 questions and the questions about your session are in English |
| Name entry and memory card | English labels, original uppercase keyboard, main title only on the card |
| Title and opening | Original Japanese logo with English subtitle, English captions and gameplay footage |
| Music and voices | Original audio, no English dub |

## Known issues and changes

- Tested in PCSX-Redux qa-3 with a Japanese SCPH-5500 BIOS. The opening stays black in this emulator until
  you press Start. We checked the translated movie as decoded frames. Playback on hardware is unverified.
- As on the original disc, badges can briefly cover quiz text and Press Start can overlap the copyright line.
  Tiny, illegible decorative print on magazine covers and signs remains as drawn.
- The memory card browser has room for 21 characters, so the subtitle is omitted.
- Some Japanese wordplay was adapted. The multiple-of-four question now offers 3706 in place of 3708,
  leaving 3516 as the only correct answer.

## Credits and feedback

Original game © Success / Konami. Unofficial fan translation by the mtlgames project with extensive AI
assistance from Claude and OpenAI Codex. No affiliation with the original developers or publishers.
See the [project and font credits](https://github.com/mtlgames/salaryman-champ-tatakau-salaryman-en/blob/main/docs/fonts.md).
[Report a problem](https://github.com/mtlgames/salaryman-champ-tatakau-salaryman-en/issues) with the version,
emulator and a screenshot or savestate. Please do not distribute pre-patched discs.
