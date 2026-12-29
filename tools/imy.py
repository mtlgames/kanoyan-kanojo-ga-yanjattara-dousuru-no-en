"""Nippon Ichi IMY pictures inside .MPB files (docs/re/graphics.md): decode and encode.

Usage: python -X utf8 tools/imy.py OUTDIR FILE...   (one PNG per IMY block)
Algorithm after github.com/ProgSys/pg_disatools (PG_IMY.cpp) and devinacker/nisview.
"""
import struct
import sys
from pathlib import Path


def tile_height(mpb):
    """Rows per tile in an .MPB header. The game decodes each tile into its own buffer."""
    return struct.unpack_from("<H", mpb, 0x16)[0]


def decode(buf, tile=0):
    """(width px, height, bpp, flags, palette RGBA bytes, pixel bytes) of the IMY block at buf[0].
    With `tile` rows, fail like the game does on an operation that runs into or copies from another tile."""
    assert buf[:4] == b"IMY\0", "not IMY"
    dsize, stride, flags, bpp, height, colors = struct.unpack_from("<IHBBHH", buf, 4)
    pal = buf[32:32 + colors * 4]
    p, end = 32 + colors * 4, stride * height
    assert dsize == p + end, "size mismatch"
    if flags & 1:
        pix = buf[p:p + end]
    else:
        e = 4 if flags & 2 else 2
        n = struct.unpack_from("<H", buf, p)[0]
        p += 2
        if not n:
            n = struct.unpack_from("<I", buf, p)[0]
            p += 4
        info, data = buf[p:p + n], buf[p + n:]
        out, cur = bytearray(), 0
        delta = (e, stride, stride + e, stride - e)
        size = tile * stride or end
        for b in info:
            if len(out) >= end:
                break
            first, last = len(out), len(out) + (1 if 0x0F < b <= 0xBF else (b & 0x0F) + 1) * e - 1
            source = first - delta[(b >> 4) & 3] if b > 0xBF else first
            assert not tile or source // size == last // size, "operation crosses a tile"
            if b <= 0x0F:
                n = (b + 1) * e
                out += data[cur:cur + n]
                cur += n
            elif b <= 0xBF:
                s = cur - e * (b - 0x0F)
                out += data[s:s + e]
            else:
                d = delta[(b >> 4) & 3]
                for _ in range((b & 0x0F) + 1):
                    s = len(out) - d
                    out += out[s:s + e]
        assert len(out) >= end, "short output"
        pix = bytes(out[:end])
    return stride * 8 // bpp, height, bpp, flags, pal, pix


def blocks(data):
    """Offsets of every IMY block in data."""
    o = data.find(b"IMY\0")
    while o >= 0:
        yield o
        o = data.find(b"IMY\0", o + 4)


def unswizzle(pix, stride):
    """PSP texture order (16-byte x 8-row blocks) to linear rows."""
    out = bytearray(len(pix))
    i = 0
    for by in range(0, len(pix) // stride, 8):
        for bx in range(0, stride, 16):
            for y in range(by, by + 8):
                out[y * stride + bx:y * stride + bx + 16] = pix[i:i + 16]
                i += 16
    return bytes(out)


def swizzle(pix, stride):
    """Inverse of unswizzle."""
    out = bytearray()
    for by in range(0, len(pix) // stride, 8):
        for bx in range(0, stride, 16):
            for y in range(by, by + 8):
                out += pix[y * stride + bx:y * stride + bx + 16]
    return bytes(out)


def encode(block, palette, linear, tile=0):
    """The IMY block at block[0:] with a new palette (RGBA bytes, same colour count) and linear pixel bytes.
    No operation crosses a multiple of `tile` rows (tile_height)."""
    stride, flags, _, height, colors = struct.unpack_from("<HBBHH", block, 8)
    assert not flags & 1 and len(palette) == 4 * colors and len(linear) == stride * height
    pix = swizzle(linear, stride) if stride % 16 == 0 and height % 8 == 0 else linear
    e = 4 if flags & 2 else 2
    deltas = (e, stride, stride + e, stride - e)
    info, data, i, literal = bytearray(), bytearray(), 0, 0

    def flush():
        nonlocal literal
        if literal:
            info.append(literal - 1)
            data.extend(pix[i - literal * e:i])
            literal = 0

    seen = {}  # unit -> where it last went into data, for the 0x10..0xBF "that unit again" ops
    size = tile * stride or len(pix)
    while i < len(pix):
        best, op = 0, 0
        top = i // size * size
        end = min(top + size, len(pix))
        if i == top:
            flush()
        for k, d in enumerate(deltas):
            run = 0
            while i - d >= top and run < 16 and i + run * e < end and pix[i + run * e:i + run * e + e] == pix[i + run * e - d:i + run * e - d + e]:
                run += 1
            if run > best:
                best, op = run, 0xC0 | k << 4 | run - 1
        if best:
            flush()
            info.append(op)
            i += best * e
        else:
            unit = pix[i:i + e]
            at = len(data) + literal * e  # data length once the pending literals are out
            back = (at - seen[unit]) // e if unit in seen else 0
            if 1 <= back <= 0xB0:
                flush()
                info.append(0x0F + back)
                i += e
            else:
                seen[unit] = at
                literal += 1
                i += e
                if literal == 16:
                    flush()
    flush()
    info += bytes(-(32 + len(palette) + 2 + len(info)) % 4)
    size = struct.pack("<H", len(info)) if len(info) < 0x10000 else struct.pack("<HI", 0, len(info))
    return block[:32] + palette + size + bytes(info) + bytes(data)


def to_image(w, h, bpp, pal, pix):
    from PIL import Image

    stride = w * bpp // 8
    if stride % 16 == 0 and h % 8 == 0:
        pix = unswizzle(pix, stride)
    if bpp == 4:
        pix = bytes(v for b in pix for v in (b & 15, b >> 4))
    if bpp in (4, 8):
        rgba = b"".join(pal[4 * i:4 * i + 4] for i in pix)
    elif bpp == 32:
        rgba = pix
    else:
        raise ValueError(f"bpp {bpp}")
    return Image.frombytes("RGBA", (w, h), rgba)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:]:
        data = Path(name).read_bytes()
        for i, o in enumerate(blocks(data)):
            try:
                w, h, bpp, flags, pal, pix = decode(data[o:])
                to_image(w, h, bpp, pal, pix).save(out / f"{Path(name).stem}_{i}.png")
                print(Path(name).name, i, hex(o), w, h, bpp, hex(flags))
            except (AssertionError, ValueError) as err:
                print(Path(name).name, i, hex(o), "FAIL", err)
