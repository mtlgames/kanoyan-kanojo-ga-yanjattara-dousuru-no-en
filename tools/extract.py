"""Extract the original Japanese text, or verify script/ without touching translations."""
import argparse
from collections import Counter, defaultdict
from functools import cache
import hashlib
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import unicodedata

import archives
import check_rom
import iso9660
import sts
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
TARGET = "en"
ELF_SHA256 = "f309eef5be2113c370c13ef9588e4301f5e4223f0f6088f807180fae7f74ba28"


def require(condition, message):
    if not condition:
        raise ValueError(message)


@cache
def codec(kind):
    """Generate a table using canonical CP932 keys. STS uses compact hiragana."""
    lines = [r"0a=\n", "09={tab}"]
    for i in range(32, 0x10000):
        raw = i.to_bytes(1 if i < 256 else 2, "big")
        try:
            char = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(char) != 1 or char.encode("cp932") != raw:
            continue
        if kind == "sts" and 0xa1 <= i <= 0xdd and i not in (0xa5, 0xb0):
            char = unicodedata.normalize("NFKC", char)
            if "ァ" <= char <= "ン":
                char = chr(ord(char) - 0x60)
        if kind == "utf8":
            raw = char.encode("utf8")
        lines.append(f"{raw.hex()}={char}")
    return Table(lines)


def decode(raw, kind):
    table = codec(kind)
    text, size = table.decode(raw, length=len(raw))
    require(size == len(raw) and table.encode(text) == raw, f"{kind} roundtrip failed: {raw!r}")
    return text


def strings(blob, start, end, kind, alignment=1, *, zero_pad=False):
    """Consume the exact interval, including the NULs and alignment bytes."""
    require(0 <= start <= end <= len(blob), "invalid text interval")
    pos = start
    while pos < end:
        nul = blob.index(0, pos, end)
        after = (nul + alignment) & -alignment
        require(after <= end, f"short padding at {nul:#x}")
        if zero_pad:
            require(not any(blob[nul+1:after]), f"nonzero padding at {nul:#x}")
        yield pos, decode(blob[pos:nul], kind), after - pos
        pos = after


def pool_strings(pool, kind, alignment):
    require(struct.unpack_from("<I", pool)[0] == len(pool), "wrong pool size")
    return {pos: text for pos, text, _ in strings(pool, 4, len(pool), kind, alignment)}


def entry(key, box, jp, **metadata):
    return {"id": key, "box": box, **metadata, "jp": jp, TARGET: "", "status": "new", "notes": ""}


# STS_DEF.TOB table stride and string fields. Unlisted fields are numbers.
# A None box means a symbol or resource identifier, never a display pointer.
DEFS = [
    (12, {0: None}), (12, {0: None}), (12, {0: None}),  # flags, variables, entries
    (12, {0: "speaker"}), (12, {0: "side_menu"}),
    (12, {0: None, 4: None}),  # portraits
    (12, {0: None, 4: None, 8: "item"}),  # symbol, image and caption
    (12, {0: None, 4: None}), (12, {0: None, 4: None}),  # backgrounds, events
    (0, {}), (28, {0: None, 4: None, 24: "track"}),
    (24, {0: None, 4: None}), (0, {}),  # sound effects
    (20, {0: "location"}), (12, {0: None, 4: None}),  # locations, animations
    (8, {0: None, 4: "scene"}),
]


def definitions(blob):
    size, pool_at = struct.unpack_from("<I8xI", blob, 4)
    require(size == len(blob) and blob[:4] == b"Tob\0", "bad STS_DEF header")
    pool = pool_strings(bytes(b ^ 0xda for b in blob[pool_at:]), "cp932", 1)
    seen, refs, speakers = set(), defaultdict(list), {}
    cursor = 160
    for table, (stride, fields) in enumerate(DEFS):
        count, start = struct.unpack_from("<II", blob, 28 + table * 8)
        require(start == cursor and (stride or count == 0), f"bad definition table {table}")
        for index in range(count):
            for offset, box in fields.items():
                ptr = start + stride * index + offset
                target, = struct.unpack_from("<I", blob, ptr)
                if not target:
                    continue
                require(target in pool, f"bad STS_DEF pointer at {ptr:#x}")
                seen.add(target)
                if box == "speaker":
                    speakers[index] = pool[target]
                if box:
                    refs[target, box].append(ptr)
        cursor += count * stride
    require(cursor == pool_at and seen == pool.keys(), "unclassified definition data")
    rows = [entry(f"def_{pos:04x}", box, pool[pos], ptr=ptrs)
            for (pos, box), ptrs in refs.items()]
    return rows, speakers


# opcode -> (byte offset within arguments, display group or None for data)
OPERANDS = {
    0x01: (0, None),  # .sts source filename
    0x09: (2, None), 0x31: (0, None),  # internal labels
    0x0c: (0, "error"), 0x3e: (0, "dialogue"), 0x54: (4, "choice"),
    0x84: (4, "debug_name"), 0x87: (2, "debug_number"),
}


def scenario(eid, name, tob, speakers):
    ops, raw = sts.parse(tob)
    pool = pool_strings(raw, "sts", 4)
    start, code, _, end = struct.unpack_from("<4I", tob, 16)
    require(pool[4] == "./../tob/" + name, f"{name}: bad source path")
    seen = {4}
    labels, refs = [], defaultdict(list)
    line, speaker = 0, ""
    for pc, opcode, args in ops:
        require(pc + 2 + len(args) <= start, f"{name}: instruction crosses into pool")
        if opcode == 0x3c:
            who, alias = struct.unpack("<HH", args)
            speaker = speakers[alias or who]
        if opcode not in OPERANDS:
            continue
        offset, box = OPERANDS[opcode]
        word, = struct.unpack_from("<H", args, offset)
        require(word * 4 in pool, f"{name}: bad pool target {word:#x} at {pc:#x}")
        seen.add(word * 4)
        if opcode == 0x01:
            line, = struct.unpack_from("<H", args, 2)
            require(pool[word * 4] == name[:-4] + ".sts", f"{name}: wrong source filename")
        elif opcode == 0x09:
            label, = struct.unpack_from("<H", args)
            if label != 0xffff:
                require(label == len(labels) + 1, f"{name}: wrong label number")
                labels.append((word, (pc - code) // 2 - 3))
        if box:
            refs[word, box].append((pc + 2 + offset, line, speaker))
    require(seen == pool.keys(), f"{name}: unclassified pool entries {pool.keys() - seen}")
    require(list(struct.iter_unpack("<HH", tob[end:])) == [(1, len(labels)), *labels, (0, 0)],
            f"{name}: label table disagrees with code")
    rows = []
    for (word, box), uses in refs.items():
        # Keep the viewer ID for dialogue. Some debug strings double as choices.
        key = f"{eid:04x}{word:04x}"
        if box != "dialogue":
            key += "_" + box
        ptrs, lines, names = zip(*uses)
        rows.append(entry(key, box, pool[word * 4], ptr=list(ptrs), lines=list(lines),
                          speaker=" / ".join(dict.fromkeys(names)) if box == "dialogue" else ""))
    return rows


def member(data, name):
    found = [e for e in archives.entries(data) if e.name == name]
    require(len(found) == 1, f"missing or duplicate member {name}")
    return found[0].read(data)


def global_text(data):
    outer = member(data, "GLOBALTEXT.DAT")
    inner = member(member(data, "INITARC.DAT"), "GLOBALTEXT.DAT")
    require(inner == outer, "GLOBALTEXT copies differ")
    rows = []
    for index, (pos, text, size) in enumerate(strings(outer, 0, len(outer), "cp932")):
        require(bool(index) == bool(text), f"unexpected GLOBALTEXT slot {index}")
        if index:
            rows.append(entry(f"global_{pos:04x}", "system", text, index=index, slots=[pos, size]))
    require(len(rows) == 62, "GLOBALTEXT count changed")
    return rows


def disc_title(blob):
    keys, values, count = struct.unpack_from("<III", blob, 8)
    for i in range(count):
        key, fmt, used, capacity, offset = struct.unpack_from("<HHIII", blob, 20 + 16 * i)
        if blob[keys + key:blob.index(0, keys + key)] == b"TITLE":
            pos = values + offset
            require(fmt == 0x204 and used <= capacity and pos + capacity <= len(blob)
                    and not any(blob[pos + used:pos + capacity]), "bad SFO title")
            (_, text, _), = strings(blob, pos, pos + used, "utf8")
            return [entry(f"sfo_{pos:04x}", "disc_title", text, slots=[pos, capacity])]
    raise ValueError("missing SFO title")


# Aligned literal runs, end exclusive. Keep save formatting strings as data.
LITERALS = [
    (0xd0a28, 0xd0c04, "utf8", "save_info"),
    (0xd0c04, 0xd0c0c, "utf8", None),
    (0xd1e10, 0xd1ec0, "cp932", "stage_prompt"),
    (0xd3c20, 0xd3c28, "sts", "choice"),
    (0xd3c28, 0xd3c30, "cp932", "name_format"),
    (0xd6188, 0xd61b8, "cp932", "stage_prompt"),
    (0xd62c0, 0xd6370, "cp932", "save_prompt"),
    (0xd63a4, 0xd63c0, "cp932", None),
    (0xd63c0, 0xd63d0, "cp932", "save_prompt"),
    (0xd6a50, 0xd6aa8, "cp932", "tutorial_prompt"),
    (0xd6cc0, 0xd6dac, "cp932", "tutorial_menu"),
]
# Image/audio diagnostics, VM errors, dummy string and logging format.
DIAGNOSTICS = {
    0xcf61c, 0xcf92c, 0xcfcf4, 0xd0d1c, 0xd0d28, 0xd1ccc, 0xd1d9c, 0xd1dc0, 0xd1dd8,
    0xd2c10, 0xd2c28, 0xd2c68, 0xd2c88, 0xd2cc0, 0xd333c, 0xd3400, 0xd3428, 0xd3534,
    0xd3744, 0xd375c, 0xd3794, 0xd37ac, 0xd37d4, 0xd37e8, 0xd381c, 0xd3870, 0xd388c,
    0xd4694, 0xd46bc, 0xd46fc, 0xd471c, 0xd4734, 0xd475c, 0xd4770, 0xd4794, 0xd47ac,
    0xd47f8, 0xd4820, 0xd483c, 0xd4890, 0xd48ac,
}


@cache
def elf():
    """The original executable, decrypted from the checked disc."""
    import pyeboot

    source, = check_rom.check()
    with source.open("rb") as disc:
        (_, lba, size, _), = [f for f in iso9660.listing(disc) if f[0] == "/PSP_GAME/SYSDIR/EBOOT.BIN"]
        disc.seek(lba * 2048)
        encrypted = disc.read(size)
    with TemporaryDirectory() as tmp:
        binary, plain = Path(tmp) / "EBOOT.BIN", Path(tmp) / "EBOOT.elf"
        binary.write_bytes(encrypted)
        pyeboot.decrypt(str(binary), str(plain))
        return plain.read_bytes()


def executable(elf):
    require(hashlib.sha256(elf).hexdigest() == ELF_SHA256, "expected the original executable")
    rows, covered = [], set()
    for start, end, kind, box in LITERALS:
        for pos, text, size in strings(elf, start, end, kind, 4, zero_pad=True):
            require(text and pos not in covered, f"unexpected literal at {pos:#x}")
            if box:
                rows.append(entry(f"elf_{pos:06x}", box, text, slots=[pos, size], encoding=kind))
                covered.add(pos)
    # Independent scan of the literal area, including single kanji and punctuation.
    found = set()
    for m in re.compile(rb"[^\0]+").finditer(elf, 0xcef00, 0xd7000):
        # Binary constants between the save filename pattern and SV.DAT.
        if m.start() == 0xd0d4a and m.group() == bytes.fromhex("2032e2a16dd0cccccc"):
            continue
        for encoding in ("utf8", "cp932"):
            try:
                text = m.group().decode(encoding)
            except UnicodeDecodeError:
                continue
            if (re.search("[ぁ-ヶ一-龠！-～【】]", text)
                    and all(c.isprintable() or c in "\n\t\r　" for c in text)):
                found.add(m.start())
                break
    for pos in DIAGNOSTICS:
        decode(elf[pos:elf.index(0, pos)], "cp932")
    require(found == covered | DIAGNOSTICS, f"ELF coverage mismatch: {found ^ (covered | DIAGNOSTICS)}")
    return rows


def from_disc(source):
    with source.open("rb") as disc:
        index = {path: (lba, size) for path, lba, size, _ in iso9660.listing(disc)}

        def read(path):
            lba, size = index["/PSP_GAME/" + path]
            disc.seek(lba * 2048)
            return disc.read(size)

        mao = read("USRDIR/STS.MAO")
        offset, = struct.unpack_from("<I", mao, 16)
        metadata = pool_strings(bytes(b ^ 0xda for b in mao[offset:]), "sts", 4)
        require(metadata == {4: "./../dat/sts.mao"}, "unexpected STS.MAO text")
        defs, speakers = definitions(read("USRDIR/STS_DEF.TOB"))
        docs = {"definitions": defs, "global": global_text(read("USRDIR/DATA.DAT")),
                "param": disc_title(read("PARAM.SFO"))}
        files = sts.files(read("USRDIR/STS.DAT"))
        require(len(files) == 15, "unexpected STS file count")
        for eid, (name, tob) in enumerate(files, 1):
            docs[name.removesuffix(".tob")] = scenario(eid, name, tob, speakers)
    return docs


def verify(expected, actual, name):
    require(isinstance(actual, list) and len(actual) == len(expected), f"{name}: wrong row count")
    for src, row in zip(expected, actual):
        for field in src.keys() - {TARGET, "status", "notes"}:
            require(row.get(field) == src[field], f"{name}: {src['id']} changed {field}")
        require(isinstance(row.get(TARGET), str), f"{name}: {src['id']} missing translation field")


def process(docs, directory, *, dump=False):
    ids = set()
    counts = Counter()
    if dump:
        directory.mkdir(parents=True, exist_ok=True)
    for name, rows in docs.items():
        for row in rows:
            require(row["id"] not in ids, f"duplicate ID {row['id']}")
            ids.add(row["id"])
            counts[row["box"]] += 1
            require(not re.search(r"\[[0-9A-F]{2}\]", row["jp"]), f"unmapped byte in {row['id']}")
        path = directory / (name + ".json")
        if dump and not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as f:
                json.dump(rows, f, ensure_ascii=False, indent=1)
                f.write("\n")
        verify(rows, json.loads(path.read_text(encoding="utf-8-sig")), name)
    print(f"{len(ids):,} unique IDs in {len(docs)} files. Coverage and byte roundtrips passed.")
    print(", ".join(f"{box}={count}" for box, count in sorted(counts.items())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dump", action="store_true", help="create only missing JSON files, then check")
    mode.add_argument("--check", action="store_true", help="verify committed source fields against the dump")
    args = parser.parse_args()
    original, = check_rom.check()
    catalog = from_disc(original)
    catalog["eboot"] = executable(elf())
    process(catalog, SCRIPT, dump=args.dump)
