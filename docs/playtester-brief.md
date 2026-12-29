# Salaryman Champ playtest

Play only. Write only your SESSION/report.md with the file-edit tool. No git or subagents.
Use the initialized session from the dispatch. Check the shot at step 0000, then take turns with

```
python -X utf8 tools/skillrun.py play.py SESSION circle --wait 60
python -X utf8 tools/skillrun.py play.py SESSION --wait 240 --every 60
python -X utf8 tools/skillrun.py play.py SESSION --back 1
```

Read each PNG the command prints in a separate call before deciding what to press.
For a new screen, try one input. On a known screen, use up to four at a time.
Use --every to catch timed pages and --back to replay any you missed. Stop at the goal or turn budget.
Use start to open the menu and circle to confirm. Check the button prompts for each minigame.
The quiz is timed. The first live question was selected at boot for chapter coverage.
Later questions are random. The Japanese title logo is retained by decision D5.
Check wording, choices, scoring, navigation, overflow, missing glyphs, hangs and untranslated text.
See glossary.md for names and docs/bugs.md if present for known issues.

Record the route and last step number, issues, then notes on controls. Append each issue immediately as
`- [ ] step NNNN - severity - screen - symptom and quoted text` (blocker, text or wording).
Return the whole report, even if writing it fails. State explicitly if there are no issues.
