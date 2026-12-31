# KanoYan: Kanojo ga Yanjattara Dousuru no? English translation

Unofficial English fan translation of **KanoYan: Kanojo ga Yanjattara Dousuru no?** (かの☆やん 彼女がやんじゃったらどうするの？,
PSP, NPJH-00125, System Prisma, 2012): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own unmodified dump of the Japanese game. Do not share pre-patched ISOs.

**Stuck?** Read the [player's guide](docs/guide/index.md): walkthroughs, stepwise hints and answers, with spoilers folded away.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (all routes, epilogues, bad endings) | Translated |
| Menus, tutorials, puzzle HUD, system prompts, save metadata | Translated |
| Title screen, UI graphics, tutorial cards, XMB/save icons | Translated (the `かの☆やん` logo stays Japanese with the English subtitle "What If She Goes Yandere?") |
| Credits roll (`STAFF00`) | Translated (usual Japanese name readings) |
| Name entry | Not applicable (fixed protagonist, Haruki Sakura) |
| Voiced lines | Original Japanese audio |
| Unused developer diagnostics & inherited legacy tables | Left untouched (unreachable in gameplay; see `docs/jp_exceptions.tsv`) |

## Base ISO & compatibility

Apply the xdelta3 patch to an unmodified dump of the Japanese PSP release (NPJH-00125):

- **File:** `KanoYan Kanojo ga Yanjattara Dousuru no.iso`
- **Size:** 253,886,464 bytes
- **CRC32:** `6809AB7D`
- **MD5:** `b6fd2667716fccf215265b1ee15505a7`
- **SHA-1:** `68cc9e5fbd6a8f41114422ee44afd711f49d153f`

**Emulator tested:** PPSSPP only (the headless QA fork `qa-4`). The normal windowed PPSSPP should behave the same, but was not tested. Not yet tested on real PSP or PS Vita (Adrenaline) hardware.

**Cold-boot note:** Always start the patched ISO from a cold boot (or an in-game save). Do not load savestates created on the Japanese ISO or an earlier patch version, as they retain old RAM pointers and textures.

## Known issues

- Tested in PPSSPP only; real PSP/Vita hardware and PSP XMB display (`PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`) are unverified on hardware.
- Two lines keep the same wrong speaker nameplate as the original Japanese game (`000a01cb` narration under Fuyuki and `000a1fb6` Chiwa's line with no plate).
- Staff roll credits use standard readings for staff names where no official English spelling is confirmed.
- See [Issues](../../issues) for any player-reported bugs.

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

## Credits

- **Original game:** System Prisma (2012)
- **Graphics font:** Nunito (SIL Open Font License 1.1; see `docs/fonts.md` and `fonts/Nunito-OFL.txt`)
- **Translation & tools:** Minh-Nhat Ton-That (mtlgames) and contributors

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is System Prisma's and is included only so
the translation can be checked against it. The game is (c) 2012 System Prisma; this project is not affiliated with them.
Do not share pre-patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google). Corrections are very welcome.
