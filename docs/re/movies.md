# Movie and audio

## OPENING.STR (verified: decoded with ffmpeg)

320×240, 15 fps, MDEC video with XA audio, 9,112 sectors stored as 2336 bytes. To view:
`python $SKILL/scripts/str2352.py work/disc/tree/OPENING.STR work/re/opening.str`, then ffmpeg reads it (psxstr).

Japanese drawn into the picture: the minigame title cards flashing by, `負けるな！`, `人生の階段を駆け上がれ！`, the
category captions (`連打ゲーム` `三択ゲーム` `タイミングゲーム` `クイズもあるぞ！`) with their slogans, and the logo at the
end. Translating it means re-encoding those frames (`references/platform-ps1.md` §FMV): the patch then carries the
game's own footage, so measure its size before choosing a method. Voice in the movie: not checked.

## Emulator

With no input PCSX-Redux shows black and video memory gets no movie frame (checked at frame 2000): the movie does
not decode there. Start skips it (`tools/routes/boot.txt`). A translated movie must be checked by decoding the
built disc with ffmpeg, or in another emulator.

## XA01.XA, XA02.XA

Eight stereo 37.8 kHz channels each. Music or voices: not listened to (guess: mostly music; the credits list a
voice cast and a theme song). No on-screen text depends on them.
