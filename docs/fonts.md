# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/quiz.txt` | Original hand-drawn bitmap alphabet for this project | MIT | yes | Quiz and generated result questions | 95 printable ASCII glyphs, 8×8 source, 8×15 on screen |
| `fonts/Anton-Regular.ttf` | Google Fonts, Anton 2.116 (`Anton-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Rubber stamps | none |
| `fonts/Bangers-Regular.ttf` | Google Fonts, Bangers 2.100 (`Bangers-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | The splash wipe | none |
| `fonts/LilitaOne-Regular.ttf` | Google Fonts, Lilita One 1.002 (`LilitaOne-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Banners, menus, speech, movie slogans | none |
| `fonts/TitanOne-Regular.ttf` | Google Fonts, Titan One 1.001 (`TitanOne-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Title cards, headings, movie captions | none |
| `fonts/Jersey10-Regular.ttf` | Google Fonts, Jersey 10 1.001 (`Jersey10-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Small pixel labels | none |
| `fonts/Micro5-Regular.ttf` | Google Fonts, Micro 5 1.001 (`Micro5-OFL.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Tiny signs, copyright line | none |
| `fonts/LiberationSerif-Bold.ttf` | Liberation Fonts 2.1.5, Serif Bold (`LICENSE-Liberation.txt`) | SIL OFL 1.1 | yes: only drawn pixels are in the patch, not the font | Wedding toast and phone phrase cards | none |
| `fonts/LiberationSansNarrow-Bold.ttf` | Liberation Fonts 1.07.5, Sans Narrow Bold (`LICENSE-LiberationNarrow.txt`) | GPL 2 with font exception | yes: only drawn pixels are in the patch, not the font | Rank titles, name-entry keys, signs | none |

The memory card browser draws Shift-JIS with the console's own font. The patch includes no BIOS data.
