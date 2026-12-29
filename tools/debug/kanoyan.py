"""Core PSP debug harness for KanoYan: Kanojo ga Yanjattara Dousuru no? (NPJH-00125).

Drives PPSSPPHeadless over psp.py's WebSocket API to:
  - discover live module base and relocated globals (GlbDt, Score, CGameMain, CScena)
  - resolve STS.DAT .tob entry IDs (1..15), labels, and string IDs dynamically
  - warp from a cold boot to any story label, choice, puzzle, ending, credits, game over, or menu
  - verify RAM state flags on arrival
  - inject arbitrary string IDs into ScenaMsgWin (the string viewer)
"""
import base64
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import sts  # noqa: E402


def load_psp():
    """Only live emulator runs need the skill. Keep offline script tests standalone."""
    from skill import SCRIPTS

    if SCRIPTS not in sys.path:
        sys.path.append(SCRIPTS)
    import psp
    return psp


DEFAULT_ROM = ROOT / "rom/KanoYan Kanojo ga Yanjattara Dousuru no.iso"
PLAIN_SAVE_INI = ROOT / "tools/debug/plain_save.ini"

# Verified offsets relative to user module base (normally 0x08804000)
OFF_GAMEMAIN_UPDATE = 0x44184   # CGameMain::update($a0 = CGameMain*)
OFF_CSCENA_JUMP     = 0x54D90   # CScena::jumpEntry($a0 = CScena*, $a1 = entry_id 1..15, $a2 = pc_w)
OFF_MSGWIN_SETLINES = 0x66FBC   # ScenaMsgWin::setLines($a0 = msgWin, $a1 = ring_buf, $a2 = start_idx, $a3 = count)
OFF_GLBDT_REF       = 0x8C470   # lui + addiu loading &GlbDt (0x211808)
OFF_SCORE_REF       = 0x884B8   # lui + ... + addiu loading &Score (0x3f6018)
OFF_TOB_BASE_REF    = 0x621FC   # lui + addiu loading &g_tob_base (0x3fbeb0)
OFF_GLBDT           = 0x211808
OFF_SCORE           = 0x3F6018

# CScena member offsets (verified by disassembly of Scena.cpp / ScenaMsgWin.cpp / ScenaApri.cpp)
CSCENA_PC_W         = 0x0038    # u32 current bytecode PC in 16-bit words
CSCENA_ENTRY_ID     = 0xAD52    # u16 current .tob entry_id (1..15)
CSCENA_SELWIN       = 0x1B098   # ScenaSelWin* (choice menu active when != 0)
CSCENA_BACKLOG_CNT  = 0x1B8A8   # u32 total dialogue lines pushed to backlog
CSCENA_BACKLOG_PTR  = 0x1B8BC   # ScenaBackLog*
CSCENA_SIDEMENU_PTR = 0x1C4DC   # SideMenu* (state u32 at +0x00; != 0 when open)
CSCENA_ENDING_PTR   = 0x1C508   # ApriEnding* (credits/staff roll active when != 0)
CSCENA_GAMEOVER_PTR = 0x1C50C   # ApriGameOver* (game over active when != 0)
CSCENA_PUZZLE_PTR   = 0x1C510   # ApriPazzleMode* (story puzzle active when != 0)

# 1-based entry_id table in STS.DAT (verified live in tob_table[1..15])
TOB_NAMES = [
    "d00.tob",          # 1
    "sts_deb.tob",      # 2
    "sts_debASA.tob",   # 3
    "sts_omake.tob",    # 4
    "sts_debSCR.tob",   # 5
    "sts_cmn.tob",      # 6
    "r1_t1_01.tob",     # 7
    "r1_t1_02.tob",     # 8
    "r1_t1_03.tob",     # 9
    "r1_t1_04.tob",     # 10
    "r1_t1_05.tob",     # 11
    "r1_t2_01.tob",     # 12
    "common.tob",       # 13
    "sts_debZONO.tob",  # 14
    "sts_debIWAI.tob",  # 15
]
TOB_TO_ENTRY = {name: i + 1 for i, name in enumerate(TOB_NAMES)}

# Cold boot from empty memstick to Title Menu (matches tools/routes/boot.txt)
BOOT_TO_TITLE_NO_SAVE = "600 -; 6 circle; 150 -; 6 circle; 150 -; 6 circle; 600 -; 6 start; 300 -"
# Cold boot when NPJH00125SYS already exists (auto-loads without the 3 notices)
BOOT_TO_TITLE_WITH_SAVE = "900 -; 6 circle; 120 -; 6 circle; 300 -; 6 start; 300 -"


def read_scenes(path: Path) -> list[tuple[str, str, str, str, str]]:
    """Parse tools/debug/scenes.tsv into [(scene, kind, target, post_route, proof)]."""
    rows = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        s = ln.split("#")[0].strip()
        if not s:
            continue
        cols = s.split("\t")
        if len(cols) != 5:
            raise ValueError(f"{path}: bad line (want 5 tab columns): {ln!r}")
        rows.append(tuple(c.strip() for c in cols))
    return rows


def sts_path(rom_or_disc=None) -> Path:
    """Return path to unpacked STS.DAT."""
    return ROOT / "work/disc/PSP_GAME/USRDIR/STS.DAT"


def load_sts_index(sts_file: Path | None = None):
    """Parse STS.DAT and return {tob_name: {'entry_id': int, 'code_off': int, 'labels': {name: pc_w}, 'texts': [word_off]}}."""
    data = (sts_file or sts_path()).read_bytes()
    out = {}
    for fi, (name, tob) in enumerate(sts.files(data)):
        code_off = struct.unpack_from("<I", tob, 20)[0]
        ops, pool = sts.parse(tob)
        labels = {}
        texts = []
        seen_t = set()
        for q, op, a in ops:
            pc_w = (q - code_off) // 2
            if op == 0x09:
                _lid, soff = struct.unpack("<HH", a)
                o = soff * 4
                lname = pool[o:pool.index(b"\0", o)].decode("cp932", "replace")
                labels[lname] = pc_w
            elif op == 0x3E:
                wo = struct.unpack("<H", a)[0]
                if wo not in seen_t:
                    seen_t.add(wo)
                    texts.append(wo)
        out[name] = {
            "entry_id": fi + 1,
            "code_off": code_off,
            "labels": labels,
            "texts": texts,
            "ops": ops,
            "pool": pool,
        }
    return out


def resolve_target(target_spec: str, idx: dict | None = None) -> tuple[int, int]:
    """Resolve 'tob:label' or 'tob:0xPC_W' or 'tob:op=0xDD' into (entry_id, pc_w)."""
    idx = idx or load_sts_index()
    tob_name, _, loc = target_spec.partition(":")
    if tob_name not in idx:
        raise ValueError(f"unknown .tob file {tob_name!r}")
    info = idx[tob_name]
    eid = info["entry_id"]
    if not loc:
        return eid, 2
    if loc.startswith("0x") or loc.startswith("0X"):
        return eid, int(loc, 16)
    if loc.isdigit():
        return eid, int(loc)
    if loc.startswith("op="):
        # e.g. op=0xdd or op=0xd2:1 (first occurrence of op with optional arg match)
        op_s, _, arg_s = loc[3:].partition(":")
        want_op = int(op_s, 16)
        want_arg = int(arg_s, 16) if arg_s else None
        for q, op, a in info["ops"]:
            if op == want_op:
                if want_arg is None or (len(a) >= 2 and struct.unpack_from("<H", a, 0)[0] == want_arg):
                    return eid, (q - info["code_off"]) // 2
        raise ValueError(f"opcode {loc} not found in {tob_name}")
    if loc in info["labels"]:
        return eid, info["labels"][loc]
    raise ValueError(f"label {loc!r} not found in {tob_name}")


def get_gprs(ws) -> dict[str, int]:
    gprs = {}
    for cat in ws.call("cpu.getAllRegs")["categories"]:
        if cat["id"] == 0:
            for name, val in zip(cat["registerNames"], cat["uintValues"]):
                gprs[name] = val
    return gprs


def read_u8(ws, addr: int) -> int:
    return ws.mem(addr, 1)[0]


def read_u16(ws, addr: int) -> int:
    return struct.unpack("<H", ws.mem(addr, 2))[0]


def read_u32(ws, addr: int) -> int:
    return struct.unpack("<I", ws.mem(addr, 4))[0]


def write_u8(ws, addr: int, val: int):
    ws.call("memory.write", address=addr, base64=base64.b64encode(bytes([val & 0xFF])).decode())


def write_u16(ws, addr: int, val: int):
    ws.call("memory.write", address=addr, base64=base64.b64encode(struct.pack("<H", val & 0xFFFF)).decode())


def write_u32(ws, addr: int, val: int):
    ws.call("memory.write", address=addr, base64=base64.b64encode(struct.pack("<I", val & 0xFFFFFFFF)).decode())


def find_module_base(ws) -> int:
    for m in ws.call("hle.module.list").get("modules", []):
        if m.get("address", 0) >= 0x08800000:
            return m["address"]
    raise RuntimeError("user module not found in hle.module.list")


def start_run(rom: Path, out: Path, *, state: Path | None = None, sav: Path | None = None,
              plain_save: bool = False, timeout: int = 3600, retries: int = 3):
    """Launch PPSSPPHeadless with retry on transient debugger-port startup failures under machine load."""
    psp = load_psp()
    emu = psp.find_emu(None)
    extra = [f"--appendconfig={PLAIN_SAVE_INI}"] if plain_save else []
    last_err = None
    for attempt in range(retries):
        ms = out / "memstick"
        if ms.exists():
            import shutil
            shutil.rmtree(ms, ignore_errors=True)
        if sav is not None:
            psp.seed_saves(str(ms), str(sav))
        try:
            run = psp.Run(emu, str(rom), str(out), state=str(state) if state else None,
                          memstick=str(ms), extra=extra)
            run.ws.s.settimeout(timeout)
            return run
        except RuntimeError as e:
            last_err = e
            if "debugger port never opened" in str(e) and attempt + 1 < retries:
                time.sleep(5)
                continue
            raise
    raise last_err


def play_route(run, route_str: str, shot_every: int = 0, shot_prefix: str = "f"):
    """Play a psp.py route string from the current frame."""
    if not route_str.strip():
        return
    psp = load_psp()
    steps = psp.parse_route(route_str)
    cur = run.frame()
    tot = sum(n for n, _ in steps)
    shots = set(range(shot_every, tot + 1, shot_every)) if shot_every else set()
    for f, shoot, keys in psp.plan(steps, tot, shots):
        run.run_to(cur + f)
        if shoot:
            run.shot(f"{shot_prefix}{cur + f:06d}.png")
        run.press(keys)


def capture_gamemain(run, base: int, max_frames: int = 60) -> int:
    """Break once on CGameMain::update to obtain the live CGameMain* pointer."""
    bp = base + OFF_GAMEMAIN_UPDATE
    run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)
    target = run.base + round((run.frame() + max_frames) * load_psp().FRAME_US)
    gm = 0
    try:
        while True:
            st = run.ws.call("cpu.status")
            if st["pc"] == bp:
                gm = get_gprs(run.ws)["a0"]
                break
            if st["us"] >= target - 100:
                break
            if st["stepping"]:
                run.ws.call("cpu.runUntilTime", us=target)
            run.wait_stop(target)
    finally:
        run.ws.call("cpu.breakpoint.remove", address=bp)
    if not gm:
        raise RuntimeError("CGameMain::update breakpoint did not fire")
    return gm


def enter_story_and_warp(run, base: int, entry_id: int, pc_w: int, *, fast_text: bool = True) -> int:
    """From Title Menu, enter Story Mode -> New Game and redirect CScena::jumpEntry (hits #1 and #2) to (entry_id, pc_w).

    Returns the live CScena* pointer.
    """
    psp = load_psp()
    glbdt = base + OFF_GLBDT
    write_u32(run.ws, glbdt + 0xA00, 1)  # tutorial_played = 1 so New Game doesn't prompt
    if fast_text:
        write_u8(run.ws, glbdt + 0x00, 100)  # max text speed
    bp = base + OFF_CSCENA_JUMP
    run.ws.call("cpu.breakpoint.add", address=bp, enabled=True)
    cur = run.frame()
    seq = [
        (cur + 10, {"circle"}), (cur + 16, set()),
        (cur + 90, {"circle"}), (cur + 96, set()),
        (cur + 240, set()),
    ]
    hits = 0
    cscena = 0
    try:
        for f, keys in seq:
            target = run.base + round(f * psp.FRAME_US)
            while True:
                st = run.ws.call("cpu.status")
                if st["pc"] == bp:
                    hits += 1
                    g = get_gprs(run.ws)
                    cscena = g["a0"]
                    run.ws.call("cpu.setReg", name="a1", value=entry_id)
                    run.ws.call("cpu.setReg", name="a2", value=pc_w)
                    if hits >= 2:
                        run.ws.call("cpu.breakpoint.remove", address=bp)
                        run.press(set())
                        return cscena
                    run.ws.call("cpu.runUntilTime", us=target)
                    run.wait_stop(target)
                    continue
                if st["us"] >= target - 100:
                    break
                if st["stepping"]:
                    run.ws.call("cpu.runUntilTime", us=target)
                run.wait_stop(target)
            run.press(keys)
            if hits >= 2:
                break
    finally:
        if hits < 2:
            try:
                run.ws.call("cpu.breakpoint.remove", address=bp)
            except Exception:
                pass
    if hits < 2 or not cscena:
        raise RuntimeError(f"CScena::jumpEntry only hit {hits} times (expected 2)")
    return cscena


def check_proof(ws, base: int, gm: int, cscena: int, proof: str) -> tuple[bool, str]:
    """Evaluate a scene's RAM proof expression.

    Supported proofs:
      - gm_state=N             *(u32)(CGameMain + 0x1c) == N
      - gm_state_in=A,B        *(u32)(CGameMain + 0x1c) in {A, B}
      - entry=E                *(u16)(CScena + 0xad52) == E
      - dialogue=E             entry == E and backlog_count > 0
      - choice=E               entry == E and ScenaSelWin* != 0
      - puzzle                 ApriPazzleMode* != 0 (in CScena)
      - credits                ApriEnding* != 0 (in CScena)
      - gameover               ApriGameOver* != 0 (in CScena)
      - backlog                ScenaBackLog* != 0 and backlog_count > 0
      - sidemenu               SideMenu state != 0
      - glbdt_off=VAL          *(u8)(GlbDt + off) == VAL
      - score_nonzero          any u16 in Score[0..0xF8] != 0
      - any                    frame counter > 0
    Compound proofs may be joined with '&'.
    """
    if not proof or proof == "any":
        return True, "ok"
    parts = [p.strip() for p in proof.split("&") if p.strip()]
    notes = []
    for p in parts:
        k, _, v = p.partition("=")
        if k == "gm_state":
            want = int(v, 0)
            got = read_u32(ws, gm + 0x1C) if gm else -1
            if got != want:
                return False, f"gm_state={got} (want {want})"
            notes.append(f"gm_state={got}")
        elif k == "gm_state_in":
            wants = {int(x, 0) for x in v.split(",")}
            got = read_u32(ws, gm + 0x1C) if gm else -1
            if got not in wants:
                return False, f"gm_state={got} (want in {sorted(wants)})"
            notes.append(f"gm_state={got}")
        elif k == "entry":
            want = int(v, 0)
            got = read_u16(ws, cscena + CSCENA_ENTRY_ID) if cscena else -1
            if got != want:
                return False, f"entry={got} (want {want})"
            notes.append(f"entry={got}")
        elif k == "dialogue":
            want = int(v, 0)
            got_e = read_u16(ws, cscena + CSCENA_ENTRY_ID) if cscena else -1
            cnt = read_u32(ws, cscena + CSCENA_BACKLOG_CNT) if cscena else 0
            if got_e != want or cnt == 0:
                return False, f"dialogue entry={got_e} cnt={cnt} (want entry={want}, cnt>0)"
            notes.append(f"entry={got_e},lines={cnt}")
        elif k == "choice":
            want = int(v, 0)
            got_e = read_u16(ws, cscena + CSCENA_ENTRY_ID) if cscena else -1
            sel = read_u32(ws, cscena + CSCENA_SELWIN) if cscena else 0
            if got_e != want or sel == 0:
                return False, f"choice entry={got_e} selwin={sel:#x}"
            notes.append(f"entry={got_e},selwin={sel:#x}")
        elif k == "puzzle":
            ptr = read_u32(ws, cscena + CSCENA_PUZZLE_PTR) if cscena else 0
            if ptr == 0:
                return False, "ApriPazzleMode* == 0"
            notes.append(f"puzzle={ptr:#x}")
        elif k == "credits":
            ptr = read_u32(ws, cscena + CSCENA_ENDING_PTR) if cscena else 0
            if ptr == 0:
                return False, "ApriEnding* == 0"
            notes.append(f"ending={ptr:#x}")
        elif k == "gameover":
            ptr = read_u32(ws, cscena + CSCENA_GAMEOVER_PTR) if cscena else 0
            if ptr == 0:
                return False, "ApriGameOver* == 0"
            notes.append(f"gameover={ptr:#x}")
        elif k == "backlog":
            cnt = read_u32(ws, cscena + CSCENA_BACKLOG_CNT) if cscena else 0
            bl = read_u32(ws, cscena + CSCENA_BACKLOG_PTR) if cscena else 0
            if bl == 0 or cnt == 0:
                return False, f"backlog ptr={bl:#x} cnt={cnt}"
            notes.append(f"backlog={bl:#x},lines={cnt}")
        elif k == "sidemenu":
            sm = read_u32(ws, cscena + CSCENA_SIDEMENU_PTR) if cscena else 0
            st = read_u32(ws, sm) if sm else 0
            if sm == 0 or st == 0:
                return False, f"sidemenu ptr={sm:#x} state={st}"
            notes.append(f"sidemenu={sm:#x},st={st}")
        elif k == "score_nonzero":
            buf = ws.mem(base + OFF_SCORE, 0x100)
            vals = struct.unpack("<128H", buf)
            nz = sum(1 for x in vals if x > 0)
            if nz == 0:
                return False, "Score RAM all zeros (save did not load)"
            notes.append(f"cleared={nz}")
        elif k.startswith("glbdt_"):
            off = int(k.split("_", 1)[1], 16)
            want = int(v, 0)
            got = read_u8(ws, base + OFF_GLBDT + off)
            if got != want:
                return False, f"GlbDt[{off:#x}]={got} (want {want})"
            notes.append(f"GlbDt[{off:#x}]={got}")
        else:
            raise ValueError(f"unknown proof token {p!r}")
    return True, ",".join(notes)
