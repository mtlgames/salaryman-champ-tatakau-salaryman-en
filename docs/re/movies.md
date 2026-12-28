# Movie and audio

## OPENING.STR (verified: decoded with ffmpeg)

320×240, 15 fps, MDEC video with XA audio, 9,112 sectors stored as 2336 bytes. To view:
`python $SKILL/scripts/str2352.py work/disc/tree/OPENING.STR work/re/opening.str`, then ffmpeg reads it (psxstr).

Every frame has 9 video sectors (18,144 bytes at most), bitstream version 3, quantiser 1 to 14. `tools/mdec.py` decodes and
encodes it: 71 of 71 sampled frames came back byte-identical, EDC and ECC included (`tools/mdec.py MOVIE.STR 13`).

Voice in the movie: not checked.

### English captions and play scenes

`gfx/movie.tsv` holds the captions, `tools/movie.py` redraws them and `tools/build.py --english` puts the result on the disc.
`gfx/footage.tsv` lists the Japanese inside the recorded play scenes; `tools/footage.py` lays the English sprite of
`gfx/text.tsv` over the original one there (place, scale, colour and dissolve measured in the frame), or writes text over
lettering that is no sprite. Only the 16 x 16 blocks that change are encoded again: 382 frames, 3,325 of 9,112 sectors.
Frames, counted from 1:

| Frames | Caption |
|---|---|
| 185-200 | `課長がなんだ`, spins in, dissolves |
| 202-220 | `部長がど～した` |
| 221-236 | `負けるな！` |
| 237-265 | `人生の階段を` slides in, `駆け上がれ！` typed from 245 |
| 266-309 | `連打ゲーム` and three lines |
| 315-350 | `三択ゲーム` and three lines |
| 356-399 | `タイミングゲーム` and three lines |
| 406-451 | `クイズもあるぞ！` and two lines |
| 488-492 | `ミニゲーム数 27 ＆クイズ！` |

| Frames | Play scene with Japanese in it |
|---|---|
| 236-264 | results staircase: rank titles, `1位` stamps (236 is a dissolve) |
| 266-399 | strips of minigames scrolling behind the three captions |
| 406-451 | quiz box: question 12 in the game's own font (`QuizScene` in `tools/movie.py`), `そこまで！`, dissolve at 449-451 |
| 456-480 | spinning clips of minigames |
| 626-645 | stills of the hosts, with their signs and the `問題` card |
| 651-794 | full-screen play: signs, controls, `まぜる` 671, `イッキ` 790 |
| 869-898 | logo: subtitle `Fighting Salaryman` |

Left Japanese: the main title in the logo (869-898, decision D5). Scribbles that cannot be read in the original either stay
as they are: door plates 680-684, papers on the stairs 675-679, bar poster 785-789, bottle labels 775-779.

To check: `tools/movie.py sheet OUT.png 185-400/9` shows original and English side by side (codex reviewed 118 such pairs
over all scenes and transitions: no readable Japanese left, four minor smears); on the built disc, unpack
OPENING.STR and decode it with ffmpeg (done: all 911 frames decode, mean difference to `tools/mdec.py` under 0.8 of 255).

## Emulator

With no input PCSX-Redux shows black and video memory gets no movie frame (checked at frame 2000): the movie does
not decode there. Start skips it (`tools/routes/boot.txt`). A translated movie must be checked by decoding the
built disc with ffmpeg, or in another emulator.

## XA01.XA, XA02.XA

Eight stereo 37.8 kHz channels each. Music or voices: not listened to (guess: mostly music; the credits list a
voice cast and a theme song). No on-screen text depends on them.
