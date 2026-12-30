"""Play a play.py session in one emulator that stays open, instead of a new one (and a new wait for a slot) per call.

    python -X utf8 tools/debug/live.py SESSION circle down*20 --gap 20 --wait 60 --every 30   presses, as in play.py
    python -X utf8 tools/debug/live.py SESSION --story 40     circle through up to 40 pages, one finished shot per page;
                                                              stops at a puzzle, choice, credits or game over
    python -X utf8 tools/debug/live.py SESSION --back 2       undo the last 2 steps
    python -X utf8 tools/debug/live.py SESSION --quit         close the emulator now (it closes itself after 3 idle minutes)

Start a session with play.py (--rom, --state or --sav). Steps are stored as play.py stores them (NNNN.png, .ppst, sheets,
log.tsv), so its --route and --export work. Exit 3: still waiting for a shared emulator slot, call again. Exit 4: the game
crashed (SIGSEGV in the log); the step is kept for the report and the emulator is closed.
"""
import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402

psp = kanoyan.load_psp()
import play  # noqa: E402  (the skill's)
import sheet  # noqa: E402  (the skill's)

IDLE = 180       # s without a call before the emulator closes and frees its slot
CLIENT = 500     # s a call waits for the emulator to start
STOPS = {"puzzle": kanoyan.CSCENA_PUZZLE_PTR, "credits": kanoyan.CSCENA_ENDING_PTR, "game over": kanoyan.CSCENA_GAMEOVER_PTR}


class Session:
    def __init__(self, folder):
        self.dir = folder
        rom = (folder / "rom.txt").read_text().strip()
        for attempt in range(3):  # a loaded machine misses the 30 s start window now and then
            try:
                self.run = psp.Run(psp.find_emu(None), rom, str(folder / "_live"), memstick=str(folder / "memstick"))
                break
            except RuntimeError as e:
                if "port never opened" not in str(e) or attempt == 2:
                    raise
        self.run.ws.s.settimeout(60)
        self.log = folder / "_live/ppsspp.log"
        self.load(play.last_step(str(folder)))
        self.scene = 0

    def load(self, step):
        self.run.ws.call("game.state.load", path=str((self.dir / f"{step:04d}.ppst").resolve()), wait=True)
        self.run.base = self.run.ws.call("cpu.status")["us"]  # a state carries its own clock
        self.run.keys = None

    def crashed(self):
        return self.log.read_bytes().count(b"SIGSEGV")

    def hold(self, frames, keys):
        start = self.run.frame()
        self.run.press(keys)
        self.run.run_to(start + frames)
        self.route.append(f"{frames} {'+'.join(sorted(keys)) or '-'}")

    def find_scene(self):
        """CScena*, from the $a0 of its per-frame update; 0 outside the story."""
        ws, address = self.run.ws, kanoyan.find_module_base(self.run.ws) + 0x54314
        ws.call("cpu.breakpoint.add", address=address, enabled=True)
        try:
            for _ in range(5):
                target = self.run.base + round((self.run.frame() + 30) * psp.FRAME_US)
                ws.call("cpu.runUntilTime", us=target)
                self.run.wait_stop(target)
                if ws.call("cpu.status")["pc"] == address:
                    return kanoyan.get_gprs(ws)["a0"]
            return 0
        finally:
            ws.call("cpu.breakpoint.remove", address=address)

    def story(self, pages, gap):
        self.scene = self.scene or self.find_scene()
        if not self.scene:
            return [], "not in a story scene"
        read = lambda offset: kanoyan.read_u32(self.run.ws, self.scene + offset)
        shots, still = [], 0
        while len(shots) < pages:
            why = next((name for name, offset in STOPS.items() if read(offset)), None)
            choice = read(kanoyan.CSCENA_SELWIN)  # stays set after the first choice; its first word is 0 while closed
            if choice and kanoyan.read_u32(self.run.ws, choice):
                why = "choice"
            if why or still == 30:
                return shots, why or "the same page for 30 presses"
            page = lambda: (read(kanoyan.CSCENA_BACKLOG_CNT), read(kanoyan.CSCENA_PC_W))  # the backlog count alone stalls later on
            line, shot = page(), self.run.shot(f"s{len(shots):03d}.png")
            self.hold(6, {"circle"})
            self.hold(gap, set())
            moved = page() != line
            still = 0 if moved else still + 1
            if moved:  # the shot from before the press that turned the page shows it finished
                shots.append(shot)
        return shots, f"{pages} pages"

    def step(self, a):
        if a["back"]:
            subprocess.run([sys.executable, "-X", "utf8", play.__file__, str(self.dir), "--back", str(a["back"])], check=True,
                           stdout=subprocess.DEVNULL)
            self.load(play.last_step(str(self.dir)))
            return [str(self.dir / f"{play.last_step(str(self.dir)):04d}.png")]
        step, self.route, shots, lines = play.last_step(str(self.dir)) + 1, [], [], []
        before = self.crashed()
        if a["story"]:
            shots, why = self.story(a["story"], a["gap"])
            lines.append(f"{len(shots)} pages, stopped: {why}")
        else:
            route = play.route(a["presses"], a["gap"], a["wait"]) if a["presses"] else f"{a['wait']} -"
            done = 0
            for frames, keys in psp.parse_route(route):
                while frames:  # split at each --every mark
                    part = min(frames, a["every"] - done % a["every"]) if a["every"] else frames
                    self.hold(part, keys)
                    done, frames = done + part, frames - part
                    if a["every"] and done % a["every"] == 0:
                        shots.append(self.run.shot(f"s{len(shots):03d}.png"))
        name = f"{step:04d}"
        final = sheet.read_png(self.run.shot("final.png"))
        sheet.sheet([sheet.zoom(final, 2)], 1, str(self.dir / f"{name}.png"))
        self.run.save_state(str(self.dir / f"{name}.ppst"))
        with open(self.dir / "log.tsv", "a", encoding="utf-8") as f:
            f.write(f"{name}\t{f'story {len(shots)}' if a['story'] else ' '.join(a['presses']) or 'wait'}\t{';'.join(self.route)}\n")
        for i in range(0, len(shots), 12):
            path = self.dir / f"{name}.sheet{i // 12 + 1}.png"
            sheet.sheet([sheet.read_png(s) for s in shots[i:i + 12]], 3, str(path))
            lines.append(str(path))
        if self.crashed() > before:
            lines.append("CRASH: SIGSEGV in the emulator log")
        return lines + [str(self.dir / f"{name}.png")]


def serve(folder):
    session = Session(folder)
    with socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(IDLE)
        port = folder / "live.port"
        port.write_text(str(server.getsockname()[1]))
        try:
            while True:
                client, _ = server.accept()
                with client, client.makefile("rw", encoding="utf-8") as io:
                    a = json.loads(io.readline())
                    if a["quit"]:
                        io.write(json.dumps(["closed"]))
                        return
                    try:
                        out = session.step(a)
                    except Exception as e:  # the client must hear about it; the emulator's state is unknown, so stop
                        io.write(json.dumps([f"CRASH: driver error {type(e).__name__}: {e}"]))
                        raise
                    io.write(json.dumps(out))
                    if any(line.startswith("CRASH") for line in out):
                        return
        except socket.timeout:
            return
        finally:
            port.unlink()
            session.run.close()


def connect(folder):
    try:
        return socket.create_connection(("127.0.0.1", int((folder / "live.port").read_text())), timeout=5)
    except (OSError, ValueError):
        return None


def running(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq python.exe", "/NH"], capture_output=True, text=True)
    return re.search(rf"\b{pid}\b", out.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", type=Path)
    ap.add_argument("presses", nargs="*")
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--wait", type=int, default=60)
    ap.add_argument("--every", type=int, default=0)
    ap.add_argument("--story", type=int, default=0, metavar="PAGES")
    ap.add_argument("--back", type=int, default=0)
    ap.add_argument("--quit", action="store_true")
    ap.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    folder = a.session
    if not (folder / "rom.txt").exists():
        sys.exit(f"{folder}: no play.py session here")
    if a.serve:
        return serve(folder)
    link = connect(folder)
    if a.quit and not link:
        return print("not running")
    pid = folder / "live.pid"
    if not link:
        (folder / "live.port").unlink(missing_ok=True)
        if not (pid.exists() and running(pid.read_text())):  # else it is still waiting for a slot
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            with open(folder / "live.log", "w") as log:
                child = subprocess.Popen([sys.executable, "-X", "utf8", __file__, str(folder), "--serve"], stdout=log, stderr=log,
                                         stdin=subprocess.DEVNULL, creationflags=flags)
            pid.write_text(str(child.pid))
        end = time.time() + CLIENT
        while not (link := connect(folder)):
            if not running(pid.read_text()):
                sys.exit("the emulator did not start:\n" + (folder / "live.log").read_text()[-1500:])
            if time.time() > end:
                print("still waiting for an emulator slot: call again")
                sys.exit(3)
            time.sleep(1)
    with link, link.makefile("rw", encoding="utf-8") as io:
        link.settimeout(CLIENT)
        io.write(json.dumps({k: v for k, v in vars(a).items() if k != "session"}) + "\n")
        io.flush()
        out = json.loads(io.readline())
    print("\n".join(os.path.normpath(line) if line.endswith(".png") else line for line in out))
    sys.exit(4 if any(line.startswith("CRASH") for line in out) else 0)


if __name__ == "__main__":
    main()
