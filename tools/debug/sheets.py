"""Contact sheets for visual QA from the phase 8 tours. English and Japanese sheets get the same names.

    python -X utf8 tools/debug/sheets.py work/qa/cover work/qa/tour
    python -X utf8 tools/debug/sheets.py work/qa/cover_jp work/qa/tour_jp

story/<job>: text boxes with nameplates (tour.py), 10 pages a sheet at double size. letter/<job>: nine-line pages, whole
frames. prompts, captions and flow: whole frames of prompts.py, captions.py and flow.py. debug: viewer.py pages of the
developer scripts.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanoyan  # noqa: E402,F401  (puts tools/ on the path)
import extract  # noqa: E402
import layout  # noqa: E402

BOX = (0, 152, 480, 250)
FULL = (0, 0, 480, 272)
ROWS = {BOX: 10, FULL: 3}


def write(shots, crop, name):
    """One column of crops at double size. Returns the names written."""
    count = ROWS[crop]
    names = []
    for n in range(0, len(shots), count):
        part = shots[n:n + count]
        width, height = 2 * (crop[2] - crop[0]), 2 * (crop[3] - crop[1])
        sheet = Image.new("RGB", (width, len(part) * height + 4 * len(part)), (64, 0, 64))
        for row, shot in enumerate(part):
            with Image.open(shot) as frame:
                tile = frame.convert("RGB").crop(crop).resize((width, height), Image.NEAREST)
            sheet.paste(tile, (0, row * (height + 4)))
        path = name.with_name(f"{name.name}_{n // count:02d}.png")
        path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(path)
        names.append(path)
    return names


def main(cover, out):
    source, = extract.check_rom.check()
    letters = {key for key, groups in layout.story_groups(source).items() if "letter" in groups}
    written = []
    for pages in sorted((cover / "story").glob("*/pages.tsv")):
        rows = [line.split("\t") for line in pages.read_text(encoding="utf8").splitlines()]
        for kind, crop in (("story", BOX), ("letter", FULL)):
            shots = [pages.parent / f"{r[0]}.png" for r in rows
                     if letters.isdisjoint(r[3].split(",")) == (kind == "story")]
            written += write(shots, crop, out / kind / pages.parent.name)
    written += write(sorted((cover / "prompts").glob("global_*.png")), FULL, out / "prompts" / "global")
    written += write(sorted((cover / "prompts").glob("elf_*.png")), FULL, out / "prompts" / "elf")
    written += write(sorted((cover / "captions").glob("s*.png")), FULL, out / "captions" / "scene")
    written += write(sorted((cover / "debug").glob("p*.png")), BOX, out / "debug" / "viewer")
    for scene in sorted(p for p in (cover / "flow").glob("*") if p.is_dir()):
        written += write(sorted(scene.glob("s*.png")), FULL, out / "flow" / scene.name)
    for stale in set(out.rglob("*.png")) - set(written):
        stale.unlink()
    print(f"{len(written)} sheets -> {out}")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
