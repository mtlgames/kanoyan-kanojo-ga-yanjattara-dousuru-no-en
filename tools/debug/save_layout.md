# KanoYan Save Data Layout (`tools/debug/save.py`)

Verified by EBOOT disassembly (`GlbDt.cpp`, `SysSave.cpp`, `PuzzleSelectMode.cpp`, `Title.cpp`) and live plain-save dumps
(`EncryptSave = False` via `tools/debug/plain_save.ini`).

## PSP Savedata Folders (`PSP/SAVEDATA/`)

| Folder | File | Plain Size | Purpose |
|---|---|---|---|
| `NPJH00125SYS` | `SV.DAT` | `0x3204` (12,804 bytes) | Global system data (`GlbDt`, loaded at `base + 0x211808`) |
| `NPJH00125SCO` | `SV.DAT` | `0x2940` (10,560 bytes) | Puzzle clear turns/scores (`Score`, loaded at `base + 0x3f6018`) |
| `NPJH00125` | `SV.DAT` | variable (`GMSV`) | Story mode manual save slots |

With `tools/debug/plain_save.ini` (`[SystemParam] EncryptSave = False`), PPSSPP reads and writes `SV.DAT` unencrypted
(16 bytes smaller than encrypted PSP saves). Neither `NPJH00125SYS` nor `NPJH00125SCO` rejects edited bytes when the
optional trailing CRC-32 (`GlbDt+0x3200`) is 0 (the game itself writes 0 there on save); `save.py` preserves `0x3200`
as 0 (matching the game's own output) and also supports writing the IEEE CRC-32 (`zlib.crc32(buf[:-4] + 0x221)` from
`0x49148`/`0x491ec`) if needed.

## `NPJH00125SYS/SV.DAT` (`GlbDt`, `0x3204` bytes)

| Offset | Type | Default | Meaning |
|---|---|---|---|
| `0x0000` | `u8` | `50` (`0x32`) | Message Speed (0..100, step 10) |
| `0x0001` | `u8` | `0` | Message Skip (`0` = Read Only / 既読のみ, `1` = All / 全て) |
| `0x0002` | `u8` | `50` (`0x32`) | Auto Speed (0..100) |
| `0x0003` | `u8` | `50` (`0x32`) | BGM Volume (0..100) |
| `0x0004` | `u8` | `50` (`0x32`) | SE Volume (0..100) |
| `0x000C`..`0x000F` | `u8[4]` | `0` | Global story/ending clear flags (`0x5a928` sets `0x0D=1, 0x0F=1`; `0x5a940` sets `0x0E=1`) |
| `0x0014`..`0x0033` | `u32[]` | `0` | Bitmask of cleared entries (checked by `0x48f38`/`0x48f98`) |
| `0x04F8`..`0x08F7` | `u16[512]` | `0` | Read-message bitmask (set by `0x48e74`, checked by `0x48ebc`) |
| `0x08F8` | `u32` | `0` | Retry counter (decremented at `0x41db0`) |
| `0x08FC` | `u32` | `0` / `30` | Counter initialized at `0x49050` |
| `0x0A00` | `u32` | `0` | `tutorial_played` (`0` = Title prompts to play tutorial on New Game; `1` = skips prompt) |
| `0x3200` | `u32` | `0` | Optional CRC-32 trailer (0 in game-written `NPJH00125SYS/SV.DAT`) |

## `NPJH00125SCO/SV.DAT` (`Score`, `0x2940` bytes)

Best clear turn count per puzzle stage (`<H`, 16-bit unsigned little-endian; `0` = not cleared, `> 0` = cleared in N turns).
Verified from `PuzzleSelectMode.cpp` (`0x7f8e0..0x7fd90`) and live clear of `STORY 1-1` (12 turns -> `0x0000 = 0x000c`).

| Offset | Count | Stride | Puzzle Mode Page |
|---|---|---|---|
| `0x0000` | 10 (15 slots, `0x1E` bytes) | 2 bytes (`<H`) | Page 9/11: Story 1 (Natsumi, stages 1-1..1-10) |
| `0x001E` | 10 (15 slots, `0x1E` bytes) | 2 bytes (`<H`) | Page 10/11: Story 2 (Akiguchi, stages 2-1..2-10) |
| `0x003C` | 10 (15 slots, `0x1E` bytes) | 2 bytes (`<H`) | Page 11/11: Story 3 (Chiwa, stages 3-1..3-10) |
| `0x005A` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 1/11: Level 1 (stages 1-1..1-10) |
| `0x006E` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 2/11: Level 2 (stages 2-1..2-10) |
| `0x0082` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 3/11: Level 3 (stages 3-1..3-10) |
| `0x0096` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 4/11: Level 4 (stages 4-1..4-10) |
| `0x00AA` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 5/11: Level 5 (stages 5-1..5-10) |
| `0x00BE` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 6/11: Level 6 (stages 6-1..6-10) |
| `0x00D2` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 7/11: Level 7 (stages 7-1..7-10) |
| `0x00E6` | 10 (`0x14` bytes) | 2 bytes (`<H`) | Page 8/11: Level 8 (stages 8-1..8-10) |

Clearing 5+ stages of Level N unlocks Level N+1; clearing all 110 stages unlocks all 11 pages and displays 100% CLEAR rate.
