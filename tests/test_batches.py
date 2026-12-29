"""The translation gate: per-line widths, per-page glossary terms, and pages read from the script."""
import batches

PAGE = ["00070182", "000701c1"]  # not real IDs: a two-line page
TERMS = [(["夏海"], ["Natsumi"], ["Natumi"])]


def row(key, jp):
    return {"id": key, "box": "dialogue", "jp": jp, "en": "", "speaker": "地"}


def test_terms_are_checked_per_page(monkeypatch):
    entries = {PAGE[0]: row(PAGE[0], "夏海さんが"), PAGE[1]: row(PAGE[1], "走った。")}
    monkeypatch.setattr(batches, "boxes", lambda: ({}, {}, [("r", "s", PAGE)], {i: 0 for i in PAGE}))
    ok = {PAGE[0]: "Off she ran,", PAGE[1]: "did Natsumi-san."}
    assert not batches.page_problems(entries, ok, TERMS)
    assert not batches.page_problems(entries, ok | {PAGE[1]: "didn't look back."}, TERMS)  # a pronoun will do
    assert batches.page_problems(entries, {i: "Gone." for i in PAGE}, TERMS)  # neither name nor pronoun
    assert len(batches.page_problems(entries, ok | {PAGE[1]: "did Natumi."}, TERMS)) == 2  # Avoid, near miss
    assert len(batches.page_problems(entries, ok | {PAGE[1]: "did Natsumi."}, TERMS)) == 1  # honorific
    assert not batches.page_problems(entries, ok | {PAGE[1]: ""}, TERMS)  # unfinished page: nothing to judge


def test_width_and_encoding():
    entries = batches.index()
    line = entries["00070027"]
    assert not batches.problems(line, "x" * 46, [])
    assert batches.problems(line, "x" * 47, [])
    assert batches.problems(line, "caf\u00e9", [])
    assert batches.width_problems(next(e for e in entries.values() if e["box"] == "track"), "Song")


def test_pages_cover_every_dialogue_line():
    pages = batches.boxes()[2]
    dialogue = {k for k, e in batches.index().items() if e["box"] == "dialogue"}
    assert {i for _, _, ids in pages for i in ids} == dialogue
    assert ("r1_t1_01", "佐倉学校でﾉ生活ぶﾘ", ["00070027", "0007002b"]) in pages
