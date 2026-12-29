"""Build a private ID and glyph stress disc for the phase 5 width gate."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import build
import extract
import insert
import layout

OUT = extract.ROOT / "work/qa/marker"
ROM = build.BUILD / "kanoyan_marker.iso"
SCENES = ("boot_autosave,tutorial_prompt,tutorial_menu,tutorial_menu_p2,option_confirm,"
          "prologue,backlog,chiwa_ch1,heroine_select,debug_menu")
TORTURE = {
    "00070027": "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "0007002b": "iiiiiiiiiiWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "00070031": " !\"#$%&'()*+,-./0123456789:;<=>?",
    "00070037": "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_",
    "0007003e": "\x60abcdefghijklmnopqrstuvwxyz{|}~  M",
}


def marker(row, number):
    key, box = row["id"], row["box"]
    tag = f"[{number:04X}]"
    if key in TORTURE:
        return tag + TORTURE[key]
    if box == "name_format":
        return f"{number:04X}%s"
    if layout.excluded(row):
        return ""
    if box == "speaker":
        return tag + " Haruki"
    if box in ("dialogue", "choice") and "ptr" in row:
        sample = tag + " The quick brown fox jumps over the dog. Wide words WXYZ"
        if "<fs 75>" in row["jp"]:
            return "<fs 75>" + sample[:48] + "</fs>"
        if "<fs 125>" in row["jp"]:
            return "<fs 125>" + sample[:36]
        return sample[:46]
    lines = row["jp"].split(r"\n")
    count = 48 if box in ("system", "tutorial_prompt", "stage_prompt", "save_prompt") else 32
    if "slots" in row and box != "system":
        count = min(count, (row["slots"][1] - len(lines)) // len(lines))
    if key == "elf_0d0a38":
        count = 21  # Combined with the 15-byte first part in the firmware title.
    marked = []
    for line in lines:
        prefix = tag + "".join(re.findall(r"%[ds]", line))
        limit = count - (8 if "%d" in line else 0)
        marked.append((prefix + " The quick brown fox jumps over the lazy dog.")[:limit] if line else "")
    return r"\n".join(marked)


def catalog(source):
    docs = extract.from_disc(source)
    docs["eboot"] = extract.executable(extract.ELF.read_bytes())
    extract.process(docs, extract.SCRIPT)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "ids.tsv").open("w", encoding="utf8") as f:
        for i, row in enumerate((r for name in sorted(docs) for r in docs[name]), 1):
            row["en"] = marker(row, i)
            print(f"{i:04X}", row["id"], row["box"], row["en"], sep="\t", file=f)
    return docs


def check(docs, source):
    text = OUT / "text.tsv"
    layout.export(docs, source, text)

    def run(*args):
        subprocess.run([sys.executable, "-X", "utf8", *args], cwd=extract.ROOT, check=True)

    run("tools/skill.py", "emu.py", ROM, "--out", OUT / "smoke", "--route", "tools/routes/boot.txt",
        "--smoke", "--timeout", "3600")
    for table, extra in (("marker", []), ("scenes", ["--only", SCENES])):
        run("tools/debug/scene_states.py", "regen", f"tools/debug/{table}.tsv", "--rom", ROM,
            "--out", OUT / "shots", "--resume", "--jobs", "3", "--timeout", "3600", *extra)
    save = OUT / "shots/_run/save/memstick/PSP/SAVEDATA/NPJH00125GMSV001/PARAM.SFO"
    raw = save.read_bytes()
    for row in docs["eboot"] + docs["definitions"]:
        if row["id"] in {"elf_0d0a28", "elf_0d0a38", "elf_0d0ad0", "elf_0d0bf4", "def_5340"}:
            extract.require(row["en"].encode() in raw, f"{row['id']}: missing from game-written save")
    run("tools/skill.py", "boxes.py", text, layout.BOXES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="also smoke, tour and check every layout")
    args = parser.parse_args()
    source, = extract.check_rom.check()
    docs = catalog(source)
    build.BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build.BUILD) as tmp:
        output = Path(tmp) / ROM.name
        insert.write(source, output, docs)
        if not ROM.exists() or hashlib.sha256(output.read_bytes()).digest() != hashlib.sha256(ROM.read_bytes()).digest():
            output.replace(ROM)
    print(ROM, ROM.stat().st_size, hashlib.sha1(ROM.read_bytes()).hexdigest(), flush=True)
    if args.check:
        check(docs, source)


if __name__ == "__main__":
    main()
