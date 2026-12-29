"""Phase 8 story tour: play every story scene in the game itself and shoot every page.

Each job boots cold, warps to its first scene and presses circle through the scenario program, so portraits, nameplates
and backgrounds are the game's own. A breakpoint on ScenaMsgWin::setLines reads the string IDs of each page from RAM.
At a scene's last page the script counter is moved to the next scene, which skips puzzles, saves and menus.

    python -X utf8 tools/debug/tour.py --rom build/kanoyan_en.iso --out work/qa/cover/story [--jobs 3] [--only r1_t1_01]

Writes per job: p<n>.png (one per page), pages.tsv and log.txt with "TEXT <source ID>" lines for textcover.py.
"""
import argparse
import base64
import hashlib
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402
import viewer  # noqa: E402
import sts  # noqa: E402

psp = kanoyan.load_psp()
import pool  # noqa: E402  (the skill's)

MAX_LINES = 2000  # per job. One job per script file: waiting for an emulator slot costs more than a long run.


def scenes(info):
    """[(label, pc_w, [source IDs])] for every scene with dialogue: straight-line subroutines ended by op 07."""
    result = []
    for q, op, args in info["ops"]:
        if op == 0x09:
            label = next(k for k, v in info["labels"].items() if v == (q - info["code_off"]) // 2)
            result.append((label, (q - info["code_off"]) // 2, []))
        elif op == 0x3E:
            result[-1][2].append(info["entry_id"] << 16 | struct.unpack("<H", args)[0])
    return [s for s in result if s[2]]


def jobs(index, only):
    """{name: (entry ID, [scenes])}, in chunks of up to MAX_LINES."""
    result = {}
    for tob in viewer.STORY_TOBS:
        stem = tob.split(".")[0]
        if only and stem not in only:
            continue
        chunk, size = [], 0
        for scene in scenes(index[tob]):
            if chunk and size + len(scene[2]) > MAX_LINES:
                result[f"{stem}_{len([k for k in result if k.startswith(stem)]):02d}"] = (index[tob]["entry_id"], chunk)
                chunk, size = [], 0
            chunk.append(scene)
            size += len(scene[2])
        result[f"{stem}_{len([k for k in result if k.startswith(stem)]):02d}"] = (index[tob]["entry_id"], chunk)
    return result


def until(run, bp, frames, keys=None):
    """Run up to `frames`, circle held for the first 6 of every 90. True when `bp` is hit."""
    start = run.frame()
    for n in range(0, 2 * (frames // 90)):
        run.press({"circle"} if keys and n % 2 == 0 else set())
        target = run.base + round((start + n // 2 * 90 + (90 if n % 2 else 6)) * psp.FRAME_US)
        while True:
            st = run.ws.call("cpu.status")
            if st["pc"] == bp:
                run.press(set())
                return True
            if st["us"] >= target - 100:
                break
            if st["stepping"]:
                run.ws.call("cpu.runUntilTime", us=target)
            run.wait_stop(target)
    return False


def live_code(run, entry):
    """RAM addresses of a TOB's bytecode, found by its first ops (labels and calls, the same in every build).
    r1_t1_02 is loaded twice."""
    _, tob = sts.files(kanoyan.sts_path().read_bytes())[entry - 1]
    start = struct.unpack_from("<I", tob, 20)[0]
    heap = 0x09900000
    head, ram = tob[start:start + 48], run.ws.mem(heap, 0x600000)
    found, at = [], ram.find(head)
    while at >= 0:
        found.append(heap + at)
        at = ram.find(head, at + 1)
    if not found:
        raise RuntimeError("bytecode not found in RAM")
    return found


def play(rom, out, entry, chunk, index, timeout, text_frames):
    source = {live: key for key, live in viewer.live_ids(index, rom).items()}
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("p*.png"):
        old.unlink()
    run = kanoyan.start_run(rom, out, timeout=timeout)
    rows = []
    try:
        base = kanoyan.find_module_base(run.ws)
        kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
        cscena = kanoyan.enter_story_and_warp(run, base, entry, chunk[0][1])
        code = live_code(run, entry)
        bp = base + kanoyan.OFF_MSGWIN_SETLINES
        run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)
        for number, (label, _, wanted) in enumerate(chunk):
            left = list(wanted)
            while left:
                if not until(run, bp, 1800, keys=bool(rows)):
                    run.shot("stuck.png")
                    raise RuntimeError(f"{label}: no page within 1800 frames, {len(left)} lines left")
                g = kanoyan.get_gprs(run.ws)
                ids = struct.unpack(f"<{g['a3']}I", run.ws.mem(g["a1"] + 4 * g["a2"], 4 * g["a3"]))
                ids = [source.get(i & 0xFFFFFF, i) for i in ids]  # the top byte is not part of the ID
                pc = kanoyan.read_u32(run.ws, cscena + kanoyan.CSCENA_PC_W)
                if ids != left[:len(ids)]:
                    raise RuntimeError(f"{label}: page {[hex(i) for i in ids]}, expected {[hex(i) for i in left[:3]]}")
                del left[:len(ids)]
                run.ws.call("cpu.breakpoint.remove", address=bp)
                run.run_to(run.frame() + text_frames)
                run.shot(f"p{len(rows):04d}.png")
                if not left and number + 1 < len(chunk):
                    # Put the engine's own jump (op 02, relative to itself) behind this one-word page break.
                    jump = struct.pack("<BBi", 3, 2, chunk[number + 1][1] - (pc + 1))
                    for start in code:
                        run.ws.call("memory.write", address=start + 2 * (pc + 1),
                                    base64=base64.b64encode(jump).decode())
                run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)
                rows.append((f"p{len(rows):04d}", label, hex(pc), ",".join(f"{i:08x}" for i in ids)))
    finally:
        with (out / "pages.tsv").open("w", encoding="utf8", newline="\n") as f:
            f.writelines("\t".join(r) + "\n" for r in rows)
        with (out / "log.txt").open("w", encoding="utf8", newline="\n") as f:
            f.writelines(f"TEXT {i}\n" for r in rows for i in r[3].split(","))
        run.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--only", help="comma-separated TOB stems or job names")
    parser.add_argument("--frames", type=int, default=60, help="frames from a page's start to its shot")
    parser.add_argument("--timeout", type=int, default=3600)
    a = parser.parse_args(argv)
    index = kanoyan.load_sts_index()
    only = set(a.only.split(",")) if a.only else None
    work = {k: v for k, v in jobs(index, only and {n if n + ".tob" in index else n[:-3] for n in only}).items()
            if not only or k in only or k[:-3] in only}
    key = hashlib.sha1(a.rom.read_bytes() + Path(__file__).read_bytes()).hexdigest()

    def one(name):
        began = time.time()
        try:
            play(a.rom, a.out / name, *work[name], index, a.timeout, a.frames)
        except Exception as error:
            print(f"FAIL {name}: {error}", flush=True)
            return 1
        print(f"ok {name}: {time.time() - began:.0f}s", flush=True)
        return 0

    results = pool.run_pool(list(work), one, workers=a.jobs, key=lambda n: key, marker=lambda n: a.out / n / "done")
    bad = [n for n, code in results.items() if code not in ("ok", "skipped")]
    print(f"{len(work) - len(bad)}/{len(work)} jobs ok" + (f", failed: {' '.join(bad)}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
