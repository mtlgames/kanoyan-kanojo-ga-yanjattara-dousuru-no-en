# Skill gotchas

- `references/platform-psp.md`: `EncryptSave = False` in an `--appendconfig` INI must be placed inside the single `[SystemParam]` section; appending a duplicate `[SystemParam]` header was ignored by PPSSPPHeadless and kept `SV.DAT` encrypted (+16 bytes).
- `references/emulator-qa.md`: `psp.py` runs `sys.path.insert(0, HERE)` on import, which puts `$SKILL/scripts` ahead of `tools/debug/` and shadows a repo helper named `scene_states.py` if imported after `psp`.
- `references/platform-psp.md`: Three of KanoYan's 37 gzip members differ from local level-1 zlib even after stripping the variable header. Keep the original stream for every unchanged member to preserve disc identity.
- `references/pipeline.md` §Extract: KanoYan shares pool offsets between internal labels and displayed choices or scene titles. Classify each pointer by its use and repoint only the display operands.
