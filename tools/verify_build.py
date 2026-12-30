"""verify_build.py: build/kanoyan_en.iso changed only what it may, and the game reads every translated line.

    python -X utf8 tools/verify_build.py [--fresh]

It plans a second build in a temporary folder and logs every ISO write. The checked ISO must differ from the
original in those writes only. --fresh checks that temporary ISO instead of build/ (tools/check.py)."""
import argparse
import json
import mmap
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import archives
import build
import check_rom
import engine
import extract
import gfx
import insert
import iso9660
import jp_scan
import layout
import romdiff
import sts

ALLOWED = {"/PSP_GAME/USRDIR/DATA.DAT", "/PSP_GAME/USRDIR/STS.DAT", "/PSP_GAME/USRDIR/STS_DEF.TOB",
           "/PSP_GAME/PARAM.SFO", "/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PIC1.PNG", "/PSP_GAME/ICON0.PNG"}
GLOBAL = ("GLOBALTEXT.DAT", "INITARC.DAT/GLOBALTEXT.DAT")


def listing(path):
    with path.open("rb") as disc:
        return {name: (lba, size, record) for name, lba, size, record in iso9660.listing(disc)}


def read(iso):
    files = {}
    with iso.open("rb") as disc:
        for path, (lba, size, _) in listing(iso).items():
            disc.seek(lba * 2048)
            files[path] = disc.read(size)
    return files


def leaves(data):
    out = {}
    archives.rebuild(data, lambda path, blob: out.setdefault(path, blob))
    return out


def permitted(source, built):
    """Where a build may write, derived from the two directories alone: (start, end) ranges."""
    old, new = listing(source), listing(built)
    extract.require(old.keys() == new.keys(), "file list changed")
    volume = 16 * 2048 + 80
    ranges = [(volume, volume + 8), (source.stat().st_size, built.stat().st_size)]  # volume size, relocations
    for path, (lba, size, record) in old.items():
        new_lba, new_size, new_record = new[path]
        extract.require(record == new_record, f"{path}: directory record moved")
        if path in ALLOWED:  # its payload, which may also grow where it is
            end = max(size, new_size if new_lba == lba else 0)
            ranges.append((lba * 2048, (lba + -(-end // 2048)) * 2048))
        if path in ALLOWED or (lba, size) != (new_lba, new_size):
            ranges.append((record + 2, record + 18))  # extent and length
    return ranges


def check_writes(source, built, log):
    """Every changed byte is a planned write, and every planned write is in a permitted range."""
    ranges = permitted(source, built)
    with source.open("rb") as a, built.open("rb") as b, \
            mmap.mmap(a.fileno(), 0, access=mmap.ACCESS_READ) as old, \
            mmap.mmap(b.fileno(), 0, access=mmap.ACCESS_READ) as new:
        writes = []
        for offset, data in log:
            end = offset + len(data)
            if old[offset:end] == data:  # the builder rewrites unchanged files too
                continue
            extract.require(any(lo <= offset and end <= hi for lo, hi in ranges),
                            f"write at {offset:#x}-{end:#x} is outside the permitted ranges")
            before = old[offset:end]
            writes.append((offset, before + b"\xff" * (len(data) - len(before)), data, f"write at {offset:#x}"))
        errors, _ = romdiff.check(old, new, [], writes)
    extract.require(not errors, "\n".join(errors))


def string_at(pool, pos):
    return pool[pos:pool.index(0, pos) + 1]


def pointers(rows, old, new, old_pool, new_pool, fmt, unit):
    """Follow every pointer of every row in the built table. Returns the number of translated rows."""
    masked = bytearray(new[:len(old)])
    for row in rows:
        for ptr in row["ptr"]:
            before = string_at(old_pool, struct.unpack_from(fmt, old, ptr)[0] * unit)
            after = string_at(new_pool, struct.unpack_from(fmt, new, ptr)[0] * unit)
            want = insert.encode(row) if row["en"] else before
            extract.require(after == want, f"{row['id']}: the pointer at {ptr:#x} reads the wrong string")
            masked[ptr:ptr + struct.calcsize(fmt)] = old[ptr:ptr + struct.calcsize(fmt)]
    extract.require(masked == old, f"{rows[0]['id'] if rows else '?'}: code changed outside its text pointers")
    # Symbols, file names and labels still point into the original part of the pool.
    extract.require(new_pool[4:len(old_pool)] == old_pool[4:], "original strings changed")
    return sum(bool(row["en"]) for row in rows)


def story(old, new, docs):
    before, after = sts.files(old), sts.files(new)
    extract.require([n for n, _ in before] == [n for n, _ in after], "STS.DAT member list changed")
    count = 0
    for (name, a), (_, b) in zip(before, after):
        start, end = (struct.unpack_from("<I", a, at)[0] for at in (16, 28))
        new_start, new_end = (struct.unpack_from("<I", b, at)[0] for at in (16, 28))
        extract.require(new_start == start and b[new_end:] == a[end:], f"{name}: code size or label table changed")
        code = bytearray(b[:start])
        code[4:8], code[28:32] = a[4:8], a[28:32]  # pool sizes in the header
        count += pointers(docs[name[:-4]], a[:start], code, sts.parse(a)[1], sts.parse(b)[1], "<H", 4)
    return count


def definitions(old, new, rows):
    start, = struct.unpack_from("<I", old, 16)
    extract.require(struct.unpack_from("<I", new, 16)[0] == start, "STS_DEF.TOB code size changed")
    code = bytearray(new[:start])
    code[4:8] = old[4:8]
    pools = [bytes(x ^ 0xDA for x in blob[start:]) for blob in (old, new)]
    return pointers(rows, old[:start], code, *pools, "<I", 1)


def global_text(old, new, rows):
    a, b = old.split(b"\0"), new.split(b"\0")
    extract.require(len(a) == len(b), "GLOBALTEXT slot count changed")
    for row in rows:
        if row["en"]:
            a[row["index"]] = insert.encode(row)[:-1]
    for index, (want, got) in enumerate(zip(a, b)):
        extract.require(want == got, f"GLOBALTEXT slot {index}: wrong string")
    return sum(bool(row["en"]) for row in rows)


def verify(source, target, docs):
    old, new = read(source), read(target)
    extract.require(old.keys() == new.keys(), "file list changed")
    for path in old:
        extract.require(path in ALLOWED or old[path] == new[path], f"{path}: changed")

    before, after = (leaves(f["/PSP_GAME/USRDIR/DATA.DAT"]) for f in (old, new))
    extract.require(before.keys() == after.keys(), "DATA.DAT member list changed")
    extract.require(set(GLOBAL) <= after.keys(), "GLOBALTEXT copy missing")
    for path, blob in after.items():
        name = path.split("/")[-1]
        if path in GLOBAL:
            translated = global_text(before[path], blob, docs["global"])
        elif name in gfx.REDRAWS:
            extract.require(blob == gfx.replace(name, before[path]), f"{path}: not the English redraw")
        else:
            extract.require(blob == before[path], f"DATA.DAT/{path}: changed")
    for name in ("PSP_GAME/PIC1.PNG", "PSP_GAME/ICON0.PNG"):
        extract.require(new["/" + name] == gfx.replace(name, old["/" + name]), f"{name}: not the English redraw")

    path = "/PSP_GAME/USRDIR/STS.DAT"
    translated += story(old[path], new[path], docs)
    path = "/PSP_GAME/USRDIR/STS_DEF.TOB"
    translated += definitions(old[path], new[path], docs["definitions"])

    path = "/PSP_GAME/PARAM.SFO"
    title, = docs["param"]
    if title["en"]:
        extract.require(extract.disc_title(new[path])[0]["jp"] == title["en"], "PARAM.SFO: wrong title")
        translated += 1
    extract.require(new[path] == insert.fixed(old[path], docs["param"], sfo=True), "PARAM.SFO: other bytes changed")

    plain = engine.english(insert.fixed(extract.elf(), docs["eboot"]))
    extract.require(new["/PSP_GAME/SYSDIR/EBOOT.BIN"] == insert.signed(plain),"EBOOT.BIN is not the English executable")
    translated += sum(bool(r["en"]) for r in docs["eboot"])

    total = sum(bool(r["en"]) for rows in docs.values() for r in rows)
    extract.require(translated == total, f"verified {translated} of {total} translated rows")
    left = jp_scan.check([*jp_scan.story(new["/PSP_GAME/USRDIR/STS.DAT"]),
                          *jp_scan.definitions(new["/PSP_GAME/USRDIR/STS_DEF.TOB"]),
                          *(hit for path in GLOBAL for hit in jp_scan.global_text(after[path])),
                          *jp_scan.executable(plain)])
    print(f"{len(old)} disc files checked; {total:,} lines verified at their pointers or slots, "
          f"{len(gfx.REDRAWS)} pictures are in the build; {left} Japanese strings left, all reviewed exceptions")


def main(fresh=False):
    source, = check_rom.check()
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8-sig")) for p in extract.SCRIPT.glob("*.json")}
    build.BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build.BUILD) as tmp:
        planned, log = Path(tmp) / "kanoyan_en.iso", []
        build.english(source, planned, log)
        target = planned if fresh else build.BUILD / planned.name
        check_writes(source, target, log)
        verify(source, target, docs)
        text = Path(tmp) / "text.tsv"
        layout.export(docs, source, text)  # widths and the combined save title, on the final rows
        layout.gate(text)


def check_debug_off():
    """Confirm build/kanoyan_en.iso ships the signed English EBOOT with no debug hooks compiled in."""
    source, = check_rom.check()
    target = build.BUILD / "kanoyan_en.iso"
    extract.require(target.exists(), f"{target} not found")
    docs = json.loads((extract.SCRIPT / "eboot.json").read_text(encoding="utf-8-sig"))
    eboot = read(target)["/PSP_GAME/SYSDIR/EBOOT.BIN"]
    extract.require(eboot.startswith(b"~PSP"), "EBOOT.BIN is not signed (~PSP)")
    plain = engine.english(insert.fixed(extract.elf(), docs))
    extract.require(eboot == insert.signed(plain), "EBOOT.BIN does not match the release English executable")
    print("debug_off ok: signed release EBOOT.BIN matches engine.english() with no debug hooks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="check a temporary build, not build/kanoyan_en.iso")
    parser.add_argument("--debug-off", action="store_true", help="verify EBOOT.BIN is the signed release binary")
    args = parser.parse_args()
    if args.debug_off:
        check_debug_off()
    else:
        main(args.fresh)
