"""System message viewer: every GLOBALTEXT message and ELF prompt in the game's own dialog, from one cold boot.

Opens the "Settings have been changed" dialog on the option screen again and again. Before each time, the pointer that
dialog reads is swapped for the next message. A %d prints whatever the register holds, here eight digits.

    python -X utf8 tools/debug/prompts.py --rom build/kanoyan_en.iso --out work/qa/cover/prompts

Writes one <id>.png per message and log.txt with "TEXT <id>" lines for textcover.py (global_01ba logs 010001ba).
"""
import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402
import strings  # noqa: E402

TABLE = 0x3F8964  # module-relative, char *[62], first entry global_0001
DIALOG = "global_05f9"
OPTIONS = "10 -; 6 down; 30 -; 6 down; 30 -; 6 down; 30 -; 6 circle; 180 -; 6 right; 30 -"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=3600)
    a = parser.parse_args(argv)
    ids = [r["id"] for r in json.loads((kanoyan.ROOT / "script/global.json").read_text(encoding="utf8"))]
    a.out.mkdir(parents=True, exist_ok=True)
    run = kanoyan.start_run(a.rom, a.out, timeout=a.timeout)
    try:
        table = kanoyan.find_module_base(run.ws) + TABLE
        kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
        kanoyan.play_route(run, OPTIONS)
        pointers = struct.unpack(f"<{len(ids)}I", run.ws.mem(table, 4 * len(ids)))
        if sorted(set(pointers)) != list(pointers):
            sys.exit("FAIL: message table not found")
        slot = table + 4 * ids.index(DIALOG)
        elf = [r["id"] for r in json.loads((kanoyan.ROOT / "script/eboot.json").read_text(encoding="utf8"))
               if r["box"] in ("stage_prompt", "save_prompt")]
        ids += elf
        pointers += tuple(table - TABLE + int(key[4:], 16) - 0xC0 for key in elf)  # their IDs are file offsets
        closed = None
        with (a.out / "log.txt").open("w", encoding="utf8", newline="\n") as log:
            for key, pointer in zip(ids, pointers):
                kanoyan.write_u32(run.ws, slot, pointer)
                before = Path(run.shot("closed.png")).read_bytes()
                if closed is not None and before != closed:
                    sys.exit(f"FAIL: dialog before {key} did not close")
                closed = before
                kanoyan.play_route(run, "6 cross; 60 -")
                if Path(run.shot(f"{key}.png")).read_bytes() == before:
                    sys.exit(f"FAIL: {key} did not open")
                print(f"TEXT {strings.number(key):08x}", file=log)
                kanoyan.play_route(run, "6 cross; 60 -")
        print(f"OK {len(ids)} messages -> {a.out}")
    finally:
        run.close()


if __name__ == "__main__":
    main()
