# Graphics and the graphics-text survey

## Picture format (verified: `tools/imy.py` decodes every block; `python -X utf8 tools/gfx_sheets.py` renders them)

- `.MPB` = `MAP\0`/`MAP\1` header + Nippon Ichi `IMY` block(s): 32-byte header (u32 decoded size, u16 row stride in bytes,
  u8 flags 0xA4, u8 bpp, u16 height, u16 palette entries), RGBA palette, LZ stream. Pixels are PSP-swizzled (16 x 8 blocks).
  4, 8, 24 (one floor tileset) or 32 bpp.
- `.SP2` = sprite layout for the sheets (names the `.tga` sources, then rects; layout not decoded yet: read it before redrawing).
- Backgrounds (`BG*`, `MAPBG*`) are 32-wide tile strips composed by the MAP header (not needed: no text).
- Character sprites and portraits are stored as strips; no text.

## Graphics text to redraw (all MPB names are DATA.DAT entries; `arc` = inside INITARC/STAYARC/FONTARC.DAT)

| Picture | Japanese shown | Screen |
|---|---|---|
| `TITLE00` | logo かの☆やん (two colourways) and subtitle 彼女がやんじゃったらどうするの？ | title; keep the logo (no official English), translate the subtitle |
| `CHANGE00/01/10/11/20/21` | same logo and subtitle (pink and bloody) over each heroine | title transition |
| `STAFF00` | staff roll: logo, スタッフ, role headings, names | credits |
| `FICTION00` (arc) | この物語はフィクションであり実在の人物及び団体とは一切関係ありません。 | boot disclaimer |
| `TUT_TEX00`-`TUT_TEX08`, `_TUT_TEX00` | 9 puzzle tutorial pages (title, rules, 注意, テクニック) | tutorial |
| `OPTION02` | 既読のみ, 全て, 5 option help lines (headings already English) | options |
| `HELP00` (arc) | 決定, 初期設定に戻す, 戻る, ページ送り, 待つ, 敵の視界確認, 最短手表示, リトライ | button help bar |
| `PUZZLE00` | 敵の視界確認, 最短手表示, リトライ | puzzle HUD |
| `PUZZLEMODE0` | ステージを5つクリアすると..., ストーリー中にクリアした..., 知りたいことを選択してください, CLEAR率 | puzzle mode menu |
| `TUTORIAL00` | 知りたいことを選択してください, CLEAR率 | tutorial menu |
| `NAME00` (arc) | "100MAP (仮)" (two copies; heroine names already English) | puzzle mode, likely unused |
| `EXFONT01` | NATUMI, AKIGUTI, TIWA (kunrei spelling, redrawn to match the script; cells in the ELF table at 0xCF20C) | puzzle mode pages 9-11 |
| `FONTSP` (arc) | kanji glyphs 柳﨑梶翔嶋穂倫桂 and symbols | name glyphs outside FONT16: not UI, leave |

Already English (leave): title menu, `CLEAR00`, `FAILED00`, `GAMEOVER00`-`02`, `START00`/`02`, `MENU00`/`10`, `SKIP00`,
`AUTOSKIP00`, `BUTTON00`, `NOWLOAD00`, `COMPANY`, `WIN00`, `EXFONT00`, `MAPTIP_E_*`, `NODATA/SYS/SAVEDATA/SCORE.PNG`.

Also carrying the title as a picture (redraw the subtitle): `DATA.DAT` `PIC1.PNG`, `SYS.PNG`, `SAVEDATA.PNG`, `SCORE.PNG`
(save icons), disc `PSP_GAME/PIC1.PNG` and `ICON0.PNG` (XMB). `PARAM.SFO` title is text.

Not yet checked: event CG `EV00*` (no text seen), any text baked into `MAPTIP_12` (24 bpp floor tiles, not rendered).
The survey is static (every picture in DATA.DAT and the disc); the phase 5 marker tour confirms nothing drawn at run time
is missed.
