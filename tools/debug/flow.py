"""Flow tour: menus, puzzle events, save dialogs, endings and redrawn pictures, each played from a cold boot.

tools/debug/flow.tsv has one scene per line: scene<TAB>kind<TAB>target<TAB>route<TAB>proof, with kind, target and proof
as in scenes.tsv. In the route a step "N shot" waits N frames and takes a screenshot, and "N shot*K" does that K times.
"unlock" as the first step writes all-clear scores of 10 turns into RAM, so every puzzle is open; "unlock 999" sets
the turns.

    python -X utf8 tools/debug/flow.py --rom build/kanoyan_en.iso --out work/qa/cover/flow [--only NAMES] [--jobs 3]

Writes <scene>/s<n>.png. A blank last shot or a failed proof fails the scene.
"""
import argparse
import base64
import hashlib
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402

psp = kanoyan.load_psp()
import pool  # noqa: E402  (the skill's)

SCENES = Path(__file__).with_suffix(".tsv")


def play(rom, out, row, index, timeout):
    _, kind, target, route, proof = row
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("s*.png"):
        old.unlink()
    steps = [s.strip() for s in route.split(";") if s.strip()]
    run = kanoyan.start_run(rom, out, timeout=timeout)
    try:
        base = kanoyan.find_module_base(run.ws)
        gm, cscena = kanoyan.capture_gamemain(run, base), 0
        if kind != "boot":
            kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
        if steps[0].startswith("unlock"):
            turns = int(steps.pop(0)[6:] or 10)
            run.ws.call("memory.write", address=base + kanoyan.OFF_SCORE,
                        base64=base64.b64encode(struct.pack("<125H", *[turns] * 125)).decode())
        if kind == "script":
            cscena = kanoyan.enter_story_and_warp(run, base, *kanoyan.resolve_target(target, index))
        elif target != "-":
            kanoyan.play_route(run, target)
        count, shot = 0, None
        for step in steps:
            shoot = re.fullmatch(r"(\d+) shot(?:\*(\d+))?", step)
            if not shoot:
                kanoyan.play_route(run, step)
                continue
            for _ in range(int(shoot[2] or 1)):
                kanoyan.play_route(run, f"{shoot[1]} -")
                shot = run.shot(f"s{count:03d}.png")
                count += 1
        ok, note = kanoyan.check_proof(run.ws, base, gm, cscena, proof)
        if not ok or psp.blank(shot):
            raise RuntimeError(f"proof {note}" if not ok else "blank last shot")
    finally:
        run.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", help="comma-separated scene names")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=3600)
    a = parser.parse_args(argv)
    rows = {r[0]: r for r in kanoyan.read_scenes(SCENES) if not a.only or r[0] in a.only.split(",")}
    index = kanoyan.load_sts_index()
    build = hashlib.sha1(a.rom.read_bytes() + Path(__file__).read_bytes()).hexdigest()

    def one(name):
        try:
            play(a.rom, a.out / name, rows[name], index, a.timeout)
        except Exception as error:
            print(f"FAIL {name}: {error}", flush=True)
            return 1
        print(f"ok {name}", flush=True)
        return 0

    results = pool.run_pool(list(rows), one, workers=a.jobs, key=lambda n: build + repr(rows[n]),
                            marker=lambda n: a.out / n / "done")
    bad = [n for n, code in results.items() if code not in ("ok", "skipped")]
    print(f"{len(rows) - len(bad)}/{len(rows)} scenes ok" + (f", failed: {' '.join(bad)}" if bad else ""))
    return 1 if bad or not rows else 0


if __name__ == "__main__":
    sys.exit(main())
