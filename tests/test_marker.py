"""English engine, marker widths, and the boundary between display strings and data."""
import json
import struct
import sys

import pytest

import archives
import extract
import insert
import iso9660
import layout
import marker
import sts


def marked(name):
    rows = json.loads((extract.SCRIPT / f"{name}.json").read_text(encoding="utf8"))
    for i, row in enumerate(rows, 1):
        row["en"] = marker.marker(row, i)
    return rows


def test_full_catalog_and_widths(tmp_path):
    source, = extract.check_rom.check()
    docs = {p.stem: marked(p.stem) for p in extract.SCRIPT.glob("*.json")}
    layout.export(docs, source, tmp_path / "text.tsv")
    assert sum(bool(r["en"]) for v in docs.values() for r in v) == 6024
    assert set("".join(marker.TORTURE.values())) == set(map(chr, range(32, 127)))
    assert all(len(line.split("\t")) == 4 for line in (tmp_path / "text.tsv").read_text(encoding="utf8").splitlines())
    line = docs["r1_t1_01"][0]
    with pytest.raises(ValueError, match="47 > 46"):
        layout.validate(dict(line, en="W"*47), ["speech"], layout.limits())
    with pytest.raises(ValueError, match="format tokens"):
        layout.validate(dict(line, jp="<fs 75>test</fs>"), ["small"], layout.limits())
    small = next(r for r in docs["r1_t1_03"] if r["id"] == "00090c55")
    assert layout.groups(small, {}) == ["small", "backlog_small"]
    with pytest.raises(ValueError, match="49 > 48"):
        layout.validate(dict(small, en="<fs 75>" + "W"*49 + "</fs>"), ["backlog_small"], layout.limits())
    next(r for r in docs["eboot"] if r["id"] == "elf_0d0a38")["en"] += "W"
    with pytest.raises(ValueError, match="combined firmware"):
        layout.export(docs, source, tmp_path / "oversize.tsv")


def test_all_display_operands_and_labels(disc_file):
    original = disc_file("STS.DAT")
    docs = {n: marked(n[:-4]) for n, _ in sts.files(original)}
    result = sts.rebuild(original, lambda n, t, p: insert.append_strings(t, p, docs[n], words=True))
    for (n, before), (name, after) in zip(sts.files(original), sts.files(result), strict=True):
        assert name == n
        ops, old = sts.parse(before)
        new_ops, pool = sts.parse(after)
        assert pool[4:len(old)] == old[4:]
        assert before[struct.unpack_from("<I", before, 28)[0]:] == after[struct.unpack_from("<I", after, 28)[0]:]
        for (pc, code, args), (q, op, data) in zip(ops, new_ops, strict=True):
            assert (pc, code) == (q, op)
            if code not in (0x3e, 0x54):
                assert args == data
        for row in docs[n]:
            if not row["en"]:
                continue
            for ptr in row["ptr"]:
                pos = struct.unpack_from("<H", after, ptr)[0] * 4
                assert pos >= len(old)
                assert pool[pos:pool.index(0, pos)+1] == insert.encode(row)


def test_caption_does_not_rename_shared_symbol(disc_file):
    src = disc_file("STS_DEF.TOB")
    rows = marked("definitions")
    patched = insert.definitions(src, rows)
    sym = 0x78a0 + 15 * 12
    assert src[sym:sym+4] == patched[sym:sym+4]
    title, = [r for r in rows if r["id"] == "def_090a"]
    caption = struct.unpack_from("<I", patched, title["ptr"][0])[0]
    assert caption != 0x90a
    start, = struct.unpack_from("<I", patched, 16)
    pool = bytes(b ^ 0xda for b in patched[start:])
    assert pool[caption:pool.index(0, caption)+1] == insert.encode(title)
    assert struct.unpack_from("<I", pool)[0] == len(pool)
    assert struct.unpack_from("<I", patched, 4)[0] == len(patched)


def test_limits_and_formatting():
    row = marked("eboot")[0]
    with pytest.raises(ValueError, match="slot"):
        insert.fixed(bytes(1 << 20), [dict(row, en="A" * row["slots"][1])])
    assert insert.encode(dict(row, box="dialogue", ptr=[0], en="<fs 75><100%</fs>")) == b"<fs 75>\x1c100%</fs>\0"
    assert layout.drawn("Need %d KB") == "Need 9999999999 KB"


def test_global_copies_and_param(disc_file):
    data = disc_file("DATA.DAT")
    rows = marked("global")
    copies = set()

    def edit(name, blob):
        if name.endswith("GLOBALTEXT.DAT"):
            copies.add(name)
            return insert.globals_blob(blob, rows)
        return blob

    changed = archives.rebuild(data, edit)
    assert copies == {"GLOBALTEXT.DAT", "INITARC.DAT/GLOBALTEXT.DAT"}
    assert [r["jp"] for r in extract.global_text(changed)] == [r["en"] for r in rows]
    source, = extract.check_rom.check()
    with source.open("rb") as disc:
        (_, lba, size, _), = [r for r in iso9660.listing(disc) if r[0] == "/PSP_GAME/PARAM.SFO"]
        disc.seek(2048 * lba)
        sfo = disc.read(size)
    param = marked("param")
    output = insert.fixed(sfo, param, sfo=True)
    assert extract.disc_title(output)[0]["jp"] == param[0]["en"]


def test_marker_routes_and_viewer(story_file):
    sys.path.insert(0, str(extract.ROOT / "tools/debug"))
    import kanoyan
    import viewer
    idx = kanoyan.load_sts_index(story_file)
    for _, kind, target, _, _ in kanoyan.read_scenes(extract.ROOT / "tools/debug/marker.tsv"):
        if kind == "script":
            kanoyan.resolve_target(target, idx)
    source, = extract.check_rom.check()
    original = viewer.live_ids(idx, source)
    assert len(original) == 5639
    assert all(key == value for key, value in original.items())
