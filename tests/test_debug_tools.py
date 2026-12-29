"""Unit tests for the phase 2 debug tool (save editor, scene list, STS label resolver, string viewer IDs)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import kanoyan  # noqa: E402
import save as save_mod  # noqa: E402
import strings  # noqa: E402
import viewer  # noqa: E402


@pytest.mark.parametrize("table", ["scenes", "flow"])
def test_scenes_tsv_resolves_all_script_targets(story_file, table):
    rows = kanoyan.read_scenes(ROOT / f"tools/debug/{table}.tsv")
    assert len(rows) >= 25
    names = [r[0] for r in rows]
    assert len(names) == len(set(names)), "duplicate scene names in scenes.tsv"

    sts_idx = kanoyan.load_sts_index(story_file)
    for name, kind, target, _post, proof in rows:
        assert kind in ("boot", "menu", "script"), f"{name}: bad kind {kind}"
        assert proof, f"{name}: empty proof"
        if kind == "script":
            eid, pc_w = kanoyan.resolve_target(target, sts_idx)
            assert 1 <= eid <= 15
            assert pc_w >= 2


def test_coverage_reads_menus_and_nameplates(story_file):
    index = kanoyan.load_sts_index(story_file)
    table = {r["id"]: r for r in strings.rows()}
    assert strings.drawn_at("r1_t1_02.tob:op=0x53", index, table) == [
        "00080014_choice", "0008001a_choice", "00080021_choice"]
    assert strings.drawn_at("sts_debASA.tob:0x12d7", index, table) == ["def_0a33"]  # Kana, shown as Kanaemon


def test_save_editor_layout_and_crc():
    sys_zero = bytes(save_mod.SYS_SIZE)
    sco_zero = bytes(save_mod.SCO_SIZE)

    sys_ed = save_mod.edit_sys(sys_zero, text_speed=100, skip_all=1, auto_speed=80, bgm=60, se=40,
                               tutorial_played=1, story_clear=True, mark_all_read=True)
    assert len(sys_ed) == save_mod.SYS_SIZE
    assert list(sys_ed[:5]) == [100, 1, 80, 60, 40]
    assert list(sys_ed[0x0C:0x10]) == [1, 1, 1, 1]
    assert struct.unpack_from("<I", sys_ed, 0xA00)[0] == 1
    assert all(b == 0xFF for b in sys_ed[0x4F8:0x8F8])
    assert isinstance(save_mod.crc32_glbdt(sys_ed), int)

    sco_ed = save_mod.edit_sco(sco_zero, clear_groups=list(save_mod.SCO_GROUPS.keys()), default_turns=12)
    assert len(sco_ed) == save_mod.SCO_SIZE
    for g, (off, cnt) in save_mod.SCO_GROUPS.items():
        vals = struct.unpack_from(f"<{cnt}H", sco_ed, off)
        assert vals == (12,) * cnt, g

    sco_custom = save_mod.edit_sco(sco_zero, stage_turns={("lv1", 0): 999, ("story1", 0): 12})
    assert struct.unpack_from("<H", sco_custom, 0x05A)[0] == 999
    assert struct.unpack_from("<H", sco_custom, 0x000)[0] == 12


def test_viewer_collect_ids_covers_all_story_files(story_file):
    sts_idx = kanoyan.load_sts_index(story_file)
    sample = viewer.collect_ids(sts_idx, sample=12)
    assert len(sample) == 12
    entries = {pid >> 16 for pid in sample}
    assert len(entries) >= 5
    all_ids = viewer.collect_ids(sts_idx, all_story=True)
    assert len(all_ids) > 4000
