"""Assign each original ID to every screen where it is drawn. See docs/boxes.tsv."""
from collections import defaultdict
import re

import boxes
import extract
import iso9660
import sts

# These stay in the extraction/roundtrip, but have no player text field.
DATA = {"debug_name", "debug_number", "error", "item", "side_menu", "track", "location"}
BOXES = extract.ROOT / "docs/boxes.tsv"
SIZE = re.compile(r"<(?:fs (?:75|125)|/fs)>")


def excluded(row):
    return row["box"] in DATA or not row["jp"].strip()


def story_files(source):
    """[(entry ID, name, tob)] of STS.DAT on the disc image."""
    with source.open("rb") as f:
        (_, lba, size, _), = [r for r in iso9660.listing(f) if r[0] == "/PSP_GAME/USRDIR/STS.DAT"]
        f.seek(lba * 2048)
        return [(eid, *entry) for eid, entry in enumerate(sts.files(f.read(size)), 1)]


def pages(source):
    """[(file stem, scene label, [dialogue IDs])] in script order: the lines on screen between two key waits."""
    result = []
    for eid, name, tob in story_files(source):
        ops, pool = sts.parse(tob)
        scene, page = "", []
        for _, op, args in ops:
            if op == 0x3e:
                page.append(f"{eid:04x}{int.from_bytes(args, 'little'):04x}")
            elif op in (0x3f, 0x41, 0x48, 0x54, 0x09):
                if page:
                    result.append((name.split(".")[0], scene, page))
                page = []
                if op == 0x09:
                    scene = sts.string(pool, args[2:4])
        if page:
            result.append((name.split(".")[0], scene, page))
    return result


def story_groups(source):
    """Use the mode and speaker at each *use*, including shared pool words."""
    groups = defaultdict(set)
    for eid, name, tob in story_files(source):
        lines, named = 3, False
        for _, op, args in sts.parse(tob)[0]:
            if op == 0x48:
                lines = int.from_bytes(args, "little")
                extract.require(lines in (3, 9), f"{name}: unknown layout {lines}")
            elif op == 0x3c:
                named = any(args)
            elif op == 0x3e:
                key = f"{eid:04x}{int.from_bytes(args, 'little'):04x}"
                groups[key].add("letter" if lines == 9 else "speech" if named else "narration")
                groups[key].add("backlog")
    return groups


def groups(row, story):
    key, box = row["id"], row["box"]
    if excluded(row):
        return []
    if box == "dialogue":
        if "<fs 75>" in row["jp"]:
            return ["small", "backlog_small"]
        if "<fs 125>" in row["jp"]:
            return ["large", "backlog_large"]
        return sorted(story[key])
    if box == "speaker":
        return ["speaker", "log_name"]
    if box in ("save_info", "scene", "disc_title") or key == "elf_0d63c0":
        # PSP metadata. Independently bounded by the literal/SFO slots.
        return ["save_detail" if box == "scene" else "metadata"]
    if box == "choice":
        return ["choice" if key.startswith(("0008", "elf_")) else "debug_choice"]
    if box == "name_format":
        return ["debug_choice"]
    if box in ("system", "save_prompt"):
        return ["notice" if row.get("index") == 16 else "system"]
    return [box]


def drawn(text):
    return SIZE.sub("", text).replace("%d", "9" * 10).replace("%s", "W" * 13)


def limits():
    result = {}
    for line in BOXES.read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        group, wrap, cells, shot, note = line.split("\t")
        extract.require(group not in result, f"duplicate box: {group}")
        result[group] = int(cells)
    return result


def validate(row, groups_for_id, budgets):
    """Check the English line, preserving the scenario program's page layout."""
    key, jp, en = row["id"], row["jp"], row["en"]
    extract.require(en and en.isascii() and all(c.isprintable() for c in en), f"{key}: expected printable ASCII")
    for pattern in (SIZE, re.compile(r"%[ds]") if "slots" in row else None):
        if pattern:
            extract.require(pattern.findall(jp) == pattern.findall(en), f"{key}: changed format tokens")
    extract.require(en.count(r"\n") == jp.count(r"\n"), f"{key}: changed line count")
    if row["box"] == "system":
        extract.require(jp.endswith(r"\n") == en.endswith(r"\n"), f"{key}: changed final break")
    if "slots" in row and row["box"] != "system":
        raw = en.replace(r"\n", "\n").encode("ascii")
        extract.require(len(raw) < row["slots"][1], f"{key}: exceeds literal slot")
    extract.require(groups_for_id, f"{key}: missing layout")
    for group in groups_for_id:
        width = max(map(len, drawn(en).split(r"\n")))
        extract.require(width <= budgets[group], f"{key}: {width} > {budgets[group]} in {group}")


def gate(path):
    """The skill's box gate on an exported TSV: wrap modes and proof shots, not only widths."""
    bad = boxes.problems(boxes.read_tsv(path, 4), boxes.read_tsv(BOXES, 4), extract.ROOT)
    extract.require(not bad, "\n".join(bad))


def export(docs, source, path):
    story, budgets = story_groups(source), limits()
    title = "".join(r["en"] for r in docs["eboot"] if r["id"] in ("elf_0d0a28", "elf_0d0a38"))
    extract.require(len(title) <= 36, "combined firmware save title exceeds 36 characters")
    covered, skipped = set(), 0
    with path.open("w", encoding="utf8", newline="\n") as out:
        for rows in docs.values():
            for row in rows:
                if excluded(row):
                    extract.require(not row["en"], f"{row['id']}: internal data changed")
                    skipped += 1
                    continue
                boxes = groups(row, story)
                validate(row, boxes, budgets)
                for i, group in enumerate(boxes, 1):
                    covered.add(group)
                    key = row["id"] + (f"#{i}" if i > 1 else "")
                    print(key, group, drawn(row["jp"]), drawn(row["en"]), sep="\t", file=out)
    extract.require(covered == budgets.keys(), f"unused groups: {budgets.keys() - covered}")
    print(f"{len(covered)} layouts. {skipped} internal or spacing-only IDs kept intact.")


if __name__ == "__main__":
    import json
    import build
    import check_rom

    source, = check_rom.check()
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8-sig")) for p in extract.SCRIPT.glob("*.json")}
    build.BUILD.mkdir(exist_ok=True)
    text = build.BUILD / "text.tsv"
    export(docs, source, text)
    gate(text)
    print(f"boxes ok: {text.relative_to(extract.ROOT).as_posix()}")
