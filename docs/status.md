# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phase 4 passed 2026-12-29.
- **Done:**
  - Setup & recon (phases 0-1): repo wired, emulators fetched, headless boot, `DATA.DAT`/`.DAT`/DSARC containers,
    `STS.DAT` bytecode (`tools/sts.py`), IMY pictures (`tools/imy.py`, `tools/gfx_sheets.py`), font metrics,
    graphics-text survey (`docs/re/text.md`, `docs/re/graphics.md`).
  - Phase 2 debug tool (`tools/debug/`): cold-boot warps over PPSSPP WebSocket (`kanoyan.py`, `warp.py`,
    `scene_states.py`, `scenes.tsv`: 31 scenes across boot/menus/options/tutorial/puzzle/all 3 heroine routes/choices/
    backlog/epilogues/bad ends/credits/game over/debug menu, all 31 proven from cold boot with RAM checks + savestates
    + proof shots in `work/states/`); plain save editor (`save.py`, `save_layout.md`, `plain_save.ini`, game-written
    base in `work/saves/base/`, `case_all_clear` 100% + `case_mid_stress` 999-turn stress saves passing `--sav-cases`);
    string viewer (`viewer.py` hooks `ScenaMsgWin::setLines` at `base+0x66fbc` and loops any `STS.DAT` string IDs
    through the game's real dialogue box with `TEXT` logging and zoomed contact sheets). Unit tests in
    `tests/test_debug_tools.py`.
  - Phase 3 identity build passed. `python -X utf8 tools/build.py --identity` rebuilds in a temporary directory
    and compares every byte. The normal build produced `build/kanoyan_en.iso` (still Japanese, 253,886,464 bytes,
    SHA-1 `68cc9e5fbd6a8f41114422ee44afd711f49d153f`). Cold boot reached the main menu in PPSSPP
    (`work/qa/smoke/final.png`, 1,824 frames, 9.5 s). Viewer showed 12 strings on 4 pages in
    `work/qa/identity_viewer/`. `tools/check.py` passes without the external skill or extracted disc.
    See `tests/test_identity.py` and `docs/re/text.md` for the archive tests. The no-edit build keeps the
    original signed EBOOT intact. Modified executables and relocated files still need in-game testing.
  - Phase 4 passed `python -X utf8 tools/extract.py --check`. The 19 files in `script/` contain 6,076 IDs
    including shared dialogue, choices, definition captions, system prompts and the disc title. Every source
    string roundtrips. The gate needs the original ISO and hash-checked `work/EBOOT.elf`. See `docs/re/text.md`
    for pointer units, data exclusions and marker candidates. The unchanged phase 3 ISO reached the menu
    again in 6.3 s, 1,824 frames (`work/qa/extract_smoke/final.png`).
- **Next:** phase 5. Prove the font metrics and text groups with an ID marker build and cold-boot measurements.
  Test compact hiragana, name overrides, debug-only candidates and shared label/display pointers. Update both
  GLOBALTEXT copies. Keep the no-edit build independent of translations. Run the `boxes.py` width gate.
- **Open bugs:** none.
- **Machine load:** other projects share the 8 emulator slots. Keep `--jobs 3` and `--timeout 3600`; `kanoyan.start_run`
  retries transient "debugger port never opened" errors automatically.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Open the ISO there and press the circle and start keys once.
