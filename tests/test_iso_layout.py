"""The dump is the disc the notes describe: file sizes, the EBOOT and the DATA.DAT index (docs/re/README.md)."""
import struct
from pathlib import Path

ISO = Path(__file__).resolve().parents[1] / "rom" / "KanoYan Kanojo ga Yanjattara Dousuru no.iso"
SECTOR = 2048
DATA_DAT = 55232
DATA_DAT_SIZE = 140072960


def at(sector, n):
    with open(ISO, "rb") as f:
        f.seek(sector * SECTOR)
        return f.read(n)


def test_iso_size():
    assert ISO.stat().st_size == 253886464


def test_eboot_is_encrypted_and_boot_is_blank():
    assert at(544, 4) == b"~PSP"
    assert not any(at(54336, 1823757))


def test_data_dat_index():
    magic, count = struct.unpack("<8sI", at(DATA_DAT, 12))
    assert (magic, count) == (b"PSPFS_V1", 297)
    index = at(DATA_DAT, 16 + 32 * count)
    for i in range(count):
        name, unpacked, size, offset = struct.unpack_from("<20sIII", index, 16 + 32 * i)
        assert name.rstrip(b"\0").isascii()
        assert unpacked == 0 or unpacked > size
        assert offset % SECTOR == 0 and offset + size <= DATA_DAT_SIZE
