"""Keep the no-edit build exact and exercise the writers with actual changes."""
import random
import struct

import pytest

import archives
import build
import sts


def test_disc_identity():
    build.build(identity=True)


def test_comparison_rejects_a_changed_byte_and_truncation(tmp_path):
    a, b = tmp_path / "original", tmp_path / "copy"
    a.write_bytes(b"1234")
    for bad, offset in ((b"1235", 3), (b"123", 3), (b"12345", 4)):
        b.write_bytes(bad)
        with pytest.raises(ValueError, match=f"offset {offset:#x}"):
            build.verify(a, b)


def test_pool_growth_moves_the_following_files_and_keeps_the_trailer(disc_file):
    data = disc_file("STS.DAT")
    before = sts.files(data)
    assert len(before) == 15

    def edit(name, tob, pool):
        return tob, pool + b"abc\0" if name == before[0][0] else pool

    after = sts.files(sts.rebuild(data, edit))
    assert after[1:] == before[1:]
    old, new = before[0][1], after[0][1]
    for offset in (4, 28):
        assert struct.unpack_from("<I", new, offset)[0] == struct.unpack_from("<I", old, offset)[0] + 4
    end = struct.unpack_from("<I", old, 28)[0]
    assert new[end + 4:] == old[end:]
    _, pool = sts.parse(new)
    assert pool.endswith(b"abc\0")
    assert struct.unpack_from("<I", pool)[0] == len(pool)


def test_repack_both_globaltext_copies_and_relocate_nested_data(disc_file):
    data = disc_file("DATA.DAT")
    original = {entry.name: entry for entry in archives.entries(data)}
    assert len(original) == 297
    assert sum(bool(entry.unpacked) for entry in original.values()) == 37
    # Force growth past the aligned end of each slot, even after compression.
    replacement = random.Random(125).randbytes(16384)
    seen = set()

    def edit(path, plain):
        seen.add(path)
        return replacement if path.split("/")[-1] == "GLOBALTEXT.DAT" else plain

    rebuilt = archives.rebuild(data, edit)
    assert len(seen) == 297 - 4 + 124 + 16 + 3 + 17
    entries = {entry.name: entry for entry in archives.entries(rebuilt)}
    assert list(entries) == list(original)
    assert entries["GLOBALTEXT.DAT"].read(rebuilt) == replacement
    for name in ("GLOBALTEXT.DAT", "INITARC.DAT"):
        assert entries[name].offset >= len(data)
        assert entries[name].offset % 2048 == 0
    inner = entries["INITARC.DAT"].read(rebuilt)
    nested = {entry.name: entry for entry in archives.entries(inner)}
    assert nested["GLOBALTEXT.DAT"].read(inner) == replacement
    assert nested["GLOBALTEXT.DAT"].offset % 512 == 0
    for name, entry in original.items():
        if name not in ("GLOBALTEXT.DAT", "INITARC.DAT"):
            assert entries[name] == entry
            assert entry.read(rebuilt) == entry.read(data)
