# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (phase 2 debug tool passed 2026-12-29). No build yet.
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
- **Next:** phase 3 identity build (`tools/build.py` -> `build/kanoyan_en.iso`): unpack/repack `STS.DAT`, `DATA.DAT`
  (incl. gzipped DSARC archives), `EBOOT.BIN` (`pyeboot.decrypt`/`sign`), and ISO (`iso9660.patch`) with no edits,
  and add an identity test proving byte-identical output against the original ISO.
- **Open bugs:** none.
- **Machine load:** other projects share the 8 emulator slots. Keep `--jobs 3` and `--timeout 3600`; `kanoyan.start_run`
  retries transient "debugger port never opened" errors automatically.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Open the ISO there and press the circle and start keys once.
