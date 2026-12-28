"""The phase 1 findings in docs/re/ hold on the dump: story script, packed files, pictures."""
import gzip
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import imy  # noqa: E402
import sts  # noqa: E402

DISC = ROOT / "work/disc/PSP_GAME"


def data_dat():
    d = (DISC / "USRDIR/DATA.DAT").read_bytes()
    for i in range(struct.unpack_from("<I", d, 8)[0]):
        name, unpacked, size, offset = struct.unpack_from("<20sIII", d, 16 + 32 * i)
        blob = d[offset:offset + size]
        if unpacked:
            assert struct.unpack_from("<III", blob) == (1, 0x80000, 12)
            blob = gzip.decompress(blob[12:])
            assert len(blob) == unpacked
        yield name.rstrip(b"\0").decode(), blob


def test_script_parses_and_text_ops_point_at_strings():
    texts = 0
    for _, tob in sts.files((DISC / "USRDIR/STS.DAT").read_bytes()):
        ops, pool = sts.parse(tob)
        for _, op, args in ops:
            if op == 0x3E:
                o = struct.unpack("<H", args)[0] * 4
                assert 4 <= o < len(pool)
                sts.string(pool, args)
                texts += 1
    assert texts == 5971


def test_pictures_decode():
    count = 0
    for name, blob in data_dat():
        if name.endswith(".MPB"):
            for o in imy.blocks(blob):
                imy.decode(blob[o:])
                count += 1
    assert count > 150
