# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| FONT16 | Original disc, inside FONTARC.DAT | Proprietary | No font file distributed | Dialogue and system text | Glyph sheet and metrics unchanged. The renderer uses half-size advances and flips the slash vertically for backslash. |

The phase 5 build uses no external fonts. See [engine notes](re/engine.md) and add any fonts used in redraws here.
