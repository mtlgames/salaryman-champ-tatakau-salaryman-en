# Salaryman Champ: Tatakau Salaryman English translation

Unofficial English fan translation of **Salaryman Champ: Tatakau Salaryman** (PlayStation, Success / Konami, 2001): the
source text and tools that build the patch.

**Work in progress: there is no patch to download yet.** This repository holds no game data you can play; you need your
own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Menus, instructions, system messages | Not started |
| Title screen, logos, graphics with text | Not started |
| Songs, voiced lines, credits roll | Not started |

Progress: [docs/status.md](docs/status.md).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Not possible yet: `tools/build.py` comes with the identity build. It will need Python 3.12+ and your own dump of the
Japanese disc:

```sh
git clone https://github.com/mtlgames/salaryman-champ-tatakau-salaryman-en
cd salaryman-champ-tatakau-salaryman-en
git config core.hooksPath tools/hooks
# copy your dump to: rom/Salaryman Champ - Tatakau Salaryman (Japan).bin (and .cue)
#   (187,647,264 bytes, SHA-1 a3aea9a68e8b0661699294058f38b86e86c1d76c; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Success's and Konami's and is included
only so the translation can be checked against it. Salaryman Champ: Tatakau Salaryman is (c) Success / Konami; this
project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
