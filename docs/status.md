# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: passed 2026-12-31, v1.0 published on GitHub the same day. Phase 8 passed 2026-12-29 on the ISO with SHA-1 b7e9d5e2 (rebuilds are
  byte-identical): 569 sheets reviewed by Codex, 5,986 of 6,024 strings shown, 38 waived.
  Phase 7 passed the same day and its review findings are fixed: `verify_build.py` follows every pointer and checks a logged ISO write
  list with `romdiff.py`, `check.py` builds a temporary ISO, the ELF and graphics come straight from the dump
  (a copy with only tracked files and the ISO passes), and the combined save-title limit runs on the final rows.
  Second review (same day) fixed: `check.py` passes without the skill, `verify_build.py` runs the box gate
  (`docs/boxes/` shots) and a leftover-Japanese scan (`docs/jp_exceptions.tsv`).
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
  - Phase 5 engine and insertion tools: `tools/marker.py`, `tools/engine.py`, `tools/insert.py`,
    `tools/layout.py`, [measurements](boxes.tsv) and [engine notes](re/engine.md). Fixed half-width ASCII,
    one-byte runs, correct percent and backslash rendering, both GLOBALTEXT copies and a verified signed EBOOT.
    The viewer now resolves relocated dialogue words from the tested ISO while logging stable source IDs.
    All 6,076 original IDs remain in the extraction. Of these, 6,024 get markers and 52 are data or layout.
    A 60-character small line fit dialogue but clipped when the backlog reset to 8 px. Use 48 in both.
    `python -X utf8 tools/marker.py --check` exited 0. The private test disc `build/kanoyan_marker.iso`
    (254,793,728 bytes, SHA-1 `bb0f4c7db437fec3718d5c45679d6af396788a45`) passed the 1,824-frame smoke
    in 147.7 s, 25 cold-boot scenes, save metadata checks and 19 layout groups with zero box errors.
    The corrected log and save heading fit in `work/qa/marker/shots/log_small.png` and `save_details.png`.
    PPSSPP only. Firmware XMB, low-storage conditions and unused legacy tables need separate consideration.
    The normal ISO still contains the Japanese identity build.
  - Phase 6 text: all 6,024 shipped strings in `script/` are English; `tools/batches.py lint` checks width, glossary
    (per page), honorifics and control codes. Codex reviewed every batch, then all 10 story chapters
    (`docs/synopsis.md` maps chapters to scenes; `tools/review.py`, reports in `work/review/`, verdicts in
    `work/qa/story/verdicts/`). New rulings D10-D13 in `docs/decisions.md`.
  - Phase 6 graphics: `tools/gfx.py` redraws every picture of the survey in `docs/re/graphics.md`, plus the XMB and
    save pictures, into `work/gfx_en/` with Nunito (OFL). `NAME00` is redrawn though likely unused. Checked as
    JP|EN sheets only, not in the game yet.
  - Phase 7: `tools/build.py` now makes the English ISO (254,703,616 bytes); `tools/verify_build.py` proves only the
    allowed files changed and every line and picture is in it. New: IMY encoder (`tools/imy.py`), `iso9660.patch`
    grows `DATA.DAT` in place and moves the small files behind it. `check.py` runs lint and `gfx.py --check`.
    Polish list done, three more Codex story rounds, all 10 chapters ok. Cold boot smoke passed, title redraw
    seen in game; no other redraw or English line has been looked at in the game yet.
  - Phase 8 tours, all from cold boots of the built ISO (`tools/debug/`): `tour.py` every story line, `flow.py`
    menus, puzzles, saves, endings and developer menus (`flow.tsv`), `prompts.py` all system messages and ELF prompts,
    `captions.py` a full 44-slot Load list with every scene title, `viewer.py --developer` the developer scripts.
    `sheets.py` makes the sheets, `strings.py` the coverage lists; `docs/text_unshown.tsv` holds the 38 waivers.
    Fixed on the way: pictures garbled at texture tile edges (`imy.py`), NATUMI/AKIGUTI/TIWA in Puzzle Mode (`EXFONT01`),
    three indented lines off centre, one tutorial grammar slip, a line that lost its object, one page break.
    Flags ruled ok, with reasons, are in `work/qa/verdicts/recheck_*.tsv`.
  - Phase 9 so far: `tools/release.py`, brief, READMEs and page screenshots are in. Prologue playtest clean
    (`work/playtest/pt_prologue/report.md`). The SIGSEGV loop at 00000014 (PC 08858df0) comes from playing on after a
    debug warp; the original ISO does it too (`work/crash/jp_chk_a.out`), so it is not our bug (`tools/debug/warp.py`).
    All three routes, both kinds of ending and the shared epilogue were played from New Game with no crash; every line in
    `docs/bugs.md` is fixed or ruled. Story review repeated on the six changed chapters, all ok (ISO 3950c2a6).
    2026-12-31: all QA tours repeated on ISO 3950c2a6. 46 of 569 sheets changed (29 for the edited lines, 17 only for the
    save date); Codex passed 45, one flag ruled ok (`recheck_4.tsv`). 5,986 of 6,024 strings shown, 38 waived.
    `release/KanoYan_EN_v1.0.zip` (patch + README, 3.1 MB) built, re-applied, compared and audited; published as release v1.0.
  - Player's guide (`docs/guide/`, pictures from ISO 3950c2a6 in its `img/`, checked by `tests/test_guide.py`). The shared epilogue starts when Puzzle Mode stage 8-10 is cleared, and
    8-10 opens once the other 109 stages are cleared (seen in play with edited records; proof in `work/playtest/guide/run1/`).
- **Next:** player bug reports (GitHub issues). Any later change to code, text or pictures needs the QA tours again
  (AGENTS.md) and a new version number; sheets whose pixels did not change keep their verdict.
  The Japanese twin of `common` stops 22 lines early (the original waits there), so its last sheets have no twin.
  A changed story line makes its chapter's verdict stale: rerun `batches.py chapters`, `qa_gate.py init`, `review.py story`.
- **Known original quirks:** two lines carry a wrong nameplate in the Japanese game too: 000a01cb (narration under Fuyuki)
  and 000a1fb6 (Chiwa's line as narration). Left as is; optional bytecode fix.
- **Open bugs:** none.
- **Machine load:** other projects share the 8 emulator slots. Keep `--jobs 3` and `--timeout 3600`; `kanoyan.start_run`
  retries transient "debugger port never opened" errors automatically.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Open the ISO there and press the circle and start keys once.
