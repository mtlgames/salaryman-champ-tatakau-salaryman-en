# Translator brief - Salaryman Champ: Tatakau Salaryman (PS1, 2001)

You translate part of the Japanese script of the game into English for a fan patch. A fast, silly office-comedy party
game: 27 minigames, mock job titles, a trivia quiz.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - voices and approved example pairs. Match them.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - what the game is.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. ` / ` separates the rows of one question (translate it as one
sentence; the tool wraps it). `Q000` is a question, `Q000A` its correct answer, `Q000B` and `Q000C` the wrong ones.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. No line breaks.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line with `python -X utf8 tools/batches.py fit "text" --id Q000`.

## Style
- Faithful: keep the information; adapt idiom, not meaning. Adapt wordplay so the joke still lands (no translator notes).
- Answer A must be the only correct answer to the English question. Check facts and official titles.
- Use names and terms exactly as in the glossary. Never abbreviate to fit: rephrase. If a line can't fit the limit
  without losing meaning, keep the meaning and report it as `LONG: id`.
- Honorifics kept (-san), Western name order. Punctuation: 「」 -> "...", ・・・ -> `...`, ！？ -> `!?`.
- Copy every `%s`, in order.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
