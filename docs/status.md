# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 recon passed 2026-12-28). No build yet.
- **Done:** repo wired, emulators fetched, headless boot on the original. Recon: no earlier patch found (web search);
  `DATA.DAT`/`.DAT`/DSARC containers, `STS.DAT` script bytecode (`tools/sts.py`), IMY pictures (`tools/imy.py`,
  `tools/gfx_sheets.py`), font metrics, graphics-text list. Notes: `docs/re/text.md`, `docs/re/graphics.md`.
  `work/unpacked/` = DATA.DAT entries gunzipped (recreate from the index if missing).
- **Next:** phase 2. The disc keeps developer test scripts (`sts_deb*.tob` in STS.DAT, menus such as テストメニュー, scene
  select): see whether the start script can be redirected to them or to any `r1_*.tob` label (EBOOT patch or STS edit),
  then `tools/debug/scenes.tsv` + `scene_states.py`. Puzzle stages: `DATABASE.DAT` maps.
- **Open bugs:** none.
- **Machine load:** other projects share the 8 emulator slots. A 2,000-frame run took 3-6 minutes, and a launch can fail with
  "debugger port never opened" (30 s limit in `psp.py`): rerun it, it isn't the game.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Open the ISO there and press the circle and start keys once.
