"""List every translated string for the skill's textcover.py, and log the nameplates the story tour drew.

    python -X utf8 tools/debug/strings.py work/qa/cover
    python -X utf8 tools/skill.py textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv

The second column is not a RAM address but a number made from the ID, the same one tour.py, prompts.py and flow.tsv log.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPACE = {"choice": 0x80000000, "global": 0x01000000, "def": 0x02000000, "elf": 0x03000000, "sfo": 0x04000000}


def number(key):
    head, _, tail = key.partition("_")
    if head in SPACE:
        return SPACE[head] | int(tail, 16)
    return SPACE.get(tail, 0) | int(head, 16)


def rows():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from (r for r in json.loads(path.read_text(encoding="utf8")) if r["en"])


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
    names = cover / "nameplates/log.txt"
    names.parent.mkdir(parents=True, exist_ok=True)
    names.write_text("".join(f"TEXT {numbers[k]:08x}\n" for k, r in table.items()
                             if r["box"] == "speaker" and r["jp"] in plates), encoding="utf8", newline="\n")
    print(f"{len(numbers)} strings -> build/strings.tsv")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
