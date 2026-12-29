"""Japanese left in the built game. It reads what the built pointers reach, not the translation catalog's choices,
so a line wrongly excluded from translation shows up. Every hit needs its own row in docs/jp_exceptions.tsv.

Not scanned: internal identifiers (story file names and labels, opcodes 01/09/31; STS_DEF fields marked None in
extract.DEFS) and the unreachable original strings the pools keep."""
import re
import struct

import extract
import sts

EXCEPTIONS = extract.ROOT / "docs/jp_exceptions.tsv"
KANA = "\u3041-\u30ff\u4e00-\u9fff\uff66-\uff9f"  # \uff66-\uff9f: compact (half-width) kana
ANY = re.compile(f"[{KANA}\u3000-\u303f\uff01-\uff5e]")
TWO = re.compile(f"[{KANA}]{{2}}")  # binary data decodes to lone kana, so outside the literals ask for two
# In the literal area one full-size character counts; a lone compact kana there is still binary.
LITERAL = re.compile(f"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff5e]|[{KANA}]{{2}}")


def story(blob):
    for _, tob in sts.files(blob):
        ops, pool = sts.parse(tob)
        for _, op, args in ops:
            if op in extract.OPERANDS and op not in (0x01, 0x09, 0x31):
                pos = struct.unpack_from("<H", args, extract.OPERANDS[op][0])[0] * 4
                text = extract.decode(pool[pos:pool.index(0, pos)], "sts")
                if ANY.search(text):
                    yield f"sts {op:02x}", text


def definitions(blob):
    start, = struct.unpack_from("<I", blob, 16)
    pool = bytes(b ^ 0xda for b in blob[start:])
    for table, (stride, fields) in enumerate(extract.DEFS):
        count, at = struct.unpack_from("<II", blob, 28 + table * 8)
        for index in range(count):
            for offset, box in fields.items():
                pos, = struct.unpack_from("<I", blob, at + stride * index + offset)
                if box and pos:
                    text = extract.decode(pool[pos:pool.index(0, pos)], "cp932")
                    if ANY.search(text):
                        yield f"def t{table}+{offset}", text


def global_text(blob):
    for index, raw in enumerate(blob.split(b"\0")):
        text = raw.decode("cp932")
        if ANY.search(text):
            yield f"global {index}", text


def executable(elf):
    """NUL-terminated strings of the decrypted ELF's data sections (allocated, not code)."""
    table, = struct.unpack_from("<I", elf, 32)
    size, count = struct.unpack_from("<HH", elf, 46)
    for i in range(count):
        _, kind, flags, _, at, length = struct.unpack_from("<6I", elf, table + i * size)
        if kind != 1 or flags & 6 != 2:
            continue
        for match in re.compile(rb"[^\0]+").finditer(elf, at, at + length):
            want = LITERAL if 0xcef00 <= match.start() < 0xd7000 else TWO  # extract.executable's literal area
            for encoding in ("utf-8", "cp932"):
                try:
                    text = match.group().decode(encoding)
                except UnicodeDecodeError:
                    continue
                if want.search(text) and all(c.isprintable() or c in "\n\t\r\u3000" for c in text):
                    yield f"eboot {match.start():06x}", text
                    break


def check(hits):
    """Fail on a hit with no reviewed exception, and on an exception that no longer matches anything."""
    lines = EXCEPTIONS.read_text(encoding="utf-8").splitlines()
    allowed = {tuple(line.split("\t")[:2]) for line in lines if line and not line.startswith("#")}
    found = {(where, escape(text)) for where, text in hits}
    extract.require(not found - allowed, "Japanese left in the build:\n" + "\n".join(map("\t".join, sorted(found - allowed))))
    extract.require(not allowed - found, "stale exceptions:\n" + "\n".join(map("\t".join, sorted(allowed - found))))
    return len(found)


def escape(text):
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")
