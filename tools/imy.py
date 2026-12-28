"""Nippon Ichi IMY pictures inside .MPB files (docs/re/graphics.md). Decode only so far.

Usage: python -X utf8 tools/imy.py OUTDIR FILE...   (one PNG per IMY block)
Algorithm after github.com/ProgSys/pg_disatools (PG_IMY.cpp) and devinacker/nisview.
"""
import struct
import sys
from pathlib import Path


def decode(buf):
    """(width px, height, bpp, flags, palette RGBA bytes, pixel bytes) of the IMY block at buf[0]."""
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
        for b in info:
            if len(out) >= end:
                break
            if b <= 0x0F:
                size = (b + 1) * e
                out += data[cur:cur + size]
                cur += size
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
