# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| FONT16 | Original disc, inside FONTARC.DAT | Proprietary | No font file distributed | Dialogue and system text | Glyph sheet and metrics unchanged. The renderer uses half-size advances and flips the slash vertically for backslash. |
| `fonts/Nunito.ttf` (SHA-1 3aff2b496d7aa7ad6fe47df4413e31674533c0b8) | https://github.com/google/fonts/tree/main/ofl/nunito | SIL OFL 1.1 (`fonts/Nunito-OFL.txt`) | Yes, only as pixels in redrawn pictures | English graphics text (`tools/gfx.py`) | None |

The game's text renderer uses no external font. See [engine notes](re/engine.md).
