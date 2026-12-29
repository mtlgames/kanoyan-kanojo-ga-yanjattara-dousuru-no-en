# KanoYan: Kanojo ga Yanjattara Dousuru no? English translation

Unofficial English fan translation of **KanoYan: Kanojo ga Yanjattara Dousuru no?** (かの☆やん 彼女がやんじゃったらどうするの？,
PSP, NPJH-00125, System Prisma, 2012): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from the original ISO

The build puts the English script and redrawn graphics into a copy of the Japanese disc.
You need Python 3.12+ and your own dump of the Japanese game. Everything else is derived from that dump.

```sh
git clone https://github.com/mtlgames/kanoyan-kanojo-ga-yanjattara-dousuru-no-en
cd kanoyan-kanojo-ga-yanjattara-dousuru-no-en
pip install pyeboot pillow numpy pytest                 # pytest is only for tools/check.py
# copy your dump to: rom/KanoYan Kanojo ga Yanjattara Dousuru no.iso
#   (253,886,464 bytes, SHA-1 68cc9e5fbd6a8f41114422ee44afd711f49d153f; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/kanoyan_en.iso
python -X utf8 tools/build.py --identity               # compare a temporary rebuild with the original
python -X utf8 tools/check.py                          # lint, tests and a temporary build, checked byte for byte
python -X utf8 tools/verify_build.py                   # check build/kanoyan_en.iso
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is System Prisma's and is included only so
the translation can be checked against it. The game is (c) 2012 System Prisma; this project is not affiliated with them.
Do not share patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
