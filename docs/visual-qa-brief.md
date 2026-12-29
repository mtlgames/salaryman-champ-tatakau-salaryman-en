# Visual-QA reviewer brief - Salaryman Champ: Tatakau Salaryman (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Judge
(`vqa.py` passes on only what follows this heading.) Each sheet is an English | Japanese pair: the left half is the translated build, the right half the original game at the
same frames. The game shows chance events, so a twin can hold another person, question or phrase, or be a few frames off.
- `<scene>_<n>`, `<scene>.<case>_<n>`, `titles_<n>`: three full screens at twice their size, in the order they came.
- `sprites_<block>_<n>`: pieces of screens, each redrawn picture where the game shows it, enlarged. The yellow label is
  its number and the English it should say, `/` for a line break. The label is not part of the game.
- `quiz-text_<n>`: the question and answer boxes of six quiz questions, English only; the yellow label is the question's
  number.
- `card-title_01`: the console's memory card screen. Only the save's title in the strip below is ours; the rest is the
  console's own Japanese.

An `issue` is any of:
- Japanese still visible in the English half (list below: what stays);
- text overflowing a box, clipped by a frame, or running off the screen where the original's doesn't;
- a word that is cut, a letter that is missing or damaged, text you can't read at this size;
- text off-centre where the original centres it: a label in its badge, sign, bubble or button;
- garbage pixels, original strokes left beside or under the English, a patch of the wrong colour behind it;
- broken line breaks: a word split over two lines, a last line left empty that should hold text;
- an empty box or sign where the original has text;
- English that differs from the label on a sprite sheet, a spelling mistake, or a name that differs from `glossary.md`;
- on a quiz sheet: a question that makes no sense with its three answers, or an answer without its question.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`. Say which screen (row and column) or which number it is on, and what is wrong.

Standing non-bugs, `ok`:
- anything the original half shows the same way: a sign cut by the screen edge, a person or badge in front of text, words
  overlapping while they fly in, a title covered by its own effects, credits running over the picture;
- text still typing out, fading, scrolling, spinning, shrinking or growing; a scene still loading; a black or white screen;
- words sliding past the edge of the screen (`TRAINING`, `THAT'S ALL!`, `GAME OVER`), letters scattered as they arrive;
- the players' X marks and the TRAINING badge in front of quiz text; the question still being typed on a quiz screen;
- different people, questions, phrases, scores, times or ranks in the two halves;
- the logo `サラリーマンチャンプ` on the title screen and in the opening: the original logo stays, only its subtitle is
  English;
- scribbles that can't be read in the original either: print on the magazine covers in the quiz, the seal on a letter;
- `KIRIM`, `TATASALA`, `SUCCESS`, `BUNSHITSU`: the original's own Latin lettering or a kept joke;
- on a sprite sheet, a picture shown in another one's place (`Try Harder!` twice, `NO GOOD!` over a face, a street sign in
  an odd spot, `Controller Port 2-A` beside Player 1): the tour forces rare pictures onto the screen. Judge the picture.
- `PRESS START` blinking over a title card (the original does it too, on cards with text in the middle);
- menu words in a column share their left edge (`Load`, `Save`, `EXIT`), so a short word ends sooner than the one below;
- the burst behind `Training` blinks between white and blue in both games;
- title cards: the lines step to the right on purpose, so the last one can stand right of the middle;
- `PRESS START` drawn over the copyright line, and a sign that reads `FIRE EXTINGUISHER`: as in the original;
- `GET SET ...`: `SET` is stretched and squeezed sideways and pushes the dots along, as the long bar of `よーい` does;
- the yellow instructions on the green strip start at its left edge on both discs, so a short one leaves room on the right;
- rank titles (`Section Chief`, `Rising Star`) scroll up on their boards: a crop can catch one half risen over the edge;
- a crop on a sprite sheet can catch its picture while it slides or bounces in (the yellow instructions come from the
  right, `1st` from below), so its place in the crop says nothing. `tools/gfxplace.py` measures where they come to rest;
- one picture built of several sprites (the bank book) carries the label of one of them on each part;
- the blue parking signs stand one behind the other, so the front one hides half of `HERE`, as it hides half of the Japanese;
- street signs a few pixels high in the running and dashing games: too small on a full screen, they have sprite sheets;
- quiz question 79: `Prince of Stars` is a made-up perfume name in the original too;
- `CHUG!` bursts cut by the edge of a player's panel: they pop up at random places, the original's are cut the same way;
- `bar.newhire`: the tour forces `A New Hire Appears!!`, so `THAT'S ALL!` can land on top of it;
- credits: staff pseudonyms are kept as jokes, `Mo Iiya,` with its comma;
- `The phrases game` offers wrong wordings on purpose ("I am much a bridge."), and quiz answers can be jokes.

## Verdicts
One line per sheet: `id<TAB>ok|issue<TAB>what and where`.
