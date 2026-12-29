# KanoYan: Kanojo ga Yanjattara Dousuru no? (かの☆やん 彼女がやんじゃったらどうするの？, PSP, NPJH-00125) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. Run a skill script with `python -X utf8 tools/skill.py <script>.py ...`; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Clone setup: `git config core.hooksPath tools/hooks`
- Build:    `python -X utf8 tools/build.py`  -> `build/kanoyan_en.iso` (checks the dump against `rom.sha1` first). Add `--identity` to compare a temporary no-edit rebuild with the original.
- Extract:  `python -X utf8 tools/extract.py --check` (original ISO only). Use `--dump` to create missing script files.
- Markers:  `python -X utf8 tools/marker.py --check` (pyeboot, original ELF, cold-boot shots and width gate, see `docs/re/engine.md`).
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Verify:   `python -X utf8 tools/verify_build.py`  (built ISO: writes as planned and in range, every pointer reads English, pictures in)
- Text:     `python -X utf8 tools/batches.py lint` (whole script); change English with `batches.py fix FILE`; reviews: `tools/review.py`
- Graphics: `python -X utf8 tools/gfx.py [NAME] [--check]` (redraws in `work/gfx_en/`, JP|EN pairs in its `sheets/`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/kanoyan_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke --timeout 3600`
- States:   `python -X utf8 tools/debug/scene_states.py regen tools/debug/scenes.tsv --rom build/kanoyan_en.iso --out work/states --jobs 3 --sav-cases "work/saves/case_*" --timeout 3600` (warp: `tools/debug/warp.py`; string viewer: `tools/debug/viewer.py`; saves: `tools/debug/save.py`)
- QA tours: after a rebuild `qa_gate.py scope work/qa/manifest.tsv` lists what to re-tour. Each of these takes `--rom build/kanoyan_en.iso --out work/qa/cover/NAME`: `tools/debug/tour.py` (story, `--jobs 3`), `flow.py` (flow, `--jobs 3`), `prompts.py` (prompts), `captions.py` (captions, `--base work/saves/story_base`), `viewer.py --developer` (debug). Then `sheets.py work/qa/cover work/qa/tour` and `strings.py work/qa/cover`.
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user; written in phase 9)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/KanoYan Kanojo ga Yanjattara Dousuru no.iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked disc: `work/disc/` (`iso9660.py x`).
- Emulator: headless PPSSPP QA fork `qa-4`, one install per machine in `%LOCALAPPDATA%/translate-retro-game/ppsspp-headless/` (`fetch_emu.py ppsspp-headless`); windowed PPSSPP v2.0.2 in `tools/ppsspp/` (URL in its `SOURCE.txt`). `tools/xdelta3/` v3.1.0. No Lua on PSP: debug tools are Python over `psp.py`'s WebSocket.
- Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator slots are shared with other projects on this machine: run emulator jobs in the background, never raise `EMU_SLOTS`, stop only your own PIDs, and pass `--timeout 3600` to `emu.py` (the wait for a slot counts).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
