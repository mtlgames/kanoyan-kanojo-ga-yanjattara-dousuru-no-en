"""Render every .MPB picture to work/gfx_png/ and contact sheets to work/sheets/ (needs work/unpacked/)."""
import re
from pathlib import Path

from PIL import Image, ImageDraw

import imy

ROOT = Path(__file__).resolve().parent.parent
PNG, SHEETS = ROOT / "work/gfx_png", ROOT / "work/sheets"


def main():
    PNG.mkdir(exist_ok=True)
    SHEETS.mkdir(exist_ok=True)
    files = {p.name: p for p in sorted((ROOT / "work/unpacked").rglob("*.MPB"))}
    names = []
    for name, path in sorted(files.items()):
        data = path.read_bytes()
        for i, o in enumerate(imy.blocks(data)):
            w, h, bpp, _, pal, pix = imy.decode(data[o:])
            if bpp == 24:
                print("skip 24bpp", name)
                continue
            imy.to_image(w, h, bpp, pal, pix).save(PNG / f"{path.stem}_{i}.png")
            names.append(f"{path.stem}_{i}")
    # character sprite variants carry no text; one sample each is enough
    shown = [n for n in names if not re.match(r"(AKI|NAT|TIW|YAN)_(?!00_00)", n)]
    for k in range(0, len(shown), 12):
        sheet = Image.new("RGB", (4 * 516, 3 * 528), (90, 90, 110))
        draw = ImageDraw.Draw(sheet)
        for i, n in enumerate(shown[k:k + 12]):
            im = Image.open(PNG / f"{n}.png")
            label = f"{n} {im.width}x{im.height}"
            im.thumbnail((512, 512))
            x, y = i % 4 * 516, i // 4 * 528
            sheet.paste(im, (x, y + 14), im)
            draw.text((x + 2, y + 2), label, fill=(255, 255, 0))
        sheet.save(SHEETS / f"s{k // 12:02d}.png")
    print(len(names), "pictures,", (len(shown) + 11) // 12, "sheets")


if __name__ == "__main__":
    main()
