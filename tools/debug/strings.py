"""List every translated string for the skill's textcover.py, and log what the story and flow tours drew.

    python -X utf8 tools/debug/strings.py work/qa/cover
    python -X utf8 tools/skill.py textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv

The second column is not a RAM address but a number made from the ID, the same one tour.py and prompts.py log.
Writes derived/log.txt for text the tours show without logging it: nameplates of the lines shown, menus of finished flow
scenes that prove a choice, MENUS below, and titles and details the game wrote into its own PARAM.SFO files.
"""
import json
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPACE = {"choice": 0x80000000, "global": 0x01000000, "def": 0x02000000, "elf": 0x03000000, "sfo": 0x04000000}
SPEAKERS = 69280  # STS_DEF.TOB: 12-byte speaker records, numbered as in op 0x3C
MENUS = {"tutorial_win": ("elf_0d6cc0", "elf_0d6cdc", "elf_0d6cf0", "elf_0d6d08", "elf_0d6d1c"),
         "tutorial_05": ("elf_0d6d2c", "elf_0d6d40", "elf_0d6d58", "elf_0d6d74", "elf_0d6d8c"),
         "tutorial_prompt": ("elf_0d6a50",)}


def number(key):
    head, _, tail = key.partition("_")
    if head in SPACE:
        return SPACE[head] | int(tail, 16)
    return SPACE.get(tail, 0) | int(head, 16)


def rows():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from (r for r in json.loads(path.read_text(encoding="utf8")) if r["en"])


def drawn_at(target, index, table):
    """IDs a scene draws first: the choices (0x54) of a menu (0x53), or the nameplate of a speaker op (0x3C)."""
    entry, pc = kanoyan.resolve_target(target, index)
    info, = (i for i in index.values() if i["entry_id"] == entry)
    ops = [(op, args) for at, op, args in info["ops"] if at >= info["code_off"] + 2 * pc]
    if ops[0][0] == 0x53:
        words = [struct.unpack_from("<H", args, 4)[0] for op, args in ops if op == 0x54]
        return [f"{entry:04x}{word:04x}_choice" for word in words[:ops[0][1][0]]]
    if ops[0][0] == 0x3C:
        speaker, override = struct.unpack("<HH", ops[0][1])
        ptr = SPEAKERS + 12 * (override or speaker)
        return [key for key, r in table.items() if r["box"] == "speaker" and ptr in r["ptr"]]
    return []


def main(cover):
    table = {r["id"]: r for r in rows()}
    numbers = {key: number(key) for key in table}
    if len(set(numbers.values())) != len(numbers):
        sys.exit("two strings share a number")
    (ROOT / "build/strings.tsv").write_text(
        "".join(f"{key}\t{value:08x}\n" for key, value in numbers.items()), encoding="utf8", newline="\n")
    shown = {int(n, 16) for log in (cover / "story").glob("*/log.txt")
             for n in re.findall(r"^TEXT (\w+)", log.read_text(encoding="utf8"), re.M)}
    plates = {r.get("speaker") for key, r in table.items() if numbers[key] in shown}
    drawn = {key for key, r in table.items() if r["box"] == "speaker" and r["jp"] in plates}
    index = kanoyan.load_sts_index()
    for scene, kind, target, _, _ in kanoyan.read_scenes(ROOT / "tools/debug/flow.tsv"):
        if not (cover / "flow" / scene / "done").exists():
            continue
        drawn.update(MENUS.get(scene, ()))
        if kind == "script":
            drawn.update(drawn_at(target, index, table))
    saved = b"".join(p.read_bytes() for p in (cover / "flow").glob("*/memstick/PSP/SAVEDATA/*/PARAM.SFO"))
    drawn.update(key for key, r in table.items()
                 if r["box"] == "save_info" and len(r["en"]) > 5 and r["en"].encode("utf8") in saved)
    log = cover / "derived/log.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join(f"TEXT {numbers[k]:08x}\n" for k in sorted(drawn & set(table))), encoding="utf8",
                   newline="\n")
    print(f"{len(numbers)} strings -> build/strings.tsv")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
