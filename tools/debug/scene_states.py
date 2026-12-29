"""Regenerate the PSP savestate library from tools/debug/scenes.tsv, each state proven by a RAM flag,
and boot-check edited saves (--sav-cases).

    python -X utf8 tools/debug/scene_states.py regen tools/debug/scenes.tsv --rom ROM --out work/states
                   [--jobs 3] [--resume] [--sav-cases "work/saves/case_*"] [--timeout 3600]
"""
import argparse
import glob
import hashlib
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402
from kanoyan import psp  # noqa: E402


def run_one_scene(rom: Path, out_root: Path, row: tuple[str, str, str, str, str],
                  sts_idx: dict, resume: bool, timeout: int) -> str | None:
    name, kind, target, post_route, proof = row
    state_dst = out_root / f"{name}.ppst"
    shot_dst = out_root / f"{name}.png"
    run_dir = out_root / "_run" / name
    stamp = run_dir / "scene.txt"
    if (resume and state_dst.exists() and shot_dst.exists() and stamp.exists()
            and state_dst.stat().st_mtime >= rom.stat().st_mtime
            and stamp.read_text(encoding="utf-8") == repr(row)):
        return None

    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run = None
    try:
        run = kanoyan.start_run(rom, run_dir, timeout=timeout)
        base = kanoyan.find_module_base(run.ws)
        gm = kanoyan.capture_gamemain(run, base)
        cscena = 0

        if kind == "boot":
            kanoyan.play_route(run, target)
        elif kind == "menu":
            kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
            kanoyan.play_route(run, target)
        elif kind == "script":
            kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_NO_SAVE)
            eid, pc_w = kanoyan.resolve_target(target, sts_idx)
            cscena = kanoyan.enter_story_and_warp(run, base, eid, pc_w)
            if post_route and post_route != "-":
                kanoyan.play_route(run, post_route)
        else:
            return f"{name}: unknown kind {kind!r}"

        ok, note = kanoyan.check_proof(run.ws, base, gm, cscena, proof)
        shot = run.shot("final.png")
        if psp.blank(shot):
            return f"{name}: blank final frame ({run_dir})"
        if not ok:
            return f"{name}: proof failed ({note}) ({run_dir})"

        tmp_state = run_dir / f"{name}.ppst"
        run.save_state(str(tmp_state))
        if not tmp_state.exists():
            return f"{name}: no savestate written ({run_dir})"
        shutil.move(str(tmp_state), str(state_dst))
        shutil.copy(shot, str(shot_dst))
        stamp.write_text(repr(row), encoding="utf-8")
        print(f"  OK {name:20s} ({note}, {time.time() - t0:.1f}s)", flush=True)
        return None
    except Exception as e:
        return f"{name}: {e} ({run_dir})"
    finally:
        if run:
            run.close()


def run_one_sav_case(rom: Path, out_root: Path, sav_dir: Path, timeout: int) -> str | None:
    """Cold-boot an edited save dir (plain_save.ini) into Puzzle Mode and verify Score RAM + non-blank shot."""
    name = sav_dir.name
    run_dir = out_root / "_sav" / name
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run = None
    try:
        run = kanoyan.start_run(rom, run_dir, sav=sav_dir, plain_save=True, timeout=timeout)
        base = kanoyan.find_module_base(run.ws)
        gm = kanoyan.capture_gamemain(run, base)
        # Boot with existing SYS+SCO save -> Title Menu -> Puzzle Mode Select!
        kanoyan.play_route(run, kanoyan.BOOT_TO_TITLE_WITH_SAVE)
        kanoyan.play_route(run, "10 -; 6 down; 30 -; 6 circle; 180 -")
        ok, note = kanoyan.check_proof(run.ws, base, gm, 0, "gm_state=13&score_nonzero")
        shot = run.shot("final.png")
        if psp.blank(shot):
            return f"sav:{name}: blank final frame ({run_dir})"
        if not ok:
            return f"sav:{name}: proof failed ({note}) ({run_dir})"
        print(f"  OK sav:{name:16s} ({note}, {time.time() - t0:.1f}s)", flush=True)
        return None
    except Exception as e:
        return f"sav:{name}: {e} ({run_dir})"
    finally:
        if run:
            run.close()


def same_picture(out: Path, rows: list) -> list[list[str]]:
    by = {}
    for row in rows:
        name = row[0]
        p = out / f"{name}.png"
        if p.exists():
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            by.setdefault(h, []).append(name)
    return [g for g in by.values() if len(g) > 1]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["regen"])
    ap.add_argument("scenes", type=Path)
    ap.add_argument("--rom", type=Path, default=kanoyan.DEFAULT_ROM)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--only", help="comma-separated subset of scene names to run")
    ap.add_argument("--sav-cases", help="glob of edited save folders to boot-check with plain_save.ini")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args(argv)

    rows = kanoyan.read_scenes(a.scenes)
    if a.only:
        want = {x.strip() for x in a.only.split(",") if x.strip()}
        rows = [r for r in rows if r[0] in want]
        if not rows:
            sys.exit(f"--only {a.only}: matched 0 scenes")

    sts_idx = kanoyan.load_sts_index()
    # Pre-validate every script target before launching emulators
    for name, kind, target, _post, _proof in rows:
        if kind == "script":
            kanoyan.resolve_target(target, sts_idx)

    a.out.mkdir(parents=True, exist_ok=True)
    misses = []

    with ThreadPoolExecutor(max(1, a.jobs)) as ex:
        futs = {ex.submit(run_one_scene, a.rom, a.out, r, sts_idx, a.resume, a.timeout): r[0] for r in rows}
        for n, f in enumerate(as_completed(futs), 1):
            res = f.result()
            if res:
                misses.append(res)
                print(f"[{n}/{len(rows)}] MISS {res}", flush=True)
            else:
                print(f"[{n}/{len(rows)}] ok {futs[f]}", flush=True)

    saves = sorted(Path(p) for p in glob.glob(a.sav_cases)) if a.sav_cases else []
    if a.sav_cases and not saves:
        sys.exit(f"--sav-cases {a.sav_cases}: no matching directories")
    if saves:
        with ThreadPoolExecutor(max(1, min(a.jobs, len(saves)))) as ex:
            futs = {ex.submit(run_one_sav_case, a.rom, a.out, p, a.timeout): p.name for p in saves}
            for n, f in enumerate(as_completed(futs), 1):
                res = f.result()
                if res:
                    misses.append(res)
                    print(f"[sav {n}/{len(saves)}] MISS {res}", flush=True)
                else:
                    print(f"[sav {n}/{len(saves)}] ok {futs[f]}", flush=True)

    total = len(rows) + len(saves)
    print(f"{total - len(misses)}/{total} ok: {len(rows)} scenes -> {a.out}"
          + (f", {len(saves)} saves" if saves else ""))
    for m in misses:
        print("MISS", m)
    for g in same_picture(a.out, rows):
        print("SAME PICTURE", *g)
        misses.append("same picture: " + " ".join(g))
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main())
