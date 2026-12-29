# Skill gotchas

- `references/platform-psp.md`: `EncryptSave = False` in an `--appendconfig` INI must be placed inside the single `[SystemParam]` section; appending a duplicate `[SystemParam]` header was ignored by PPSSPPHeadless and kept `SV.DAT` encrypted (+16 bytes).
- `references/emulator-qa.md`: `psp.py` runs `sys.path.insert(0, HERE)` on import, which puts `$SKILL/scripts` ahead of `tools/debug/` and shadows a repo helper named `scene_states.py` if imported after `psp`.
- `references/platform-psp.md`: Three of KanoYan's 37 gzip members differ from local level-1 zlib even after stripping the variable header. Keep the original stream for every unchanged member to preserve disc identity.
- `references/pipeline.md` §Extract: KanoYan shares pool offsets between internal labels and displayed choices or scene titles. Classify each pointer by its use and repoint only the display operands.
- `references/pipeline.md` §Marker: A 64-byte render buffer held only 31 printable characters because the parser expanded ASCII into two-byte Japanese. Check the parser, run copies and gradual reveal together.
- `references/platform-psp.md`: FONT16 has metrics but the normal draw path advanced a full em even for ASCII. The live size for inline scaling comes from the font manager. ASCII 5C was a yen sign.
- `references/emulator-qa.md`: A string viewer that injects source pool offsets silently shows Japanese after append-only relocation. Map each source ID to the actual operand in the tested ISO before injection.
