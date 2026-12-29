"""Phase 4. Keep the committed script tied to its original bytes and pointer sites."""
from collections import Counter
import json
import struct

import pytest

import extract
import sts


def test_original_ranges_and_references():
    source, = extract.check_rom.check()
    docs = extract.from_disc(source)
    # A clone with just the ISO can test all but the separately prepared ELF.
    # The phase gate always requires the original ELF.
    if extract.ELF.exists():
        docs["eboot"] = extract.executable(extract.ELF.read_bytes())
        assert len(docs["eboot"]) == 37
    extract.process(docs, extract.SCRIPT)
    assert len(docs["definitions"]) == 143
    uses = Counter()
    for rows in docs.values():
        for row in rows:
            if "lines" in row:
                uses[row["box"]] += len(row["ptr"])
    assert uses == dict(dialogue=5971, choice=220, debug_number=29, debug_name=9, error=4)
    assert [r["id"] for r in docs["r1_t1_02"] if r["box"] == "choice"] == [
        "00080014_choice", "0008001a_choice", "00080021_choice"]
    assert any(r["jp"] == "……" for r in docs["r1_t1_04"])
    assert docs["r1_t1_01"][0]["jp"] == "白いウサギに導かれ、"
    assert any(r["speaker"] == "冬木" for r in docs["r1_t1_01"])


def test_shared_symbol_and_title(disc_file):
    blob = disc_file("STS_DEF.TOB")
    rows, _ = extract.definitions(blob)
    title, = (row for row in rows if row["jp"] == "プロローグ")
    # Both records point to the same bytes. Only the scene caption can move.
    assert title["ptr"] == [0x365d0 + 8 + 4]
    for pos in (0x78a0 + 15 * 12, title["ptr"][0]):
        assert struct.unpack_from("<I", blob, pos)[0] == int(title["id"][4:], 16)


def test_bad_pointer_and_unreferenced_string(disc_file):
    _, speakers = extract.definitions(disc_file("STS_DEF.TOB"))
    tob = bytearray(sts.files(disc_file("STS.DAT"))[7][1])
    # Move choice 1 to an interior word, then to choice 2. Both must fail.
    for target, reason in [(0x15, "bad pool target"), (0x1a, "unclassified pool")]:
        struct.pack_into("<H", tob, 118, target)
        with pytest.raises(ValueError, match=reason):
            extract.scenario(8, "r1_t1_02.tob", tob, speakers)


def test_codec_and_padding():
    assert extract.decode(b"\xb1\x01\xb2", "sts") == "あ[01]い"
    assert extract.decode(b"\xb1\x01\xb2", "cp932") == "ｱ[01]ｲ"
    assert extract.decode(" ｰー･・\n".encode("cp932"), "sts") == r" ｰー･・\n"
    assert list(extract.strings(b"a\0\xff\x81", 0, 4, "sts", 4)) == [(0, "a", 4)]
    with pytest.raises(ValueError):
        list(extract.strings(b"a\0\xff\x81", 0, 4, "sts", 4, zero_pad=True))
    with pytest.raises(ValueError):
        list(extract.strings(b"a\0", 0, 1, "sts"))


def test_dump_preserves_translations_and_rejects_drift(tmp_path):
    rows = [extract.entry("test", "system", "確認")]
    docs = {"prompts": rows}
    path = tmp_path / "prompts.json"
    extract.process(docs, tmp_path, dump=True)
    translated = [dict(rows[0], en="Confirm", status="done")]
    path.write_text(json.dumps(translated), encoding="utf8")
    extract.process(docs, tmp_path, dump=True)
    assert json.loads(path.read_text(encoding="utf8")) == translated
    with pytest.raises(ValueError, match="changed jp"):
        extract.verify(rows, [dict(rows[0], jp="確認 ")], "prompts")
