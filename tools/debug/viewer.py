"""String viewer for KanoYan (NPJH-00125): displays any STS.DAT string IDs in the game's own ScenaMsgWin box.

Hooks ScenaMsgWin::setLines (base + 0x66fbc), injects up to 3 packed string IDs ((entry_id << 16) | pool_word_off)
per dialogue box, rewinds CScena's PC so it loops cleanly through arbitrarily many pages without ever leaving the
dialogue box, takes a screenshot per page, and writes TEXT <hex_id> lines to <out>/log.txt for textcover.py.

Examples:
    # Quick cold-boot proof across all story files (12 strings -> 4 pages + contact sheet):
    python -X utf8 tools/debug/viewer.py --out work/qa/viewer_test --sample 12

    # Specific string IDs (entry:word_off or tob:word_off):
    python -X utf8 tools/debug/viewer.py --out work/qa/viewer_ids --ids 7:39,9:60,10:60,12:60

    # All strings in one .tob file:
    python -X utf8 tools/debug/viewer.py --out work/qa/viewer_t1_01 --tob r1_t1_01.tob --state work/states/title_menu.ppst
"""
import argparse
import json
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402
import iso9660  # noqa: E402
import sts  # noqa: E402

STORY_TOBS = [
    "r1_t1_01.tob",
    "r1_t1_02.tob",
    "r1_t1_03.tob",
    "r1_t1_04.tob",
    "r1_t1_05.tob",
    "r1_t2_01.tob",
    "common.tob",
]


DEVELOPER_SCRIPTS = "sts_deb", "sts_debASA", "sts_omake", "sts_debZONO", "sts_debIWAI"


def collect_ids(sts_idx: dict, *, ids_arg: str | None = None, tob: str | None = None,
                all_story: bool = False, sample: int = 0) -> list[int]:
    """Return list of 32-bit packed string IDs ((entry_id << 16) | word_off)."""
    if ids_arg:
        out = []
        for tok in ids_arg.split(","):
            tok = tok.strip()
            if not tok:
                continue
            lhs, _, rhs = tok.partition(":")
            eid = int(lhs, 0) if lhs.isdigit() else kanoyan.TOB_TO_ENTRY[lhs]
            wo = int(rhs, 0)
            out.append((eid << 16) | wo)
        return out
    if tob:
        info = sts_idx[tob]
        return [(info["entry_id"] << 16) | wo for wo in info["texts"]]
    if all_story:
        out = []
        for name in STORY_TOBS:
            info = sts_idx[name]
            out.extend((info["entry_id"] << 16) | wo for wo in info["texts"])
        return out
    if sample > 0:
        # Take evenly distributed strings from across all story .tob files (including dialogue in every route!)
        out = []
        pool_files = [n for n in STORY_TOBS if sts_idx[n]["texts"]]
        per = max(1, (sample + len(pool_files) - 1) // len(pool_files))
        for name in pool_files:
            info = sts_idx[name]
            ts = info["texts"]
            step = max(1, len(ts) // per)
            for wo in ts[::step][:per]:
                out.append((info["entry_id"] << 16) | wo)
        return out[:sample]
    raise ValueError("specify one of --ids, --tob, --all, or --sample")


def live_ids(sts_idx, rom):
    """Keep logs in source-ID space while injecting the built disc's pool words."""
    with rom.open("rb") as disc:
        (_, lba, size, _), = [r for r in iso9660.listing(disc) if r[0] == "/PSP_GAME/USRDIR/STS.DAT"]
        disc.seek(2048 * lba)
        files = sts.files(disc.read(size))
    mapping = {}
    for eid, (name, tob) in enumerate(files, 1):
        original = sts_idx[name]
        if original["entry_id"] != eid:
            raise ValueError(f"entry ID changed: {name}")
        for pc, opcode, args in original["ops"]:
            if opcode != 0x3e:
                continue
            if tob[pc:pc + 2] != b"\x02\x3e":
                raise ValueError(f"dialogue moved in {name} at {pc:#x}")
            key = eid << 16 | struct.unpack("<H", args)[0]
            live = eid << 16 | struct.unpack_from("<H", tob, pc + 2)[0]
            if mapping.setdefault(key, live) != live:
                raise ValueError(f"ambiguous replacement for {key:08x}")
    return mapping


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=kanoyan.DEFAULT_ROM)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--state", type=Path, help="optional title_menu.ppst to start from (default: cold boot)")
    ap.add_argument("--ids", help="comma-separated entry:word_off or tob:word_off list")
    ap.add_argument("--tob", help="show every op 0x3E string in this .tob file")
    ap.add_argument("--all", action="store_true", help="show every op 0x3E string in all story .tob files")
    ap.add_argument("--developer", action="store_true", help="show every translated line of the developer scripts")
    ap.add_argument("--sample", type=int, default=0, help="show N strings sampled across all story .tob files")
    ap.add_argument("--per-page", type=int, default=3, choices=[1, 2, 3], help="lines per box (default 3)")
    ap.add_argument("--start", type=int, default=0, help="start index into collected string list")
    ap.add_argument("--limit", type=int, default=0, help="max strings to show (0 = all)")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args(argv)

    psp = kanoyan.load_psp()
    sts_idx = kanoyan.load_sts_index()
    if a.developer:
        ids = [int(r["id"], 16) for name in DEVELOPER_SCRIPTS
               for r in json.loads((ROOT / f"script/{name}.json").read_text(encoding="utf8"))
               if r["box"] == "dialogue" and r["en"]]
    else:
        ids = collect_ids(sts_idx, ids_arg=a.ids, tob=a.tob, all_story=a.all, sample=a.sample)
    relocated = live_ids(sts_idx, a.rom)
    if a.start:
        ids = ids[a.start:]
    if a.limit:
        ids = ids[:a.limit]
    if not ids:
        sys.exit("no string IDs selected")

    pages = [ids[i:i + a.per_page] for i in range(0, len(ids), a.per_page)]
    a.out.mkdir(parents=True, exist_ok=True)
    log_path = a.out / "log.txt"

    t0 = time.time()
    run = kanoyan.start_run(a.rom, a.out, state=a.state, timeout=a.timeout)
    try:
        base = kanoyan.find_module_base(run.ws)
        if not a.state:
            kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)

        # Warp into prologue first dialogue (r1_t1_01.tob:佐倉学校でﾉ生活ぶﾘ) and capture CScena*
        eid0, pc0 = kanoyan.resolve_target("r1_t1_01.tob:佐倉学校でﾉ生活ぶﾘ", sts_idx)
        # Find the first op 0x3F after pc0: rewinding CScena->pc to it during every setLines hit
        # keeps CScena looping over the next 3-line dialogue block indefinitely.
        info0 = sts_idx["r1_t1_01.tob"]
        co0 = info0["code_off"]
        pc_loop = next((q - co0) // 2 for q, op, _ in info0["ops"] if op == 0x3F and (q - co0) // 2 > pc0)

        cscena = kanoyan.enter_story_and_warp(run, base, eid0, pc0, fast_text=True)

        # Now hook ScenaMsgWin::setLines (base + 0x66fbc) before any opcode of the warped scene runs
        bp = base + kanoyan.OFF_MSGWIN_SETLINES
        run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)

        shown = []
        shots = []

        for p_idx, batch in enumerate(pages):
            # Step in short slices so we can press/release circle WITHOUT run_to stepping over bp!
            f_start = run.frame()
            hit = False
            for step_i in range(40):
                # Press circle for 6 frames at step 0 (and retry at step 12 if a long line was still typing)
                if p_idx > 0 and step_i in (0, 12):
                    run.press({"circle"})
                elif p_idx > 0 and step_i in (1, 13):
                    run.press(set())
                slice_target = run.base + round((f_start + (step_i + 1) * 6) * psp.FRAME_US)
                while True:
                    st = run.ws.call("cpu.status")
                    if st["pc"] == bp:
                        run.press(set())
                        g = kanoyan.get_gprs(run.ws)
                        ring_buf, start_idx = g["a1"], g["a2"]
                        # Inject up to 3 packed string IDs into the game's ring buffer!
                        for i, pid in enumerate(batch):
                            kanoyan.write_u32(run.ws, ring_buf + (start_idx + i) * 4, relocated.get(pid, pid))
                        run.ws.call("cpu.setReg", name="a3", value=len(batch))
                        # Rewind CScena->pc to pc_loop (also op 0x3F) so dismissing this box runs the next 3-line block
                        kanoyan.write_u32(run.ws, cscena + kanoyan.CSCENA_PC_W, pc_loop)
                        hit = True
                        # Step past breakpoint and let the box finish typing (max speed -> ~90 frames)
                        run.ws.call("cpu.breakpoint.remove", address=bp)
                        run.run_to(run.frame() + 90)
                        run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)
                        break
                    if st["us"] >= slice_target - 100:
                        break
                    if st["stepping"]:
                        run.ws.call("cpu.runUntilTime", us=slice_target)
                    run.wait_stop(slice_target)
                if hit:
                    break

            if not hit:
                sys.exit(f"FAIL: ScenaMsgWin::setLines did not fire for page {p_idx} (ids={[hex(x) for x in batch]})")

            shot = run.shot(f"p{p_idx:04d}.png")
            if psp.blank(shot):
                sys.exit(f"FAIL: blank shot at page {p_idx} ({shot})")
            shots.append(shot)
            shown.extend(batch)

        run.ws.call("cpu.breakpoint.remove", address=bp)
        with log_path.open("w", encoding="utf-8") as lf:
            for pid in shown:
                lf.write(f"TEXT {pid:08x}\n")

        # Build a zoomed text-box contact sheet via $SKILL/scripts/sheet.py
        sheet_out = a.out / "sheet.png"
        subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
             *shots, "--out", str(sheet_out), "--crop", "0,175,480,97", "--zoom", "2", "--cols", "2"],
            check=True,
        )
        print(f"OK viewer: {len(shown)} strings across {len(pages)} pages in {time.time() - t0:.1f}s -> {sheet_out}")
    finally:
        run.close()


if __name__ == "__main__":
    main()
