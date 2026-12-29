"""Phase 7. The verifier must reject a build that leaves a Japanese pointer or writes outside its ranges."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

import build
import extract
import insert
import iso9660
import jp_scan
import layout
import sts
import verify_build


def rows(name):
    return json.loads((extract.SCRIPT / f"{name}.json").read_text(encoding="utf-8-sig"))


def test_stale_story_operand(disc_file):
    original = disc_file("STS.DAT")
    docs = {name[:-4]: rows(name[:-4]) for name, _ in sts.files(original)}
    built = sts.rebuild(original, lambda n, t, p: insert.append_strings(t, p, docs[n[:-4]], words=True))
    assert verify_build.story(original, built, docs) > 5000
    first = docs["r1_t1_01"][0]
    ptr, before = first["ptr"][0], dict(sts.files(original))["r1_t1_01.tob"]

    def stale(name, tob, pool):
        if name == "r1_t1_01.tob":
            tob = bytearray(tob)
            tob[ptr:ptr + 2] = before[ptr:ptr + 2]  # the English stays in the pool
        return tob, pool

    with pytest.raises(ValueError, match=first["id"]):
        verify_build.story(original, sts.rebuild(built, stale), docs)


def test_leftover_japanese(disc_file):
    hits = list(jp_scan.global_text("\0Save?\0セーブ\0".encode("cp932")))
    assert hits == [("global 2", "セーブ")]
    with pytest.raises(ValueError, match="global 2"):
        jp_scan.check(hits)
    original = dict(jp_scan.story(disc_file("STS.DAT")))
    assert "sts 3e" in original  # an untranslated dialogue line is caught at its pointer


def test_box_gate(tmp_path):
    text = tmp_path / "text.tsv"
    text.write_text("x\tundeclared\tjp\ten\n", encoding="utf8")
    with pytest.raises(ValueError, match="no box row"):
        layout.gate(text)


def test_unrelated_byte():
    source, = extract.check_rom.check()
    build.BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build.BUILD) as tmp:
        out, log = Path(tmp) / "test.iso", []
        sfo = bytearray(verify_build.read(source)["/PSP_GAME/PARAM.SFO"])
        sfo[-1] ^= 1
        iso9660.patch(source, out, {"PSP_GAME/PARAM.SFO": bytes(sfo)}, log)
        verify_build.check_writes(source, out, log)
        for planned in ([], [(0x100, b"X")]):  # unplanned, then planned but outside every range
            with out.open("r+b") as f:
                f.seek(0x100)
                f.write(b"X")
            with pytest.raises(ValueError, match="0x000100|0x100"):
                verify_build.check_writes(source, out, log + planned)
