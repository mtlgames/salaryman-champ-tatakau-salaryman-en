# Graphics brief - Salaryman Champ: Tatakau Salaryman (PS1)

Redraw Japanese text drawn as graphics in English. Everything goes through `tools/gfx.py`; no image is edited by hand.

## Read first
1. `docs/re/graphics.md`: the survey (which sprites hold Japanese) and how the loader uses sprite sizes, pivots and palettes.
2. The docstring of `tools/gfx.py`: columns and options of `gfx/text.tsv`. `gfx/titles.tsv` holds the 27 title cards.
3. `glossary.md`, `docs/style-reference.md`, `docs/fonts.md`. Only fonts under `fonts/`.

## Rows
- One row per picture. Joined pieces (`0+1`) are one row. A sign inside a bigger picture uses `keep` plus a `clear`,
  `wipe`, `oval` or `copy` over the Japanese, then a `rect` for the English.
- Pick the style whose Japanese lettering it replaces (`STYLES` in `tools/gfx.py`); add a style only for a new class of
  lettering, with its palette indices measured from the original.
- Full words: shrink or condense before rewording, reword before abbreviating.
- Tiny signs (5 px letters) use `tiny`, 9 px ones `small`.

## Check
- `python -X utf8 tools/gfx.py build` ends with `0 problems`; `gfx.py check` also compares the rows with the survey.
- `python -X utf8 tools/gfx.py sheet work/sweep/en BLOCK` and look at every pair: readable, no Japanese left, no artwork
  damaged. Then the scene in a cold-booted build.
