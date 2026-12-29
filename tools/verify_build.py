"""verify_build.py: build/kanoyan_en.iso changed only what it may, and every translated line and picture is in it.

    python -X utf8 tools/verify_build.py"""
import json

import archives
import build
import check_rom
import engine
import extract
import gfx
import insert
import iso9660
import sts

ALLOWED = {"/PSP_GAME/USRDIR/DATA.DAT", "/PSP_GAME/USRDIR/STS.DAT", "/PSP_GAME/USRDIR/STS_DEF.TOB",
           "/PSP_GAME/PARAM.SFO", "/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PIC1.PNG", "/PSP_GAME/ICON0.PNG"}
GLOBAL = ("GLOBALTEXT.DAT", "INITARC.DAT/GLOBALTEXT.DAT")


def read(iso):
    files = {}
    with iso.open("rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            disc.seek(lba * 2048)
            files[path] = disc.read(size)
    return files


def leaves(data):
    out = {}
    archives.rebuild(data, lambda path, blob: out.setdefault(path, blob))
    return out


def present(rows, pool, where):
    for row in rows:
        if row["en"]:
            extract.require(insert.encode(row) in pool, f"{row['id']}: English missing from {where}")


def main():
    source, = check_rom.check()
    old, new = read(source), read(build.BUILD / "kanoyan_en.iso")
    extract.require(old.keys() == new.keys(), "file list changed")
    for path in old:
        extract.require(path in ALLOWED or old[path] == new[path], f"{path}: changed")
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8-sig")) for p in extract.SCRIPT.glob("*.json")}

    before, after = (leaves(f["/PSP_GAME/USRDIR/DATA.DAT"]) for f in (old, new))
    extract.require(before.keys() == after.keys(), "DATA.DAT member list changed")
    for path, blob in after.items():
        name = path.split("/")[-1]
        if path in GLOBAL:
            present(docs["global"], blob, path)
        elif name in gfx.REDRAWS:
            extract.require(blob == gfx.replace(name, before[path]), f"{path}: not the English redraw")
        else:
            extract.require(blob == before[path], f"DATA.DAT/{path}: changed")
    for name in ("PSP_GAME/PIC1.PNG", "PSP_GAME/ICON0.PNG"):
        extract.require(new["/" + name] == gfx.replace(name, old["/" + name]), f"{name}: not the English redraw")

    for name, tob in sts.files(new["/PSP_GAME/USRDIR/STS.DAT"]):
        present(docs[name[:-4]], sts.parse(tob)[1], name)
    tob = new["/PSP_GAME/USRDIR/STS_DEF.TOB"]
    start = int.from_bytes(tob[16:20], "little")
    present(docs["definitions"], bytes(b ^ 0xDA for b in tob[start:]), "STS_DEF.TOB")
    present(docs["param"], new["/PSP_GAME/PARAM.SFO"], "PARAM.SFO")
    eboot = insert.signed(engine.english(insert.fixed(extract.ELF.read_bytes(), docs["eboot"])))
    extract.require(new["/PSP_GAME/SYSDIR/EBOOT.BIN"] == eboot, "EBOOT.BIN is not the English executable")
    shown = sum(bool(r["en"]) for rows in docs.values() for r in rows)
    print(f"{len(old)} disc files checked; {shown:,} lines and {len(gfx.REDRAWS)} pictures are in the build")


if __name__ == "__main__":
    main()
