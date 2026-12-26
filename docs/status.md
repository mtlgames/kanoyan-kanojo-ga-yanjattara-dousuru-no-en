# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 setup done 2026-12-27). No build yet.
- **Done:** repo wired (pre-commit hook, `rom.sha1`, `tools/check.py`, `tools/routes/boot.txt`), emulators fetched, headless
  boot and input proven on the original (menu after the title), guard hook active in Claude Code. First look at the disc:
  `docs/re/README.md`.
- **Next:** phase 1. Search for earlier patches, find the packing of the `DATA.DAT` `.DAT` files (unpacker is in the decrypted
  EBOOT), decode `STS.DAT` / `STS_DEF.TOB` (story script), identify `.MPB` / `.SP2` pictures, survey graphics text into
  `docs/re/graphics.md`.
- **Open bugs:** none.
- **Machine load:** other projects share the 8 emulator slots. A 2,000-frame run took 3-6 minutes, and a launch can fail with
  "debugger port never opened" (30 s limit in `psp.py`): rerun it, it isn't the game.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Open the ISO there and press the circle and start keys once.
