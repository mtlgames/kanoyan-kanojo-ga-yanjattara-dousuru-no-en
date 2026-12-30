"""One-command cold-boot warp CLI for KanoYan (NPJH-00125).

Examples:
    python -X utf8 tools/debug/warp.py --scene credits --out work/qa/warp_credits
    python -X utf8 tools/debug/warp.py --tob r1_t1_04.tob --label 知輪_エピローグ --out work/qa/warp_chiwa
    python -X utf8 tools/debug/warp.py --tob sts_deb.tob --pc 0x2 --out work/qa/warp_deb

A warp jumps without the calls that fill the script's call stack (sp 0x60 = empty; New Game has 0x58-0x5b). Playing on
past the scene's end returns through the empty stack and loops on SIGSEGV at 00000014, PC 08858df0, on the original ISO
too. So never start a playtest from a warp state: use New Game or an in-game save.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402

psp = kanoyan.load_psp()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=kanoyan.DEFAULT_ROM)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scene", help="named scene from tools/debug/scenes.tsv")
    ap.add_argument("--scenes", type=Path, default=Path(__file__).resolve().parent / "scenes.tsv")
    ap.add_argument("--tob", help="direct script warp: .tob filename (e.g. r1_t1_03.tob)")
    ap.add_argument("--label", help="label name inside --tob (default: start of file)")
    ap.add_argument("--pc", help="hex pc_w inside --tob (alternative to --label)")
    ap.add_argument("--post-route", default="240 -", help="route to play after direct --tob warp")
    ap.add_argument("--state-in", type=Path, help="optional title_menu.ppst to skip cold boot")
    ap.add_argument("--state-out", type=Path, help="save a PPSSPP savestate on arrival")
    ap.add_argument("--shot-every", type=int, default=0)
    ap.add_argument("--unlock-all", action="store_true", help="write all-clear scores into live RAM before warping")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args(argv)

    if not a.scene and not a.tob:
        ap.error("pass either --scene NAME or --tob FILE")

    a.out.mkdir(parents=True, exist_ok=True)
    sts_idx = kanoyan.load_sts_index()
    run = kanoyan.start_run(a.rom, a.out, state=a.state_in, timeout=a.timeout)
    try:
        base = kanoyan.find_module_base(run.ws)
        gm = kanoyan.capture_gamemain(run, base)
        cscena = 0
        proof = "any"

        if a.unlock_all:
            import struct
            import base64
            buf = bytearray(0x100)
            for off in range(0, 0xFA, 2):
                struct.pack_into("<H", buf, off, 10)
            run.ws.call("memory.write", address=base + kanoyan.OFF_SCORE,
                        base64=base64.b64encode(bytes(buf)).decode())

        if a.scene:
            rows = {r[0]: r for r in kanoyan.read_scenes(a.scenes)}
            if a.scene not in rows:
                sys.exit(f"unknown scene {a.scene!r}; available: {', '.join(rows)}")
            _name, kind, target, post_route, proof = rows[a.scene]
            if kind == "boot":
                kanoyan.play_route(run, target, shot_every=a.shot_every)
            elif kind == "menu":
                if not a.state_in:
                    kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
                kanoyan.play_route(run, target, shot_every=a.shot_every)
            elif kind == "script":
                if not a.state_in:
                    kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
                eid, pc_w = kanoyan.resolve_target(target, sts_idx)
                cscena = kanoyan.enter_story_and_warp(run, base, eid, pc_w)
                if post_route and post_route != "-":
                    kanoyan.play_route(run, post_route, shot_every=a.shot_every)
        else:
            if not a.state_in:
                kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
            loc = a.pc or a.label or ""
            eid, pc_w = kanoyan.resolve_target(f"{a.tob}:{loc}", sts_idx)
            cscena = kanoyan.enter_story_and_warp(run, base, eid, pc_w)
            kanoyan.play_route(run, a.post_route, shot_every=a.shot_every)
            proof = f"entry={eid}"

        ok, note = kanoyan.check_proof(run.ws, base, gm, cscena, proof)
        shot = run.shot("final.png")
        if a.state_out:
            run.save_state(str(a.state_out))
        if psp.blank(shot):
            sys.exit(f"FAIL blank final frame ({shot})")
        if not ok:
            sys.exit(f"FAIL proof ({note}) ({shot})")
        print(f"OK {a.scene or a.tob} ({note}) -> {shot}")
    finally:
        run.close()


if __name__ == "__main__":
    main()
