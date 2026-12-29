"""KanoYan's PSPFS_V1 and nested DSARC FL archives. See docs/re/text.md."""
import gzip
import struct
from dataclasses import dataclass


PSPFS = b"PSPFS_V1"
DSARC = b"DSARC FL"
CHUNK = struct.pack("<III", 1, 0x80000, 12)


@dataclass(frozen=True)
class Entry:
    name: str
    unpacked: int
    size: int
    offset: int

    def read(self, data):
        stored = data[self.offset:self.offset + self.size]
        if not self.unpacked:
            return stored
        if not stored.startswith(CHUNK):
            raise ValueError(f"{self.name}: expected single gzip chunk")
        plain = gzip.decompress(stored[len(CHUNK):])
        if len(plain) != self.unpacked:
            raise ValueError(f"{self.name}: incorrect unpacked size")
        return plain


def entries(data):
    """Read the index in game order, which can differ from the order on disc."""
    magic, count = struct.unpack_from("<8sI", data)
    if magic not in (PSPFS, DSARC):
        raise ValueError(f"unknown archive: {magic!r}")
    for i in range(count):
        if magic == PSPFS:
            name, unpacked, size, offset = struct.unpack_from("<20sIII", data, 16 + 32 * i)
        else:
            name, size, offset = struct.unpack_from("<40sII", data, 16 + 48 * i)
            unpacked = 0
        if offset + size > len(data):
            raise ValueError(f"{name!r}: outside archive")
        yield Entry(name.rstrip(b"\0").decode("ascii"), unpacked, size, offset)


def rebuild(data, edit=None, prefix=""):
    """Visit all leaves as edit('INITARC.DAT/GLOBALTEXT.DAT', plain) -> bytes.

    Keep unchanged compressed streams and sector padding verbatim. Each original
    member occupies its own aligned slot. Append growth that exceeds that slot.
    """
    outer = data[:8] == PSPFS
    alignment = 2048 if outer else 512
    out = bytearray(data)
    for i, entry in enumerate(entries(data)):
        path = prefix + entry.name
        original = entry.read(data)
        plain = original
        if original.startswith(DSARC):
            plain = rebuild(original, edit, path + "/")
        elif edit is not None:
            plain = edit(path, original)

        stored = plain
        if entry.unpacked:
            if plain == original:
                stored = data[entry.offset:entry.offset + entry.size]
            else:
                if not 0 < len(plain) <= 0x80000:
                    raise ValueError(f"{path}: does not fit one chunk")
                stored = CHUNK + gzip.compress(plain, compresslevel=1, mtime=0)

        offset = entry.offset
        if len(stored) > entry.size + (-entry.size % alignment):
            offset = len(out)
            out.extend(bytes(len(stored) + (-len(stored) % alignment)))
        out[offset:offset + len(stored)] = stored
        name = entry.name.encode("ascii")
        if outer:
            unpacked = len(plain) if entry.unpacked else 0
            struct.pack_into("<20sIII", out, 16 + 32 * i, name, unpacked, len(stored), offset)
        else:
            struct.pack_into("<40sII", out, 16 + 48 * i, name, len(stored), offset)
    return bytes(out)
