# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| (this file, below) | first look at the disc during setup | archive index and EBOOT verified by reading, the rest superseded |
| `text.md` | containers, script format and encoding, pointers, other text, font, free space | script and containers verified by `tests/test_recon.py` |
| `engine.md` | English insertion, renderer, script layouts and exclusions | phase 5 marker tour and `tests/test_marker.py` |
| `graphics.md` | IMY pictures and the graphics-text survey | verified by decoding every picture |

## First look (setup, 2026-12-27; phase 1 starts here)

- **Disc:** NPJH-00125, version 1.01, firmware 6.60, PARAM.SFO title かの☆やん　彼女がやんじゃったらどうするの？. The files that matter:
  `SYSDIR/EBOOT.BIN`, `USRDIR/DATA.DAT` (140,072,960 bytes), `USRDIR/STS.DAT` (376,632), `USRDIR/STS.MAO` (64),
  `USRDIR/STS_DEF.TOB` (246,335), `ICON0.PNG`, `PIC1.PNG`.
- **BOOT.BIN is all zeros** (verified: `tests/test_iso_layout.py`). EBOOT.BIN is `~PSP`, tag D91613F0; `pyeboot.decrypt(infile, outfile)`
  takes paths and gives a plain 1,823,757-byte ELF (`work/EBOOT.elf`). That ELF is the base to patch and re-sign.
- **DATA.DAT** (index verified by the test): `PSPFS_V1`, u32 file count (297), u32 0, then 32-byte entries: name (20 bytes), u32
  unpacked size (0 = stored), u32 size, u32 offset from the start of DATA.DAT, 2048-byte aligned. 175 `.MPB`, 37 `.SP2`, 37 `.DAT`,
  33 `.AT3` (RIFF), 10 `.VAG`, 5 `.PNG`. The `.DAT` files are packed; the scheme is unknown.
- **Likely text files** (guess, from names): `GLOBALTEXT.DAT`, `DATABASE.DAT` (23,636 -> 507,392 bytes), `MINDATA*.DAT` (stage data),
  `INITARC.DAT`, `STAYARC.DAT`. `STS.DAT` + `STS.MAO` + `STS_DEF.TOB` look like the story script: `STS.DAT` starts with an
  obfuscated run full of 0x7F bytes, and the EBOOT has script-interpreter errors in Japanese (unknown command, bad branch
  target, variable number out of range).
- **Text in the EBOOT:** Shift-JIS, a few dozen runs, mostly developer asserts, plus system prompts (失敗！もう一度やり直しますか？,
  このステージをスキップしますか？, このステージをあきらめますか？). Some UTF-8 runs too.
- **Font** (guess): the game's own, `FONTARC.DAT` (243,218 -> 290,816 bytes) read by `MojiFont.cpp`; `MojiFontRuby.cpp` draws furigana.
  Source paths in the asserts start `d:/projects/zp2/prog/src/`.
- **Graphics:** no `MIG.00.1PSP` (GIM) and no `PSMF` in DATA.DAT uncompressed; pictures are probably in `.MPB` / `.SP2` (format unknown).
- **Boot flow** (seen, headless original, `tools/routes/boot.txt`): System Prisma logo, a fiction disclaimer, then three autosave
  notices that wait for circle (start is ignored), the logo animation, the title by frame 1200. Start opens a menu already in
  English: STORY MODE, PUZZLE MODE, TUTORIAL, OPTION. The かの☆やん logo and its pink subtitle line are pictures.
