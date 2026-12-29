# Skill gotchas

- `references/platform-psp.md`: `EncryptSave = False` in an `--appendconfig` INI must be placed inside the single `[SystemParam]` section; appending a duplicate `[SystemParam]` header was ignored by PPSSPPHeadless and kept `SV.DAT` encrypted (+16 bytes).
- `references/emulator-qa.md`: `psp.py` runs `sys.path.insert(0, HERE)` on import, which puts `$SKILL/scripts` ahead of `tools/debug/` and shadows a repo helper named `scene_states.py` if imported after `psp`.
