"""Build KanoYan from the checked Japanese ISO. --identity verifies a temporary no-edit build."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import archives
import check_rom
import iso9660
import sts


BUILD = Path(__file__).resolve().parents[1] / "build"
DATA = "/PSP_GAME/USRDIR/DATA.DAT"
STORY = "/PSP_GAME/USRDIR/STS.DAT"


def rebuild(source, output, *, story_edit=None, data_edit=None, file_edits=None, log=None):
    """Read directly from the disc. Only explicitly requested files may change."""
    files = {}
    with source.open("rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            disc.seek(lba * 2048)
            files[path] = disc.read(size)
    files[STORY] = sts.rebuild(files[STORY], story_edit)
    files[DATA] = archives.rebuild(files[DATA], data_edit)
    for path, edit in (file_edits or {}).items():
        files[path] = edit(files[path])
    iso9660.patch(source, output, files, log)


def verify(source, output):
    """Compare every byte, including the last sector, and report the first mismatch."""
    sha1 = hashlib.sha1()
    with source.open("rb") as base, output.open("rb") as built:
        while True:
            offset = base.tell()
            a, b = base.read(1 << 20), built.read(1 << 20)
            if a != b:
                pos = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                raise ValueError(f"identity build differs from source at ISO offset {offset + pos:#x}")
            if not a:
                return sha1.hexdigest()
            sha1.update(b)


def english(source, output, log=None):
    """The translated disc: script/ rows plus the redrawn pictures."""
    import extract
    import gfx
    import insert

    docs = extract.from_disc(source)
    docs["eboot"] = extract.executable(extract.elf())
    extract.process(docs, extract.SCRIPT)  # checks script/ still matches the disc
    docs = {name: json.loads((extract.SCRIPT / f"{name}.json").read_text(encoding="utf-8-sig")) for name in docs}
    insert.write(source, output, docs, gfx, log)


def build(*, identity=False):
    source, = check_rom.check()
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD) as tmp:
        output = Path(tmp) / "kanoyan_en.iso"
        if identity:
            rebuild(source, output)
            digest = verify(source, output)
            print(f"Byte-identical to source ({output.stat().st_size:,} bytes, SHA-1 {digest})")
        else:
            english(source, output)
            digest = hashlib.sha1(output.read_bytes()).hexdigest()
            destination = output.replace(BUILD / output.name)
            print(f"Built {destination} ({destination.stat().st_size:,} bytes, SHA-1 {digest})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="check the rebuild without replacing the playable ISO")
    build(identity=parser.parse_args().identity)
