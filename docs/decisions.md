# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers for harness runs, given before the project started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | The skill's default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: carry on through every checkpoint. Never create a GitHub release or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-28 | Existing saves or savestates | - | None provided: build the debug tool. |
| D8 | 2026-12-28 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` / `vqa.py`. |
| D9 | 2026-12-29 | Local release scope under D6 | change original presentation or keep it and document limits | Unattended default for v1.0. Preserve the original uppercase keyboard, brief badge overlaps, unreadable background marks and audio. Keep the main title in the 21-cell save slot. Document the PCSX-Redux movie limitation and separate frame review in both READMEs. D5 covers the logo. Hardware playback remains untested. |
| D10 | 2026-12-29 | Publish v1.0 | - | The owner asked to publish: public repo and GitHub release v1.0, then clean the disk. Replaces D6's "never create a GitHub release or change the repo's visibility" for v1.0 only. |
