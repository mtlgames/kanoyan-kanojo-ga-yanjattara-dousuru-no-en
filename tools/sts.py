"""STS.DAT story script (docs/re/text.md). Run to dump: python -X utf8 tools/sts.py [file.tob]"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STS = ROOT / "work/disc/PSP_GAME/USRDIR/STS.DAT"


def files(data):
    """[(name, tob bytes)]: u32 count, u32 0, then a byte+0x7F coded index of (u32 offset, name[16])."""
    n = struct.unpack_from("<I", data)[0]
    idx = bytes((b - 0x7F) & 255 for b in data[8:0x14 + 20 * n])
    ents = [(struct.unpack_from("<I", idx, 12 + 20 * i)[0], idx[16 + 20 * i:32 + 20 * i].split(b"\0")[0].decode())
            for i in range(n)]
    ends = [o for o, _ in ents[1:]] + [len(data)]
    return [(name, data[o:e]) for (o, name), e in zip(ents, ends)]


def parse(tob):
    """(ops [(code offset, opcode, args)], string pool decoded)."""
    start, end = struct.unpack_from("<I", tob, 16)[0], struct.unpack_from("<I", tob, 28)[0]
    pool = bytes(b ^ 0xDA for b in tob[start:end])
    q, ops = struct.unpack_from("<I", tob, 20)[0], []
    while q < start and tob[q] == 0:
        q += 2
    while q < start and tob[q]:
        w, op = tob[q], tob[q + 1]
        ops.append((q, op, tob[q + 2:q + 2 * w]))
        q += 2 * w
    assert not any(tob[q:start]), "bytecode not fully parsed"
    return ops, pool


def with_pool(tob, pool):
    """Write a decoded, word-aligned pool. The caller updates any moved references in the code."""
    if not 4 <= len(pool) <= 0x40000 or len(pool) % 4:
        raise ValueError("invalid TOB pool size")
    start = struct.unpack_from("<I", tob, 16)[0]
    end = struct.unpack_from("<I", tob, 28)[0]
    out = bytearray(tob[:start])
    # Word 1 is a logical size, smaller than the physical file (preserve the full trailer).
    logical = struct.unpack_from("<I", tob, 4)[0]
    struct.pack_into("<I", out, 4, logical + start + len(pool) - end)
    struct.pack_into("<I", out, 28, start + len(pool))
    plain = struct.pack("<I", len(pool)) + pool[4:]
    out.extend(b ^ 0xDA for b in plain)
    out.extend(tob[end:])
    return bytes(out)


def rebuild(data, edit=None):
    """Re-encode all pools and the index in entry-ID order. edit(name, tob, pool) returns (tob, pool)."""
    entries = files(data)
    out = bytearray(struct.pack("<II", len(entries), 0))
    index = bytearray(12 + 20 * len(entries))
    out.extend(index)
    for i, (name, tob) in enumerate(entries):
        _, pool = parse(tob)
        if edit is not None:
            tob, pool = edit(name, tob, pool)
        struct.pack_into("<I16s", index, 12 + 20 * i, len(out), name.encode("ascii"))
        out.extend(with_pool(tob, pool))
    out[8:8 + len(index)] = bytes((b + 0x7F) & 255 for b in index)
    return bytes(out)


def string(pool, args):
    """The string a 2-byte argument points at (word offset into the pool)."""
    o = struct.unpack("<H", args)[0] * 4
    return pool[o:pool.index(b"\0", o)].decode("cp932", "replace")


if __name__ == "__main__":
    for name, tob in files(STS.read_bytes()):
        ops, pool = parse(tob)
        if len(sys.argv) > 1 and name != sys.argv[1]:
            continue
        print(f"== {name}: {len(ops)} ops, pool {len(pool)}")
        for q, op, a in ops if len(sys.argv) > 1 else []:
            text = repr(string(pool, a)) if op == 0x3E else a.hex()
            print(f"{q:05x} {op:02x} {text}")
