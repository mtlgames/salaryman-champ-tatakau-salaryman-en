# Movie and audio

## OPENING.STR (verified: decoded with ffmpeg)

320×240, 15 fps, MDEC video with XA audio, 9,112 sectors stored as 2336 bytes. To view:
`python $SKILL/scripts/str2352.py work/disc/tree/OPENING.STR work/re/opening.str`, then ffmpeg reads it (psxstr).

Every frame has 9 video sectors (18,144 bytes at most), bitstream version 3, quantiser 1 to 14. `tools/mdec.py` decodes and
encodes it: 71 of 71 sampled frames came back byte-identical, EDC and ECC included (`tools/mdec.py MOVIE.STR 13`).

Voice in the movie: not checked.

### English captions

`gfx/movie.tsv` holds the text, `tools/movie.py` redraws it and `tools/build.py --english` puts the result on the disc.
Only the 16 x 16 blocks a caption touches are encoded again: 254 frames, 2,222 of 9,112 sectors (about 5 MB before
compression). Frames, counted from 1:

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

Left Japanese: text inside the recorded play scenes (title cards flashing by, quiz box 406-450, stills 634-646, play from
671), because it is footage of the original game, and the logo at the end (866-900, decision D5).

To check: `tools/movie.py sheet OUT.png 185-400/9` shows original and English side by side; on the built disc, unpack
OPENING.STR and decode it with ffmpeg (done: all 911 frames decode, mean difference to `tools/mdec.py` under 0.8 of 255).

## Emulator

With no input PCSX-Redux shows black and video memory gets no movie frame (checked at frame 2000): the movie does
not decode there. Start skips it (`tools/routes/boot.txt`). A translated movie must be checked by decoding the
built disc with ffmpeg, or in another emulator.

## XA01.XA, XA02.XA

Eight stereo 37.8 kHz channels each. Music or voices: not listened to (guess: mostly music; the credits list a
voice cast and a theme song). No on-screen text depends on them.
