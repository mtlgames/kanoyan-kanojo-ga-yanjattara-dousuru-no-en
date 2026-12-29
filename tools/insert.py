"""Apply validated script rows, preserving the original pools and internal labels."""
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import build
import engine
import extract


def encode(row):
    text = row["en"]
    if not text or "\0" in text:
        raise ValueError(row["id"])
    if row["box"] in ("dialogue", "choice") and "ptr" in row:
        import re
        text = re.sub(r"<(?!fs (?:75|125)>|/fs>)", "\x1c", text)
    return text.replace(r"\n", "\n").encode("utf8" if row.get("encoding") == "utf8" else "ascii") + b"\0"


def append_strings(blob, pool, rows, *, words):
    out, strings = bytearray(blob), bytearray(pool)
    fmt, unit = ("<H", 4) if words else ("<I", 1)
    for row in rows:
        if not row["en"]:
            continue
        for ptr in row["ptr"]:
            struct.pack_into(fmt, out, ptr, len(strings) // unit)
        strings.extend(encode(row))
        strings.extend(bytes(-len(strings) % unit))
    struct.pack_into("<I", strings, 0, len(strings))
    return out, strings


def definitions(blob, rows):
    start, = struct.unpack_from("<I", blob, 16)
    header, pool = append_strings(blob[:start], bytes(b ^ 0xda for b in blob[start:]), rows, words=False)
    struct.pack_into("<I", header, 4, start + len(pool))
    return bytes(header) + bytes(b ^ 0xda for b in pool)


def globals_blob(blob, rows):
    out = bytearray(b"\0")
    for row in rows:
        pos, size = row["slots"]
        out.extend(encode(row) if row["en"] else blob[pos:pos + size])
    return bytes(out)


def fixed(blob, rows, *, sfo=False):
    out = bytearray(blob)
    for row in rows:
        if not row["en"]:
            continue
        pos, size = row["slots"]
        raw = encode(row)
        if len(raw) > size:
            raise ValueError(f"{row['id']}: needs {len(raw)} bytes in {size}-byte slot")
        out[pos:pos + size] = raw.ljust(size, b"\0")
        if sfo:
            values, count = struct.unpack_from("<II", blob, 12)
            entry, = [20 + 16*i for i in range(count)
                      if values + struct.unpack_from("<I", blob, 32 + 16*i)[0] == pos]
            struct.pack_into("<I", out, entry + 4, len(raw))
    return bytes(out)


def signed(elf):
    import pyeboot
    with TemporaryDirectory(dir=build.BUILD) as tmp:
        plain, binary, check = [Path(tmp) / name for name in ("input.elf", "EBOOT.BIN", "check.elf")]
        plain.write_bytes(elf)
        pyeboot.sign(str(plain), str(binary), "1")
        result = binary.read_bytes()
        pyeboot.decrypt(str(binary), str(check))
        if not result.startswith(b"~PSP") or check.read_bytes() != elf:
            raise ValueError("EBOOT verification failed")
        return result


def write(source, output, docs, pictures=None, log=None):
    """pictures: gfx.py, to put the English redraws in as well."""
    drawn = pictures.REDRAWS if pictures else {}

    def story(name, tob, pool):
        return append_strings(tob, pool, docs[name[:-4]], words=True)

    def data(path, blob):
        if path in ("GLOBALTEXT.DAT", "INITARC.DAT/GLOBALTEXT.DAT"):
            return globals_blob(blob, docs["global"])
        name = path.split("/")[-1]
        return pictures.replace(name, blob) if name in drawn else blob

    edits = {
        "/PSP_GAME/USRDIR/STS_DEF.TOB": lambda blob: definitions(blob, docs["definitions"]),
        "/PSP_GAME/PARAM.SFO": lambda blob: fixed(blob, docs["param"], sfo=True),
        "/PSP_GAME/SYSDIR/EBOOT.BIN": lambda _: signed(engine.english(fixed(extract.elf(), docs["eboot"]))),
    }
    for name in drawn:
        if name.startswith("PSP_GAME/"):
            edits["/" + name] = lambda blob, name=name: pictures.replace(name, blob)
    build.rebuild(source, output, story_edit=story, data_edit=data, file_edits=edits, log=log)
