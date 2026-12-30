# KanoYan: Kanojo ga Yanjattara Dousuru no? - English Translation Patch v{VERSION}

Unofficial English fan translation patch for **KanoYan: Kanojo ga Yanjattara Dousuru no?**
(かの☆やん 彼女がやんじゃったらどうするの？, PSP, NPJH-00125, System Prisma, 2012).

This archive contains only an xdelta3 patch and this README. No copyrighted game data or pre-patched ISOs are included.
You must supply your own unmodified Japanese ISO dump.

## Supported base ISO

- **Base ISO (NPJH-00125):** {BASE}
- **Patched ISO (v{VERSION}):** {PATCHED}

## How to patch

Use **Delta Patcher** (GUI) or **xdelta3** (command line) with your unmodified Japanese ISO:

### Delta Patcher (recommended)
1. Open Delta Patcher.
2. Select your unmodified Japanese `.iso` as the **Original file**.
3. Select `KanoYan_EN_v{VERSION}.xdelta` as the **XDelta patch**.
4. Click **Apply patch**.

### Command line (`xdelta3`)
```sh
xdelta3 -d -B 253886464 -s "KanoYan Kanojo ga Yanjattara Dousuru no.iso" KanoYan_EN_v{VERSION}.xdelta kanoyan_en.iso
```

## Important notes

- **Cold boot:** Start the patched ISO from a cold boot (or an in-game save). Do not load savestates created on the
  Japanese ISO or an earlier patch version, as they hold stale RAM pointers and graphics.
- **Emulator tested:** Tested in **PPSSPP only** (a headless QA build). The normal windowed
  PPSSPP should behave the same, but was not tested. Real PSP / PS Vita (Adrenaline) hardware has not been verified yet.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (all routes, epilogues, bad endings) | Translated |
| Menus, tutorials, puzzle HUD, system prompts, save metadata | Translated |
| Title screen, UI graphics, tutorial cards, XMB/save icons | Translated (the `かの☆やん` logo stays Japanese with the English subtitle "What If She Goes Yandere?") |
| Credits roll | Translated (usual Japanese name readings) |
| Name entry | Not applicable (fixed protagonist, Haruki Sakura) |
| Voiced lines | Original Japanese audio |
| Unused developer diagnostics & legacy tables | Untouched (unreachable in gameplay) |

## Known issues

- Tested in PPSSPP only; real PSP/Vita hardware and PSP firmware XMB display have not been tested on hardware.
- Two lines keep the same wrong speaker nameplate as the original Japanese game (one narration line under Fuyuki and one
  Chiwa line without a plate).
- Staff roll credits use standard readings for staff names where no official English spelling is confirmed.

## Credits & licence

- **Original game:** (c) 2012 System Prisma. Unofficial fan translation, not affiliated with System Prisma.
- **Graphics font:** Nunito (SIL Open Font License 1.1).
- **Source, bug reports & updates:** https://github.com/mtlgames/kanoyan-kanojo-ga-yanjattara-dousuru-no-en
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google). Corrections and bug
  reports are welcome. Do not share pre-patched ISOs.
