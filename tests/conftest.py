"""Read fixtures from the original ISO so a stale work/disc cannot affect the tests."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import iso9660  # noqa: E402


@pytest.fixture(scope="session")
def disc_file():
    iso = ROOT / "rom/KanoYan Kanojo ga Yanjattara Dousuru no.iso"
    with iso.open("rb") as disc:
        files = {path: (lba, size) for path, lba, size, _ in iso9660.listing(disc)}

    def read(name):
        lba, size = files["/PSP_GAME/USRDIR/" + name]
        with iso.open("rb") as disc:
            disc.seek(2048 * lba)
            return disc.read(size)

    return read


@pytest.fixture(scope="session")
def story_file(disc_file, tmp_path_factory):
    path = tmp_path_factory.mktemp("disc") / "STS.DAT"
    path.write_bytes(disc_file("STS.DAT"))
    return path
