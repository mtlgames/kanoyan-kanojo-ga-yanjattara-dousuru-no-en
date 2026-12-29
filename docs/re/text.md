# Text, archives, pointers, free space

**verified** = read/parsed from the dump with the check named; **guess** = not yet proven in the emulator.

## Containers (verified: every entry unpacks to its stated size)

- `USRDIR/DATA.DAT`: `PSPFS_V1` index (see README.md, first look). Packed entries (unpacked size != 0): u32 chunk count (1 in all 37),
  u32 0x80000 (chunk size), u32 0x0C (offset of the data), then one gzip member.
- `INITARC.DAT`, `STAYARC.DAT`, `FONTARC.DAT`, `DATABASE.DAT` unpacked are `DSARC FL`: u32 count at 8, 48-byte entries at 16
  (name[40], u32 size, u32 offset). `FONTARC`: FONT16.BIN, FONT16.MPB, FONTSP.MPB exist only there.
  `GLOBALTEXT.DAT` is both a top-level entry and inside `INITARC` (identical bytes).
- Phase 3 (`tools/archives.py`, `tests/test_identity.py`): outer entries occupy 2,048-byte aligned slots in a
  different order from the index. DSARC entries occupy 512-byte aligned slots. Unchanged members keep their
  original gzip streams. Level 1 reproduces 34/37 compressed payloads here after accounting for the gzip header.
  INITARC, FONTARC and STAYARC differ. Changed files use level 1 with a fixed timestamp.
  The test grows both GLOBALTEXT copies, reopens the nested archive and compares all other outer members.

## Story script: `USRDIR/STS.DAT` (verified: `tools/sts.py` parses every file's bytecode to its last byte)

- u32 count (15), u32 0, then from byte 8 an index stored as byte+0x7F: at 0x14, `count` x (u32 offset, name[16]).
- Each `.tob`: header u32 x8: `tob\0`, size, 1, label count, **[4] string pool offset**, [5] code offset (0x28/0x2C), 0x20,
  **[7] pool end** (label table follows).
- Bytecode: `[u8 length in words][u8 opcode][args]`. Line marker `03 01 07 00 <line>`. **Text op `02 3E <u16>`**, argument =
  offset/4 into the pool (all 5,971 in all files point at a string start). `01 3F`, `01 41`: wait/clear (guess).
  `3C <u32>`: speaker or face (guess). Other ops also take pool offsets (0x15, 0x31, 0x32, 0x69 ...: labels, file names, menus).
- String pool: **XOR 0xDA**; u32 pool size first; strings NUL-terminated, 4-byte aligned, padding is garbage.
- Text encoding: cp932 where **one-byte katakana (A1-DF) is drawn as hiragana** (guess: the decoded script reads as normal
  Japanese that way). Game scripts: `r1_*.tob`, `common.tob`, `sts_cmn.tob`, `d00.tob`. `sts_deb*.tob` are leftover
  developer test menus (useful for the debug tool).
- Pointer limit: u16 x 4 = 256 KiB per pool, so strings can be re-laid freely; fix header [7], size [1] and the STS index.
- Verified by `tests/test_identity.py`: word [1] is smaller than the physical length. Slice each file up to
  the next index offset (last to EOF), preserve all bytes after [7], and adjust [1] by the change in pool length.
  `sts.rebuild` rewrites all 15 pools and the index. Its edit callback must fix moved references in the bytecode.
- `STS_DEF.TOB` (XOR 0xDA): variable and flag names, not displayed (guess). `STS.MAO` (64 bytes): unknown.

## Other text

- `GLOBALTEXT.DAT`: about 60 NUL-separated cp932 system messages (save, load, quit prompts), `\n` breaks.
- `DATABASE.DAT`: 124 puzzle maps, no Japanese text.
- EBOOT (`work/EBOOT.elf`, Shift-JIS unless said): stage retry/skip/give-up prompts 0xD1E10-0xD1EA0, 0xD3C20 `〈戻ﾙ〉`,
  0xD6188 next-stage notice, 0xD62C0 save-space notice, 0xD63C0 新しいデータ, 0xD6A50 tutorial prompt, tutorial titles
  0xD6CC0-0xD6D8C, weekdays/データ (UTF-8) near 0xD0AC6. The rest is developer asserts.

## Font (FONT16.BIN verified by reading; use by the draw code is a guess)

- `FONT16.BIN`: u32 count (2628), then (u16 cp932 code, u8 left, u8 width) per glyph: **per-glyph metrics already exist**
  (`i` = 3,2; `A` = 0,8). Glyph pictures: `FONT16.MPB` (4bpp, IMY packed).

## Free space

- ISO files: `iso9660.patch` moves a grown file to the end of the image, so STS.DAT, DATA.DAT and EBOOT can grow.
- `tools/build.py --identity` reads all 14 files directly from the checked ISO and writes them back through
  `tools/iso9660.py`. Signed executables pass through byte for byte. This check covers the original layout only.
- DATA.DAT entries are addressed by the index offsets, so a grown entry can be appended (guess: confirm by boot test).
- EBOOT strings: in place plus zero padding; grow the ELF if needed (platform-psp notes).
