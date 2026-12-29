"""Save editor for KanoYan (NPJH-00125): edits game-written plain saves (NPJH00125SYS + NPJH00125SCO).

Run with tools/debug/plain_save.ini (EncryptSave = False).

Examples:
    python -X utf8 tools/debug/save.py make-fixtures
    python -X utf8 tools/debug/save.py edit --base work/saves/base --out work/saves/custom --clear-all --skip-all 1
"""
import argparse
import shutil
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASE = ROOT / "work/saves/base"
DEFAULT_SAVES = ROOT / "work/saves"

SYS_DIR = "NPJH00125SYS"
SCO_DIR = "NPJH00125SCO"
SYS_SIZE = 0x3204
SCO_SIZE = 0x2940

# Stage group offsets in NPJH00125SCO/SV.DAT (each stage is u16 best turn count; 0 = uncleared)
SCO_GROUPS = {
    "story1": (0x000, 10),
    "story2": (0x01E, 10),
    "story3": (0x03C, 10),
    "lv1":    (0x05A, 10),
    "lv2":    (0x06E, 10),
    "lv3":    (0x082, 10),
    "lv4":    (0x096, 10),
    "lv5":    (0x0AA, 10),
    "lv6":    (0x0BE, 10),
    "lv7":    (0x0D2, 10),
    "lv8":    (0x0E6, 10),
}


def crc32_glbdt(buf: bytes) -> int:
    """Compute GlbDt's IEEE CRC-32 (0x49148 / 0x491ec in EBOOT.elf)."""
    assert len(buf) == SYS_SIZE
    return zlib.crc32(buf[:-4] + struct.pack("<I", 0x221)) & 0xFFFFFFFF


def edit_sys(data: bytes, *, text_speed=None, skip_all=None, auto_speed=None, bgm=None, se=None,
             tutorial_played=None, story_clear=False, mark_all_read=False) -> bytes:
    """Return edited NPJH00125SYS/SV.DAT bytes (0x3204 bytes)."""
    assert len(data) == SYS_SIZE, f"expected {SYS_SIZE} bytes (plain save), got {len(data)}"
    buf = bytearray(data)
    if text_speed is not None:
        buf[0x00] = max(0, min(100, int(text_speed)))
    if skip_all is not None:
        buf[0x01] = 1 if skip_all else 0
    if auto_speed is not None:
        buf[0x02] = max(0, min(100, int(auto_speed)))
    if bgm is not None:
        buf[0x03] = max(0, min(100, int(bgm)))
    if se is not None:
        buf[0x04] = max(0, min(100, int(se)))
    if story_clear:
        buf[0x0C] = 1
        buf[0x0D] = 1
        buf[0x0E] = 1
        buf[0x0F] = 1
    if mark_all_read:
        for o in range(0x4F8, 0x8F8):
            buf[o] = 0xFF
    if tutorial_played is not None:
        struct.pack_into("<I", buf, 0xA00, 1 if tutorial_played else 0)
    return bytes(buf)


def edit_sco(data: bytes, *, stage_turns: dict[tuple[str, int], int] | None = None,
             clear_groups: list[str] | None = None, default_turns: int = 12) -> bytes:
    """Return edited NPJH00125SCO/SV.DAT bytes (0x2940 bytes)."""
    assert len(data) == SCO_SIZE, f"expected {SCO_SIZE} bytes (plain save), got {len(data)}"
    buf = bytearray(data)
    if clear_groups:
        for g in clear_groups:
            off, cnt = SCO_GROUPS[g]
            for i in range(cnt):
                struct.pack_into("<H", buf, off + 2 * i, default_turns)
    if stage_turns:
        for (g, idx), turns in stage_turns.items():
            off, cnt = SCO_GROUPS[g]
            assert 0 <= idx < cnt, f"stage index {idx} out of range for {g}"
            struct.pack_into("<H", buf, off + 2 * idx, max(0, min(999, int(turns))))
    return bytes(buf)


def write_save_dir(base: Path, out: Path, sys_bytes: bytes, sco_bytes: bytes) -> Path:
    """Copy base SAVEDATA folders (preserving PARAM.SFO / icons) and overwrite SV.DAT."""
    for sub in (SYS_DIR, SCO_DIR):
        src = base / sub
        assert (src / "PARAM.SFO").is_file(), f"missing game-written base save: {src}"
        dst = out / sub
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    (out / SYS_DIR / "SV.DAT").write_bytes(sys_bytes)
    (out / SCO_DIR / "SV.DAT").write_bytes(sco_bytes)
    return out


def make_fixtures(base: Path = DEFAULT_BASE, out_root: Path = DEFAULT_SAVES) -> list[Path]:
    """Generate standard save test fixtures for --sav-cases and stress QA."""
    sys_base = (base / SYS_DIR / "SV.DAT").read_bytes()
    sco_base = (base / SCO_DIR / "SV.DAT").read_bytes()
    made = []

    # 1. All 110 puzzle stages cleared (100% CLEAR rate, all 11 pages unlocked), fast text, skip all
    s1_sys = edit_sys(sys_base, text_speed=100, skip_all=1, auto_speed=100, tutorial_played=1,
                      story_clear=True, mark_all_read=True)
    s1_sco = edit_sco(sco_base, clear_groups=list(SCO_GROUPS.keys()), default_turns=10)
    made.append(write_save_dir(base, out_root / "case_all_clear", s1_sys, s1_sco))

    # 2. Mid-progress + max-digit stress turns (999 / 99 / 1 turns on Level 1, 5 stages per level lv1..lv4)
    s2_sys = edit_sys(sys_base, text_speed=80, skip_all=0, tutorial_played=1)
    turns = {}
    for g in ("lv1", "lv2", "lv3", "lv4"):
        for i in range(5):
            turns[(g, i)] = 999 if (g == "lv1" and i == 0) else (99 if i == 1 else 15)
    for i in range(10):
        turns[("story1", i)] = 12
    s2_sco = edit_sco(sco_base, stage_turns=turns)
    made.append(write_save_dir(base, out_root / "case_mid_stress", s2_sys, s2_sco))

    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fix = sub.add_parser("make-fixtures", help="generate standard test/stress save fixtures in work/saves/")
    p_fix.add_argument("--base", type=Path, default=DEFAULT_BASE)
    p_fix.add_argument("--out", type=Path, default=DEFAULT_SAVES)

    p_ed = sub.add_parser("edit", help="create one edited save folder from a game-written base")
    p_ed.add_argument("--base", type=Path, default=DEFAULT_BASE)
    p_ed.add_argument("--out", type=Path, required=True)
    p_ed.add_argument("--text-speed", type=int)
    p_ed.add_argument("--skip-all", type=int, choices=[0, 1])
    p_ed.add_argument("--auto-speed", type=int)
    p_ed.add_argument("--bgm", type=int)
    p_ed.add_argument("--se", type=int)
    p_ed.add_argument("--tutorial-played", type=int, choices=[0, 1])
    p_ed.add_argument("--story-clear", action="store_true")
    p_ed.add_argument("--clear-all", action="store_true")
    p_ed.add_argument("--turns", type=int, default=12)

    a = ap.parse_args(argv)
    if a.cmd == "make-fixtures":
        paths = make_fixtures(a.base, a.out)
        for p in paths:
            print("wrote", p)
    elif a.cmd == "edit":
        sys_b = edit_sys(
            (a.base / SYS_DIR / "SV.DAT").read_bytes(),
            text_speed=a.text_speed, skip_all=a.skip_all, auto_speed=a.auto_speed,
            bgm=a.bgm, se=a.se, tutorial_played=a.tutorial_played, story_clear=a.story_clear,
        )
        sco_b = edit_sco(
            (a.base / SCO_DIR / "SV.DAT").read_bytes(),
            clear_groups=list(SCO_GROUPS.keys()) if a.clear_all else None,
            default_turns=a.turns,
        )
        out = write_save_dir(a.base, a.out, sys_b, sco_b)
        print("wrote", out)


if __name__ == "__main__":
    main()
