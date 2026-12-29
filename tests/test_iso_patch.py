"""iso9660.patch on a tiny made-up image: a big file grows in place and the small one behind it moves."""
import struct

import iso9660


def record(name, lba, size):
    rec = bytearray(33 + len(name) + (len(name) + 1) % 2)
    rec[0] = len(rec)
    rec[2:10], rec[10:18] = iso9660.both(lba), iso9660.both(size)
    rec[32] = len(name)
    rec[33:33 + len(name)] = name
    return bytes(rec)


def test_grown_file_stays_and_neighbour_moves(tmp_path):
    image = bytearray(23 * 2048)
    pvd = bytearray(2048)
    pvd[1:6] = b"CD001"
    root = bytearray(record(b"\0", 17, 2048))
    pvd[156:156 + len(root)] = root
    image[16 * 2048:17 * 2048] = pvd
    records = record(b"BIG", 18, 4 * 2048) + record(b"SMALL", 22, 10)
    image[17 * 2048:17 * 2048 + len(records)] = records
    image[22 * 2048:22 * 2048 + 10] = b"neighbour!"
    source, out = tmp_path / "in.iso", tmp_path / "out.iso"
    source.write_bytes(image)
    big = bytes([7]) * (5 * 2048)

    for small in (None, bytes([9]) * 3000):  # the evicted neighbour may be replaced, and grow, as well
        iso9660.patch(source, out, {"/BIG": big} | ({"/SMALL": small} if small else {}))

        with out.open("rb") as f:
            files = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}
            for path, data in (("/BIG", big), ("/SMALL", small or b"neighbour!")):
                f.seek(files[path][0] * 2048)
                assert f.read(files[path][1]) == data
        assert files["/BIG"][0] == 18 and files["/SMALL"][0] == 23
