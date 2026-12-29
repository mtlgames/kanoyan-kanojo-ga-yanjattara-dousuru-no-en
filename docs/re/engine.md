# English text engine and width measurements

Run `python -X utf8 tools/marker.py --check` from the repo root. This requires the checked ISO, the
hash-pinned original `work/EBOOT.elf`, pyeboot and the QA skill. It builds `build/kanoyan_marker.iso`,
cold boots through the title, regenerates stale proof shots, checks the game-written story save and
runs the box gate (`tools/boxes.py`). A byte-identical marker rebuild keeps the old file's timestamp for scene reuse.
`tools/build.py --identity` always uses the no-edit path.

`docs/boxes/` holds committed copies of the measured proof shots, so `verify_build.py` runs the same gate in
a clone. After a re-measure, copy the new shot there. `verify_build.py` also scans the built game for leftover
Japanese (`tools/jp_scan.py`, reviewed exceptions in `docs/jp_exceptions.tsv`).

## Evidence and IDs

- `work/qa/marker/ids.tsv` maps four hexadecimal marker digits to stable source IDs. The numbers
  follow sorted script filenames and source row order. An empty marker means the original bytes stay.
  `text.tsv` in the same directory expands shared IDs into multiple uses for the width gate.
- The proof shots and corresponding PPSSPP states live in `work/qa/marker/shots/`. The tour combines
  ten original routes with `tools/debug/marker.tsv`. It tests representatives of each layout.
  It does not play every script line, trigger every error or check physical hardware.
- The prologue on the original disc shows 白いウサギに導かれ、. This confirms the original single-byte
  kana conversion. In `alias.png`, 3C arguments (40,44) show marker 00B1 (冬木), not 00AD (知輪).
  The name override also appears in `log_name.png`. The speaker suffix on the marker is filler.
- To test the viewer after relocation run
  `python -X utf8 tools/debug/viewer.py --rom build/kanoyan_marker.iso --out work/qa/marker/viewer --ids 7:0x27,7:0x2b,9:0xc55,7:0x31,7:0x37,7:0x3e --timeout 3600`.
  The viewer resolves original dialogue IDs against 3E operands on the tested disc. Its TEXT log
  retains the original IDs. The first page exercises the last line by the wait indicator. The second
  shows all 95 printable ASCII characters and a double space.

## Insertion

`tools/insert.py` appends new strings and rewrites only display pointers. STS references are u16
word offsets. Definition references are u32 byte offsets. The original pools, label operands and
trailers survive. In particular, the prologue caption and symbol can differ. Refer to
`tests/test_marker.py` for coverage of every scenario operand. The marker STS file grows beyond its
original sectors and the game reads the relocated file. Both GLOBALTEXT copies are regenerated from
the same rows including the leading empty slot. PARAM.SFO gets a new used length. ELF text stays
inside the measured slots. The signed EBOOT is read back and compared with the edited ELF.

Insertion assumes **all** player dialogue and choices use printable ASCII. Do not use the new parser
with a partly Japanese story. The original game can still be built independently. If an English
literal exceeds the ELF slot, relocate it before shortening a term or losing meaning.

## Engine changes

Addresses below are relative to the user module, at file offset +0xC0 in this ELF. `tools/engine.py`
keeps the same section sizes and the same relocation sites.

- FONT16 contains width metrics, but the original draw path at 48C0 advances ASCII by a full 16 px.
  The first autosave and choice probes ran off screen. Use fixed half-width advances. The 4D80 load
  reads the live size from the font manager, including font-size tags. The default size on the
  object at +12 hex stays 16. No replacement font is needed. Glyph 60 (5C hex) is yen. Drawing slash
  index 15 with vertical flip flag 2, including shadow passes, gives the missing backslash.
- The scenario parser at 642D8 originally expanded each ASCII byte to two via 7DC. Each of eight
  0x5C-byte runs contains a 0x40-byte text buffer. The first long marker corrupted a run and stopped
  in the message renderer. The English path keeps one byte per glyph in parsing, run construction,
  measurement and typewriter copies. Keep runs below 64 bytes including space for the terminator.
  Literal less-than uses byte 1C on disc to distinguish it from markup. Dialogue, names, choices
  and log entries use the literal draw calls so a percent sign survives partial reveal.
- The backlog renderer at 5D480 sets its own size. A 60-character 75% line fits in the story
  but clipped in the log. Both sizes revert to 8 px per ASCII character in the log. Check every
  layout for a shared string.

## Translation contract

Use `tools/layout.py` and [the measured budgets](../boxes.tsv). Each 3E ID is one stored line.
Keep all 3F/41 page boundaries. Opcode 48 switches between 3 and 9 rows. Use 46 characters for
ordinary lines, 48 at 75% and 36 at 125%, excluding the exact original size tags. Both portraits
and narration start at x60. The wait indicator starts near x435. Keep names within 13 and choices
within 46. Use adjacent IDs on the same page to rebalance a sentence. Preserve blank padding rows.
The engine does not wrap English words.

For px rows the project enforces the measured English character count for that fixed size in
`layout.validate`. The original Japanese layout has different metrics and punctuation compression.
It can exceed the conservative English budget, including the original system prompts. The skill's
cell check runs directly for rows marked stored or none. Budget format variables at maximum width
and keep their order, explicit line counts and terminal newlines. A slot includes its NUL.

PSP firmware draws save metadata in its own font. `save_details.png` shows the combined game title,
play-data label, 32-character scene caption and time. The warp starts with scene index zero (00E8).
An earlier combined title of 47 characters extended past the right edge in the heading. The two
title parts together have a conservative limit of 36, also subject to each slot. Verify the actual
translated words again in the firmware dialog. The metadata row's 127 is the largest payload in
bytes, for the disc title. The XMB itself is outside the headless emulator. Check that field in
PARAM.SFO. The low-storage warning uses the system dialog (816DC calls 2D37C) and was not forced
on a full memory stick.

## Exclusions from the 6,076 original rows

Keep the extraction intact. `layout.excluded` leaves 52 rows untouched and 6,024 to translate.

- Three whitespace-only 3E rows preserve layout. Four opcode 0C entries are script diagnostics.
- Three 87 rows are voice-file components. The handler at 6D568 formats a VAG filename using the
  pattern at D44F4. The developer test in `debug_audio.png` displays the following 3E marker.
  The apparent 84 name reference is 007F, the volume argument loaded at 6E0CC. It happens to be
  a pool offset for 香菜, separately referenced by a real 54 choice. Changing it changes audio data.
- The remaining 41 definition rows are a dummy item, seven legacy menu keys, 21 track labels
  and 12 legacy locations. The earlier all-definition probe showed the same sprite-based
  SAVE/LOAD/DELETE/OPTION/TITLE menu in `side.png`. The track captions and locations are associated
  with inherited content and have no known player-facing view in this title. Keep them in the
  source inventory for the leftover-Japanese sweep. Reclassify if a later tour exposes one.
  All 44 scene captions remain in scope because saves use them.
