"""IMY encoder round trip (synthetic data, no dump needed)."""
import random
import struct

import imy


def test_imy_encode_round_trip():
    random.seed(1)
    for bpp, flags, stride, height, colors in ((8, 0xA4, 64, 32, 256), (32, 0xA6, 128, 16, 0), (8, 0xA4, 24, 10, 256)):
        pixels = bytearray()
        while len(pixels) < stride * height:  # noise and flat runs, so both literals and copies are used
            pixels += bytes([random.randrange(3)]) * 40 if random.random() < 0.5 else random.randbytes(40)
        pixels = bytes(pixels[:stride * height])
        palette = random.randbytes(colors * 4)
        dsize = 32 + colors * 4 + stride * height
        head = (b"IMY\0" + struct.pack("<IHBBHH", dsize, stride, flags, bpp, height, colors)).ljust(32, b"\0")
        block = imy.encode(head, palette, pixels)
        _, _, _, _, pal, out = imy.decode(block)
        assert pal == palette
        swizzled = stride % 16 == 0 and height % 8 == 0
        assert (imy.unswizzle(out, stride) if swizzled else out) == pixels
