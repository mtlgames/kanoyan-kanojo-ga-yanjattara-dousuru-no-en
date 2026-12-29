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
  `3C <u16> <u16>`: speaker and apparent display override. See the phase 4 operand map below.
- String pool: **XOR 0xDA**; u32 pool size first; strings NUL-terminated, 4-byte aligned, padding is garbage.
- Text encoding: cp932 where **one-byte katakana (A1-DF) is drawn as hiragana** (guess: the decoded script reads as normal
  Japanese that way). Game scripts: `r1_*.tob`, `common.tob`, `sts_cmn.tob`, `d00.tob`. `sts_deb*.tob` are leftover
  developer test menus (useful for the debug tool).
- Pointer limit: u16 x 4 = 256 KiB per pool, so strings can be re-laid freely; fix header [7], size [1] and the STS index.
- Verified by `tests/test_identity.py`: word [1] is smaller than the physical length. Slice each file up to
  the next index offset (last to EOF), preserve all bytes after [7], and adjust [1] by the change in pool length.
  `sts.rebuild` rewrites all 15 pools and the index. Its edit callback must fix moved references in the bytecode.
- `STS_DEF.TOB` includes speaker names and captions as well as internal symbols. The only pool string in
  `STS.MAO` is the path `./../dat/sts.mao`.

## Other text

- `GLOBALTEXT.DAT`: empty slot 0 then 62 NUL-terminated CP932 system messages (save, load, quit prompts), `\n` breaks.
- `DATABASE.DAT`: 124 puzzle maps, no Japanese text.
- EBOOT (`work/EBOOT.elf`, Shift-JIS unless said): stage retry/skip/give-up prompts 0xD1E10-0xD1EA0, 0xD3C20 `〈戻ﾙ〉`,
  0xD6188 next-stage notice, 0xD62C0 save-space notice, 0xD63C0 新しいデータ, 0xD6A50 tutorial prompt, tutorial titles
  0xD6CC0-0xD6D8C, weekdays/データ (UTF-8) near 0xD0AC6. The rest is developer asserts.

## Phase 4 extraction and coverage

Run `python -X utf8 tools/extract.py --dump` to create missing JSON files. Existing files are checked in place.
`--check` reads the checked ISO directly and the original `work/EBOOT.elf` from recon (SHA-256 pinned in the tool).
It decodes and re-encodes each string with `tools/tbl.py`, checks source fields in order, and leaves English, notes
and translation status alone. Widths await phase 5. The test suite can run with just the ISO, skipping only the
ELF comparison when the file is absent. The phase check always requires the ELF.

### STS.DAT

All 6,221 pool strings across the 15 TOBs are accounted for, including the path at byte 4 in each pool.
Walk from the size word through the final aligned string. Preserve the arbitrary bytes between each NUL and
the next word boundary. Each pointer must hit a string start. The trailer contains u16 pairs (1, count), then
(pool word, code PC in 2-byte units) for numbered 09 labels, then (0, 0). Each PC points three words before
the label instruction relative to the code base. The extractor compares all pairs with the bytecode.

| Hex opcode | Byte offset in args | Uses | Meaning |
|---|---:|---:|---|
| 01 | 0 | 20,054 | Source filename followed by a line number |
| 09 | 2 | 448 | Label definition |
| 31 | 0 | 434 | Internal label |
| 0C | 0 | 4 | Error messages |
| 3E | 0 | 5,971 | Dialogue |
| 54 | 4 | 220 | Choices, including all three route options |
| 84 | 4 | 9 | Debug name candidate |
| 87 | 2 | 29 | Debug number candidate (`0000`) |

The earlier guesses 15, 32 and 69 fail the string-start test. In `script/<tob stem>.json`, dialogue IDs match
the viewer's eight hex digits (one-based entry ID, then original pool offset divided by four). Other uses
add a box suffix. The 5,833 rows are in first-use order. Each `ptr` is a list of byte offsets in that TOB
to the u16 display operands, paired with original source `lines`. When moving text, leave the original pool
and internal operands intact and append new strings where possible. In particular, 83 choice strings also
serve as labels. Six choices also appear in dialogue and have separate rows for each use.

The STS table maps single-byte kana to hiragana, keeping `ｰ` and `･` distinct from `ー` and `・` for reversibility.
Keep the literal font tags (`<fs 75>`, `<fs 125>`, `</fs>`), leading spaces and punctuation. Source context uses
the latest 3C pair, preferring the second ID when nonzero. For example, (40, 44) maps to 知輪 / 冬木. The
override interpretation and actual rendering of compact kana still need in-game confirmation.

### STS_DEF.TOB

The header has 16 (count, start) u32 pairs from byte 28. Record arrays run from byte 160 to the pool at
0x369D0 (header word 4). Only the pool is XORed with DA. Its u32 byte length includes itself. Strings are
NUL-terminated CP932 with no alignment. `extract.DEFS` lists record widths and u32 pointer fields for each
array. All 1,544 strings have references. Zero pointers are absent. Symbol names, paths, asset keys and
variable names are data. The 143 candidate rows in `definitions.json` cover 173 display pointers for speakers,
side menus, item captions, track titles, locations and scenes. Their `ptr` offsets are file-relative. Each
value is a **byte** offset into this pool. The title プロローグ shares its string with an entry symbol. Patch
only the caption reference. Check apparent leftovers such as `Dummy` and `MENU_CANCEL` during the marker pass.

### System text

- `global.json` represents both identical copies. Keep the empty first slot, literal `\n` tokens and `%d`.
- `eboot.json` has 37 strings, including UTF-8 save metadata, the compact 〈戻る〉 label and the 【%s】 format.
  `extract.LITERALS` bounds each run. A second scan of 0xCEF00–0xD7000 checks printable Japanese runs against
  the entries and the diagnostic addresses in `extract.DIAGNOSTICS`. One binary sequence at 0xD0D4A also
  decodes as CP932. Save filename and time format strings stay data.
- `param.json` holds the UTF-8 PARAM.SFO TITLE. Update the record's used length when changing it.
  For all three files, `slots` is [original byte position, original span including terminator and padding].
  Each GLOBALTEXT span belongs to a sequential list. ELF spans include only alignment to four bytes.
- A separate scan for kana runs and character names in unpacked DATA.DAT members found hits in both
  GLOBALTEXT copies and binary picture/audio data. No further map text surfaced. This gate covers the
  mapped ranges. It cannot prove which candidates are displayed, detect every code-built string, or check
  the pictures surveyed in `graphics.md`.

## Font (FONT16.BIN verified by reading; use by the draw code is a guess)

- `FONT16.BIN`: u32 count (2628), then (u16 cp932 code, u8 left, u8 width) per glyph: **per-glyph metrics already exist**
  (`i` = 3,2; `A` = 0,8). Glyph pictures: `FONT16.MPB` (4bpp, IMY packed).

## Free space

- ISO files: `iso9660.patch` moves a grown file to the end of the image, so STS.DAT, DATA.DAT and EBOOT can grow.
- `tools/build.py --identity` reads all 14 files directly from the checked ISO and writes them back through
  `tools/iso9660.py`. Signed executables pass through byte for byte. This check covers the original layout only.
- DATA.DAT entries are addressed by the index offsets, so a grown entry can be appended (guess: confirm by boot test).
- EBOOT strings: in place plus zero padding; grow the ELF if needed (platform-psp notes).
