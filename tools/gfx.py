"""English redraws of the pictures that carry Japanese text (survey and notes: docs/re/graphics.md).

    python -X utf8 tools/gfx.py [NAME ...]    draw into work/gfx_en/, with JP | EN pairs in work/gfx_en/sheets/
    python -X utf8 tools/gfx.py --check       every surveyed picture draws, keeps its size and changes only its text areas

draw(name, picture) returns the English RGBA picture; fit_palette() puts it back into the file's 256 colours.
Coordinates come from the .SP2 rectangles (and the ELF table at 0xD5290 for HELP00), so a label never outgrows its cell.
"""
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import archives
import check_rom
import imy
import iso9660

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "fonts/Nunito.ttf"
OUT = ROOT / "work/gfx_en"

SUBTITLE = "What If She Goes Yandere?"
BLUE, SKY = (50, 127, 232), (23, 159, 255)
WHITE, BLACK, CLEAR = (255, 255, 255, 255), (0, 0, 0, 255), (0, 0, 0, 0)


@cache
def font(size, weight):
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_axes([weight])
    return f


def length(text, size, weight):
    return font(size, weight).getlength(text)


def label(picture, at, text, size, weight=700, fill=WHITE, anchor="lm", stroke=0, edge=BLACK, glow=None, shear=0.0,
          squeeze=1.0):
    """Draw one line. fill: a colour, or (top, bottom) for a vertical gradient. anchor as in PIL ("lm", "mm", "rm")."""
    scale = 4 if shear or squeeze != 1 or size < 11 else 1  # upright text keeps the font's own hinting
    f = font(size * scale, weight)
    pad = (stroke + 6) * scale
    w, h = int(f.getlength(text)) + 2 * pad, sum(f.getmetrics()) + 2 * pad
    masks = []
    for width in (0, stroke * scale):
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).text((pad, pad), text, 255, f, stroke_width=width)
        if scale > 1:
            size_out = round(w * squeeze / scale), round(h / scale)
            k = shear * h / 2
            m = m.transform((w, h), Image.AFFINE, (1, shear, -k, 0, 1, 0), Image.BICUBIC).resize(size_out, Image.LANCZOS)
        masks.append(m)
    ink, body = masks
    x = at[0] - {"l": pad / scale * squeeze, "m": ink.width / 2, "r": ink.width - pad / scale * squeeze}[anchor[0]]
    cap = f.getbbox("H", anchor="ls")
    middle = (pad + f.getmetrics()[0] + (cap[1] + cap[3]) / 2) / scale  # centre on the capitals
    x, y = round(x), round(at[1] - middle)
    layer = Image.new("RGBA", picture.size, CLEAR)
    if glow:
        halo = body.filter(ImageFilter.MaxFilter(3))
        halo = ImageChops.lighter(halo.filter(ImageFilter.GaussianBlur(0.8)), body)
        layer.paste((*glow, 255), (x, y), halo)
    if stroke:
        over = Image.new("RGBA", picture.size, CLEAR)
        over.paste(edge, (x, y), body)
        layer.alpha_composite(over)
    over = Image.new("RGBA", picture.size, CLEAR)
    if isinstance(fill[0], tuple):
        top, bottom = (round(at[1] + s * size * 0.42) for s in (-1, 1))
        ramp = Image.new("RGBA", ink.size)
        for row in range(ink.height):
            t = min(1, max(0, (y + row - top) / (bottom - top)))
            ramp.paste(tuple(round(a + (b - a) * t) for a, b in zip(*fill)), (0, row, ink.width, row + 1))
        over.paste(ramp, (x, y), ink)
    else:
        over.paste(fill, (x, y), ink)
    layer.alpha_composite(over)
    picture.alpha_composite(layer)
    return x + pad / scale * squeeze, x + ink.width - pad / scale * squeeze


# ---- subtitle -----------------------------------------------------------------------------------------------------
def pill(picture, x0, y0, x1, d, size, shadow=2):
    """The pink string of 16 beads, without its letters, then the English across it."""
    s = 8
    w, h = round((x1 - x0) * s), round(d * s)
    pitch = (w - h) / 15
    beads = Image.new("RGBA", (w, h), CLEAR)
    ramp = Image.new("RGBA", (w, h))
    for row in range(h):
        t = min(1, max(0, (row / h - 0.35) / 0.55))
        ramp.paste(tuple(round(a + (b - a) * t) for a, b in zip((255, 74, 190, 255), (255, 222, 190, 255))), (0, row, w, row + 1))
    for part, inset in ((Image.new("RGBA", (w, h), (255, 236, 246, 255)), 0), (ramp, d / 14 * s)):
        m = Image.new("L", (w, h))
        for k in range(16):
            ImageDraw.Draw(m).ellipse((k * pitch + inset, inset, k * pitch + h - inset, h - 1 - inset), fill=255)
        beads.paste(part, (0, 0), m)
    dark = Image.new("RGBA", (w, h), CLEAR)
    dark.paste((116, 30, 76, 255), (0, 0), beads.getchannel("A"))
    canvas = Image.new("RGBA", (picture.width * s, (round(d) + shadow + 4) * s), CLEAR)
    top = int(y0) - 1
    at = round(x0 * s), round((y0 - top) * s)
    canvas.alpha_composite(dark, (at[0], at[1] + shadow * s))
    canvas.alpha_composite(beads, at)
    picture.alpha_composite(canvas.resize((picture.width, canvas.height // s), Image.BOX), (0, top))
    label(picture, ((x0 + x1) / 2, y0 + d / 2), SUBTITLE, size, 900, anchor="mm", stroke=1, edge=(214, 24, 140, 255))


def bloody(picture):
    """The subtitle over a smear of blood: take the letters off the art, keep the smear."""
    x0, y0, x1, y1 = 182, 238, 450, 257
    a = np.asarray(picture).astype(float)[y0:y1, x0:x1, :3]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = Image.fromarray((((r - g > 35) & (b - g > 25)) * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))
    hole = np.asarray(mask) > 0
    known = ~hole
    while not known.all():  # grow the surroundings inwards
        total, count = np.zeros_like(a), np.zeros(known.shape)
        for dy, dx, weight in ((0, 1, 1), (0, -1, 1), (1, 0, .5), (-1, 0, .5)):
            near = np.roll(known, (dy, dx), (0, 1))
            total += np.roll(a * known[..., None], (dy, dx), (0, 1)) * weight
            count += near * weight
        new = ~known & (count > 0)
        a[new] = total[new] / count[new][:, None]
        known |= new
    picture.paste(Image.fromarray(a.round().astype("uint8")), (x0, y0))
    label(picture, (316, 247.5), SUBTITLE, 18, 900, anchor="mm", stroke=1, edge=(205, 20, 130, 255))


# ---- labels --------------------------------------------------------------------------------------------------------
def help_bar(picture):
    rows = "Select", "Reset Defaults", "Back", "Change Page", "Wait", "Enemy Sight", "Shortest Route", "Retry"
    picture.paste(CLEAR, (0, 0, 130, 160))
    for k, text in enumerate(rows):
        label(picture, (3, 20 * k + 10.5), text, 12, 800, glow=BLUE, stroke=1, edge=(*BLUE, 255))


def options(picture):
    grey = (175, 175, 175)
    for x, fill, edge in ((0, WHITE, BLUE), (140, (56, 56, 56, 255), None), (237, WHITE, BLUE)):
        for y, text, middle in ((100, "Viewed", 31), (120, "All", 15)):
            picture.paste(CLEAR, (x, y, x + 79, y + 20))
            style = dict(glow=edge, stroke=1, edge=(*edge, 255)) if edge else dict(glow=(255, 255, 255), stroke=1, edge=WHITE)
            label(picture, (x + middle, y + 11), text, 15, 800, fill, "mm", **style)
    for y, text in ((143, "Changes the message display speed."), (163, "Changes which messages get skipped."),
                    (183, "Changes the message speed in Auto Mode."), (202, "Changes the BGM volume."),
                    (223, "Changes the sound effect volume.")):
        picture.paste(CLEAR, (0, y - 1, 280, y + 16))
        label(picture, (272, y + 7.5), text, 12, 700, anchor="rm", glow=BLUE, stroke=1, edge=(*BLUE, 255))


def puzzle_hud(picture):
    for box, text in (((46, 134, 137, 158), "Enemy Sight"), ((154, 134, 232, 158), "Shortest Route"),
                      ((273, 134, 326, 158), "Retry")):
        picture.paste(CLEAR, box)
        label(picture, (box[0] + 2, 146.5), text, 11, 800, glow=SKY, stroke=1, edge=(0, 104, 245, 255),
              squeeze=0.92 if len(text) > 12 else 1)


def mode_menu(rows, picture):
    for (x, y, right), text in rows:
        picture.paste(CLEAR, (x, y, right, y + 15))
        label(picture, (x + 6, y + 7), text, 12, 800, BLACK)
    picture.paste(CLEAR, (157, 8, 240, 30))
    label(picture, (198, 19), "CLEAR RATE", 14, 1000, BLACK, "mm", stroke=2, edge=(51, 157, 231, 255), shear=0.2,
          squeeze=0.78)


PUZZLE_ROWS = [((0, 46, 353), "Clear 5 stages to unlock the next level."),
               ((122, 112, 500), "Play the stages you cleared in Story Mode."),
               ((0, 390, 353), "Select what you would like to learn about.")]
TUTORIAL_ROWS = [((0, 46, 353), "Select what you would like to learn about.")]


def names(picture):
    rows = "NATSUMI OSANAI", "KAZUHA AKIGUCHI", "CHIWA FUYUKI", "100 MAPS"
    picture.paste(CLEAR, (0, 0, 128, 240))
    for k, text in enumerate(rows):
        label(picture, (9, 30 * k + 17), text, 10, 800, glow=(22, 159, 255), stroke=1, edge=(22, 159, 255, 170))
        label(picture, (7, 30 * k + 135), text, 13, 700, glow=(22, 159, 255), stroke=1, edge=(22, 159, 255, 170))


def stage_names(picture):
    """NATUMI, AKIGUTI and TIWA, condensed into the cells of the ELF table at 0xCF20C."""
    for x, width, text in ((142, 44, "NATSUMI"), (186, 44, "AKIGUCHI"), (230, 30, "CHIWA")):
        picture.paste(CLEAR, (x, 267, x + width, 280))
        label(picture, (x + width / 2, 273), text, 11, 800, anchor="mm", squeeze=(width - 2) / length(text, 11, 800))


def fiction(picture):
    """The map draws the picture's four 256 x 64 strips as two rows of a 512-wide screen, from y 64 to 192."""
    screen = Image.new("RGBA", (512, 272), BLACK)
    for y, text in ((122, "This is a work of fiction. It has no connection"), (152, "to any actual persons or organizations.")):
        label(screen, (240, y), text, 17, 600, anchor="mm")
    for k in range(4):
        picture.paste(screen.crop((k % 2 * 256, 64 + k // 2 * 64, k % 2 * 256 + 256, 128 + k // 2 * 64)), (0, k * 64))


# ---- tutorial pages -----------------------------------------------------------------------------------------------
# Panel inside, title, then (y, text) lines; {x} is an icon cut from the page itself; "!" and "*" start the pills.
TUTORIAL = {
    "TUT_TEX00": ((66, 42, 414, 241), "How to Clear a Puzzle", {"exit": (84, 72, 103, 89), "o": (81, 216, 97, 233)}, [
        (81, "{exit} is your goal."), (99, "Reach it without getting caught by the enemies"), (117, "to clear the stage."),
        (150, "!"), (171, "Enemies will chase you if you enter their sight."),
        (203, "*"), (225, "{o} advances only enemies and gimmicks by one turn.")]),
    "TUT_TEX01": ((40, 26, 441, 258), "Warp Doors", {
        "door": (119, 56, 137, 72), "out": (176, 73, 193, 90), "pairs": (174, 109, 300, 126)}, [
        (65, "Enter a warp door {door} to warp instantly"), (83, "to the warp exit {out} of the same color."),
        (101, "Warp doors and exits come in pairs, in three colors."), (118, "                    {pairs}"),
        (137, "Warp doors and exits only work one way."), (169, "*"), (191, "1. Enemies do not warp, even if they enter a warp door."),
        (209, "2. If you and an enemy enter a warp door at once,"), (227, "it does not count as getting caught."),
        (245, "You warp away safely, alone.")]),
    "TUT_TEX02": ((35, 44, 447, 239), "3-Turn Shifting Walls", {
        "w3": (63, 74, 79, 89), "w2": (80, 74, 96, 89), "w1": (97, 74, 113, 89),
        "f3": (64, 200, 79, 216), "f2": (81, 200, 96, 216), "f1": (98, 200, 113, 216)}, [
        (83, "Neither you nor enemies can enter walls {w3}{w2}{w1}."),
        (101, "Wall {w3} becomes {w2}{w1} as turns pass, then turns into floor {f3}."),
        (137, "Both you and enemies can enter floor {f3}."),
        (155, "Floor {f3} becomes {f2}{f1} as turns pass, then turns into wall {w3}."),
        (187, "*"), (209, "While you or an enemy stands on floor {f3}{f2}{f1},"), (227, "its turn count does not change.")]),
    "TUT_TEX03": ((52, 98, 429, 186), "Breakable Walls", {"b": (120, 128, 137, 145)}, [
        (137, "Breakable walls {b} can be broken by trying to enter them."), (173, "Breaking a breakable wall {b} takes one turn.")]),
    "TUT_TEX04": ((58, 43, 424, 240), "Twin Walls", {"b": (125, 72, 142, 90), "t": (127, 108, 143, 125)}, [
        (82, "A breakable wall {b} may have twin walls of its color."), (118, "Neither you nor enemies can enter twin walls {t}."),
        (154, "However, break a breakable wall"), (172, "and the twin walls {t} of its color break with it."),
        (208, "To remove twin walls {t} that are in your way,"), (226, "break the breakable wall {b} of the same color.")]),
    "TUT_TEX05": ((39, 78, 442, 205), "Direction-Change Marks", {"arrows": (50, 108, 112, 121)}, [
        (115, "{arrows}"), (134, "Enemies that step on these floors turn to face the arrow."), (167, "!"),
        (188, "However, enemies who have spotted you ignore the arrows.")]),
    "TUT_TEX06": ((39, 79, 442, 206), "Zigzag to Lose Enemies", {}, [
        (116, "*"), (135, "You can lose an enemy that is chasing you"), (153, "by staying out of its sight for two turns in a row."),
        (171, "Zigzag paths are the perfect place for it."), (189, "Use them well to lose your enemies.")]),
    "TUT_TEX07": ((39, 78, 442, 205), "Circle to Lose Enemies", {}, [
        (115, "*"), (134, "You can lose an enemy that is chasing you"), (152, "by staying out of its sight for two turns in a row."),
        (170, "Square terrain, as on this map, also lets you"), (188, "lose enemies if you move around it well.")]),
    "TUT_TEX08": ((68, 52, 413, 214), "Shortest Route Navigation", {"tri": (218, 81, 235, 98)}, [
        (90, "In Story Mode, press {tri} to display"), (108, "navigation for the shortest route."),
        (126, "Try it when you just cannot clear a stage."), (159, "!"), (180, "There may be an even shorter route."),
        (198, "Take the challenge and find it!")]),
}
_p = TUTORIAL["TUT_TEX00"]  # the leftover copy with a green ground sits at (576, 552) on the survey sheet
TUTORIAL["_TUT_TEX00"] = ((66, 42, 414, 241), *_p[1:])


def tutorial(name, picture):
    (x0, y0, x1, y1), title, icons, rows = TUTORIAL[name]
    cut = {k: picture.crop(b) for k, b in icons.items()}
    ground = picture.getpixel((x0 + 4, y1 - 4))
    line = y0 + 22  # the white rule under the title
    picture.paste(ground, (x0, y0, x1, line))
    picture.paste(ground, (x0, line + 2, x1, y1))
    label(picture, (x1 - 6, y0 + 11), title, 18, 1000, anchor="rm", shear=0.18)
    left = x0 + 17
    size = next(s for s in (14, 13, 12) if all(wide(t, s, cut) <= x1 - left - 10 for _, t in rows))
    for y, text in rows:
        if text in "!*":
            word, colour = (("CAUTION!!", (255, 210, 0, 255)) if text == "!" else ("TECHNIQUE", (0, 230, 50, 255)))
            w = 84
            s = 4
            ring = Image.new("L", (w * s, 18 * s))
            ImageDraw.Draw(ring).rounded_rectangle((2, 2, w * s - 3, 18 * s - 3), 9 * s, outline=255, width=s)
            picture.paste(colour, (x0 + 8, y - 9), ring.resize((w, 18), Image.BOX))
            label(picture, (x0 + 8 + w / 2, y), word, 12, 1000, colour, "mm", shear=0.18 if text == "*" else 0)
            continue
        x = left
        for k, part in enumerate(text.replace("{", "}").split("}")):
            if k % 2:
                picture.paste(cut[part], (round(x), round(y - cut[part].height / 2)))
                x += cut[part].width + 1
            elif part:
                label(picture, (x, y), part, size, 600)
                x += length(part, size, 600)


def wide(text, size, icons):
    parts = text.replace("{", "}").split("}")
    return sum(icons[p].width + 1 if k % 2 else length(p, size, 600) for k, p in enumerate(parts))


# ---- staff roll ---------------------------------------------------------------------------------------------------
# Name readings are the usual ones; no source confirms them (docs/decisions.md D12).
STAFF = [(149, "STAFF"), (300, "Scenario"), (337, "Nobuki Dozono"), (367, "Ryosuke Yamashita"), (397, "Norihiro Iwai"),
         (480, "Character Design"), (517, "Madoka Hanashiro"), (630, "Programming"), (667, "Kenta Asano"),
         (750, "Design"), (787, "Takuma Tatsumi"), (817, "Nanae Shiozaki"), (900, "Scripting"), (937, "Nobuki Dozono"),
         (967, "Ryosuke Yamashita"), (997, "Norihiro Iwai"), (1080, "Map Design"), (1117, "Ryosuke Yamashita"),
         (1147, "Kenta Asano"), (1177, "Nanae Shiozaki"), (1207, "Haruhiko Sugino"), (1237, "Kentaro Taguchi"),
         (1357, "Koichi Kitazumi"), (1387, "Daisuke Goto"), (1417, "Takahiro Morimoto"), (1447, "Yu Kitajima"),
         (1477, "Sanae Fujiwara"), (1507, "Masayoshi Narumi"), (1537, "Shinichi Ikeda"), (1620, "Direction"),
         (1657, "Kentaro Taguchi"), (1830, "Planning, Development, Production")]
HEADINGS = {149, 300, 480, 630, 750, 900, 1080, 1620, 1830}


def staff(picture):
    for y, text in STAFF:
        picture.paste(BLACK, (0, y - 10, 256, y + 11))
        if y in HEADINGS:
            label(picture, (126, y), text, 14 if len(text) > 20 else 16, 900, ((120, 175, 245, 255), (214, 60, 226, 255)), "mm",
                  stroke=1, edge=(245, 240, 255, 255))
        else:
            label(picture, (126, y), text, 16, 700, anchor="mm")
    picture.paste(BLACK, (0, 122, 256, 140))
    pill(picture, 29, 123.5, 228, 13.5, 13, 1)


# ---- all of them --------------------------------------------------------------------------------------------------
ICON = partial(pill, x0=1.5, y0=46, x1=142.5, d=15.5, size=10)
BIG = partial(pill, x0=14.5, y0=233.5, x1=345.5, d=24, size=22)
CHANGE = partial(pill, x0=183.5, y0=238, x1=448.5, d=18.5, size=18)
REDRAWS = {
    "TITLE00.MPB": partial(pill, x0=1.5, y0=114.5, x1=332, d=24.5, size=22),
    "CHANGE01.MPB": CHANGE, "CHANGE10.MPB": CHANGE, "CHANGE20.MPB": CHANGE,
    "CHANGE00.MPB": bloody, "CHANGE11.MPB": bloody, "CHANGE21.MPB": bloody,
    "STAFF00.MPB": staff, "FICTION00.MPB": fiction, "OPTION02.MPB": options, "HELP00.MPB": help_bar,
    "PUZZLE00.MPB": puzzle_hud, "PUZZLEMODE0.MPB": partial(mode_menu, PUZZLE_ROWS),
    "TUTORIAL00.MPB": partial(mode_menu, TUTORIAL_ROWS), "NAME00.MPB": names, "EXFONT01.MPB": stage_names,
    **{f"{n}.MPB": partial(tutorial, n) for n in TUTORIAL},
    "PIC1.PNG": BIG, "SAVEDATA.PNG": ICON, "SYS.PNG": ICON, "SCORE.PNG": ICON,
    "PSP_GAME/PIC1.PNG": BIG, "PSP_GAME/ICON0.PNG": ICON,
}


def originals(names):
    """{name: bytes} straight from the checked disc: "PSP_GAME/..." is a disc file, the rest are DATA.DAT members."""
    source, = check_rom.check()
    out = {}
    with source.open("rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            if path[1:] in names or path == "/PSP_GAME/USRDIR/DATA.DAT":
                disc.seek(lba * 2048)
                out[path[1:]] = disc.read(size)

    def member(path, blob):
        name = path.split("/")[-1]
        if name in names and out.setdefault(name, blob) != blob:
            raise ValueError(f"{path}: two different pictures share this name")
        return blob

    archives.rebuild(out.pop("PSP_GAME/USRDIR/DATA.DAT"), member)
    return out


def original(name, data):
    """RGBA picture of an .MPB or .PNG file's bytes."""
    if name.endswith(".PNG"):
        return Image.open(io.BytesIO(data)).convert("RGBA")
    offset, = imy.blocks(data)
    w, h, bpp, _, palette, pixels = imy.decode(data[offset:])
    return imy.to_image(w, h, bpp, palette, pixels)


def draw(name, picture):
    english = picture.copy()
    REDRAWS[name](english)
    return english


def unique(rows):
    """(colours, inverse, counts) of np.unique(rows, axis=0) for RGBA rows, in the same order: one big-endian integer
    per row sorts far faster."""
    packed, where, count = np.unique(np.ascontiguousarray(rows).view(">u4")[:, 0], return_inverse=True, return_counts=True)
    return packed.astype(">u4").view("uint8").reshape(-1, 4), where, count


def fit_palette(before, after):
    """(palette [256 x RGBA], indices) for the English picture: every colour still in use keeps its place, changed
    pixels take the nearest one, and slots the Japanese text freed go to the worst-served new colours."""
    a, b = np.asarray(before).reshape(-1, 4), np.asarray(after).reshape(-1, 4)
    same = (a == b).all(1)
    palette = [tuple(map(int, c)) for c in unique(a[same])[0]]
    new, _, count = unique(b[~same])
    weigh = lambda c: np.concatenate([c[:, :3] * (c[:, 3:] / 255), c[:, 3:]], 1).astype(float)
    while len(palette) < 256 and len(new):
        error = ((weigh(new)[:, None] - weigh(np.array(palette or [(0, 0, 0, 0)]))[None]) ** 2).sum(2).min(1)
        if not error.max():
            break
        palette.append(tuple(map(int, new[(error * count).argmax()])))
    table = np.array(palette)
    colours, where, _ = unique(b)
    nearest = ((weigh(colours)[:, None] - weigh(table)[None]) ** 2).sum(2).argmin(1)
    return palette + [(0, 0, 0, 0)] * (256 - len(palette)), nearest[where.reshape(-1)].astype("uint8")


def shipped(name, before, after):
    """The picture as the console shows it, after the palette."""
    if name.endswith(".PNG") or name == "NAME00.MPB":  # true colour
        return after
    palette, indices = fit_palette(before, after)
    return Image.fromarray(np.array(palette, "uint8")[indices].reshape(after.height, after.width, 4))


@cache  # verify_build.py --fresh needs them twice: once to build, once to compare
def replacements():
    """{name: file bytes with the English picture} for every redraw."""
    data = originals(REDRAWS)
    with ProcessPoolExecutor(4) as pool:
        return dict(zip(data, pool.map(replace, data, data.values()), strict=True))


def replace(name, data):
    """The .MPB or .PNG file's bytes with the English picture."""
    before = original(name, data)
    after = draw(name, before)
    if name.endswith(".PNG"):
        out = io.BytesIO()
        after.convert(Image.open(io.BytesIO(data)).mode).save(out, "PNG", optimize=True)
        return out.getvalue()
    offset, = imy.blocks(data)
    if name == "NAME00.MPB":
        palette, pixels = b"", after.tobytes()
    else:
        colours, indices = fit_palette(before, after)
        palette, pixels = bytes(v for c in colours for v in c), indices.tobytes()
    tile = imy.tile_height(data)
    block = data[:offset] + imy.encode(data[offset:], palette, pixels, tile)
    imy.decode(block[offset:], tile)
    return block + bytes(-len(block) % 4)


def main(argv):
    check = "--check" in argv
    wanted = [n for n in REDRAWS if not (a := [x for x in argv if x != "--check"]) or Path(n).stem in a or n in a]
    (OUT / "sheets").mkdir(parents=True, exist_ok=True)
    data = originals(wanted)
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(partial(render, sheet=not check), wanted, [data[n] for n in wanted]):
            print(line)


def render(name, data, sheet):
    before = original(name, data)
    after = shipped(name, before, draw(name, before))
    assert after.size == before.size
    pair = [Image.alpha_composite(Image.new("RGBA", before.size, (96, 96, 96, 255)), i) for i in (before, after)]
    share = (np.asarray(ImageChops.difference(*pair))[..., :3].max(2) > 0).mean()  # colour under alpha 0 is invisible
    assert 0 < share < 0.6, f"{name}: {share:.0%} of the picture changed"
    flat = name.replace("/", "_").rsplit(".", 1)[0]
    after.save(OUT / f"{flat}.png")
    if sheet:
        ground = Image.new("RGBA", (before.width * 2 + 8, before.height), (96, 96, 96, 255))
        for x, picture in ((0, pair[0]), (before.width + 8, pair[1])):
            ground.paste(picture, (x, 0))
        ground.convert("RGB").save(OUT / "sheets" / f"{flat}.png")
    return f"{name}: {share:.1%} changed"


if __name__ == "__main__":
    main(sys.argv[1:])
