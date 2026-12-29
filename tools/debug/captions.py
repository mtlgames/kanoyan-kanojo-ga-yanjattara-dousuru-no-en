"""Show every scene title in the game's Load screen: one copy of a game-written story save per title.

    python -X utf8 tools/debug/captions.py --rom build/kanoyan_en.iso --out work/qa/cover/captions \
        --base work/qa/cover/flow/save/memstick/PSP/SAVEDATA/NPJH00125GMSV001

The game writes the title into PARAM.SFO and the PSP firmware draws it, so the copies differ only there (and in a
six-digit play time, the widest). Writes s<n>.png and log.txt for textcover.py.
"""
import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402
import strings  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def set_param(sfo, key, text):
    """Replace one text value of a PARAM.SFO in place."""
    keys, data, count = struct.unpack_from("<III", sfo, 8)
    for at in range(20, 20 + 16 * count, 16):
        name, _, _, room, value = struct.unpack_from("<HHIII", sfo, at)
        if sfo[keys + name:sfo.index(b"\0", keys + name)] == key:
            raw = text.encode("utf8") + b"\0"
            if len(raw) > room:
                raise ValueError(f"{key} takes {len(raw)} of {room} bytes")
            struct.pack_into("<I", sfo, at + 4, len(raw))
            sfo[data + value:data + value + room] = raw.ljust(room, b"\0")
            return
    raise ValueError(f"no {key} in PARAM.SFO")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    a = parser.parse_args()
    titles = [r for r in json.loads((ROOT / "script/definitions.json").read_text(encoding="utf8"))
              if r["box"] == "scene" and r["en"]]
    saves = a.out / "saves"
    shutil.rmtree(a.out, ignore_errors=True)
    for number, row in enumerate(titles, 1):
        copy = saves / f"NPJH00125GMSV{number:03d}"
        shutil.copytree(a.base, copy)
        sfo = bytearray((copy / "PARAM.SFO").read_bytes())
        set_param(sfo, b"SAVEDATA_DIRECTORY", copy.name)
        set_param(sfo, b"SAVEDATA_DETAIL", f"Play Data\n{row['en']}\nPlay Time 999:59")
        (copy / "PARAM.SFO").write_bytes(sfo)
    index = kanoyan.load_sts_index()
    run = kanoyan.start_run(a.rom, a.out, sav=saves)
    try:
        base = kanoyan.find_module_base(run.ws)
        kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
        kanoyan.enter_story_and_warp(run, base, *kanoyan.resolve_target("r1_t1_01.tob:佐倉学校でﾉ生活ぶﾘ", index))
        kanoyan.play_route(run, "240 -; 6 triangle; 105 -; 6 right; 40 -; 6 circle; 240 -")
        for number in range(len(titles)):
            run.shot(f"s{number:03d}.png")
            kanoyan.play_route(run, "6 down; 40 -")
    finally:
        run.close()
    (a.out / "log.txt").write_text("".join(f"TEXT {strings.number(r['id']):08x}\n" for r in titles),
                                   encoding="utf8", newline="\n")
    print(f"{len(titles)} scene titles -> {a.out}")


if __name__ == "__main__":
    main()
