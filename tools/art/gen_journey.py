"""Draws what the way's problems are made of: the wreck and its spar, the beam and its stones, the temple under the
seabed, the procession, and the Monolith's broken image. Same palette and helpers as the rest; every place comes from
journey_geometry.py, which is also what the level's collision is written from.

    underground.png   world space from (UNDER_X0, 0): the rock under the seabed, and the halls cut in it
    the rest          one thing each, placed by tools/scene/build_journey.py
"""

import math

from PIL import Image, ImageDraw

import journey_geometry as geo
from art_common import Noise, blank, hline, line, put, ramp
from palette import rgba

UNDER_X0 = 1300
UNDER_X1 = 2930
ROCK = ["C0", "E0", "E1", "E2", "E3"]
WALL = ["E0", "C1", "E1", "C2", "C3"]
STONE = ["E2", "E3", "E4", "E5", "C6", "C7"]
WOOD = ["W0", "W1", "W2", "W3", "W4"]


def polygon(img, points, color):
    ImageDraw.Draw(img).polygon([(round(x), round(y)) for x, y in points], fill=rgba(color))


def textured(size, points, names, level, seed, grain=1.2):
    """A piece of rock or timber filling a polygon: broad facets, its top edge lit and its foot dark."""
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon([(round(x), round(y)) for x, y in points], fill=255)
    noise = Noise(seed)
    img = blank(*size)
    for y in range(size[1]):
        for x in range(size[0]):
            if not mask.getpixel((x, y)):
                continue
            value = level + (noise(x / 9.0 + y / 14.0, y / 6.0) - 0.5) * grain
            if y == 0 or not mask.getpixel((x, y - 1)):
                value = level + 1.6
            elif y + 1 == size[1] or not mask.getpixel((x, y + 1)):
                value = level - 1.4
            put(img, x, y, ramp(names, value, x, y, 0.3))
    return img


# ---------------------------------------------------------------- the Shore


def spar():
    """The broken mast, 100 long, its foot at the bottom middle: iron-bound, with one yard still on it."""
    img = blank(26, 104)
    for y in range(2, 104):
        half = 2 if y < 34 else 3
        for x in range(13 - half, 13 + half):
            put(img, x, y, ramp(WOOD, 3.4 - 0.7 * (x - 13 + half) + (0.4 if (y * 7 + x) % 13 < 2 else 0), x, y, 0.2))
    for y in (20, 58, 86):
        hline(img, 10, 15, y, "E5")
        hline(img, 10, 15, y + 1, "E2")
    line(img, 3, 30, 22, 26, "W3")
    line(img, 3, 31, 22, 27, "W1")
    for x, y in ((11, 1), (12, 0), (14, 1), (13, 2)):
        put(img, x, y, "W4")
    return img


def wreck():
    """A corner of a deck, stove in and standing on its broken frames: something to climb."""
    img = blank(44, 34)
    for x, top in ((5, 5), (17, 4), (30, 4), (38, 5)):
        for y in range(top, 34):
            put(img, x, y, "W2")
            put(img, x + 1, y, "W1")
            put(img, x + 2, y, "W0")
    line(img, 6, 30, 30, 8, "W1")
    line(img, 6, 31, 30, 9, "W0")
    for y, names in ((0, "W4"), (1, "W3"), (2, "W2"), (3, "W1"), (4, "W0")):
        hline(img, 2 if y else 4, 41 if y != 3 else 38, y, names)
    for x in (12, 24, 35):
        put(img, x, 1, "W1")
        put(img, x, 2, "W0")
    return img


def timber():
    """A frame of the wreck still upright, with a worn notch at its head where a line has run."""
    img = blank(16, 60)
    for y in range(4, 60):
        lean = round(2 * math.sin(y / 30.0))
        for k, name in enumerate(("W3", "W2", "W2", "W1", "W0")):
            put(img, 5 + lean + k, y, name)
    for x, y, name in ((4, 4, "W4"), (5, 3, "W4"), (4, 5, "W3"), (10, 3, "W3"), (11, 2, "W4"), (11, 3, "W2"), (10, 4, "W2")):
        put(img, x, y, name)
    hline(img, 6, 9, 7, "E5")
    return img


def anchor():
    """An old anchor, its shank buried: one arm and its fluke stand out of the mud like a hook."""
    img = blank(30, 18)
    points = [(2, 17), (6, 12), (13, 8), (20, 8), (24, 11)]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for k, name in enumerate(("E5", "E4", "E2")):
            line(img, x0, y0 + k, x1, y1 + k, name)
    polygon(img, [(20, 9), (27, 3), (28, 12)], "E4")
    line(img, 20, 9, 27, 3, "C6")
    line(img, 27, 3, 28, 12, "E2")
    return img


def peg():
    """What holds the boat: a stake driven in ahead of her, with her stay made fast to it."""
    img = blank(9, 14)
    for y in range(14):
        lean = y // 5
        for k, name in enumerate(("W4", "W3", "W1")):
            put(img, 5 - lean + k, y, name)
    hline(img, 3, 7, 4, "W4")
    hline(img, 3, 7, 5, "W2")
    return img


def net():
    """A net grown stiff with weed, hung across the way into the cliff. Its foot is the image's foot."""
    img = blank(22, 60)
    noise = Noise(812)
    for y in range(60):
        sway = 2 * math.sin(y / 11.0)
        for x in range(22):
            across = (x + sway + y) % 7
            along = (x + sway - y) % 7
            if across < 1 or along < 1:
                put(img, x, y, "W4" if noise(x / 3.0, y / 3.0) > 0.6 else "W3")
            elif noise(x / 4.0, y / 5.0) > 0.7:
                put(img, x, y, "T2" if (x + y) % 3 else "T1")
    return img


def brass():
    """The fitting: a disc the size of his palm, pierced through with an eye above three waves."""
    img = blank(13, 13)
    for y in range(13):
        for x in range(13):
            d = math.hypot(x - 6, y - 6)
            if d <= 6.2:
                put(img, x, y, "A0" if d > 5 else "A1" if (x + y) < 13 else "W4")
    for x, y in ((3, 5), (4, 4), (5, 3), (6, 3), (7, 3), (8, 4), (9, 5), (8, 6), (7, 6), (5, 6), (4, 6), (3, 8), (4, 9), (5, 8), (6, 9), (7, 8), (8, 9), (9, 8)):
        put(img, x, y, "C0")
    return img


def pattern(color="A2", waves="A1"):
    """What light through the fitting throws: the eye, open, above the waves."""
    img = blank(28, 28)
    for x in range(28):
        t = (x - 13.5) / 12.0
        if abs(t) <= 1:
            lid = round(6 * (1 - t * t))
            for k in (0, 1):
                put(img, x, 9 - lid + k, color)
                put(img, x, 9 + lid - k, color)
    for y in range(28):
        for x in range(28):
            if math.hypot(x - 13.5, y - 9) < 2.6:
                put(img, x, y, color)
    for row in (19, 24):
        for x in range(2, 26):
            y = row + round(1.6 * math.sin(x * math.pi / 4.0))
            put(img, x, y, waves)
            put(img, x, y + 1, waves)
    return img


# ---------------------------------------------------------------- the hollow


def beam():
    """The great beam, a rib of something, dressed square. Cup marks along it where stones have stood."""
    width = geo.BEAM_HALF * 2
    img = textured((width, 9), [(0, 0), (width - 1, 0), (width - 1, 8), (0, 8)], STONE, 2.8, 821, 1.0)
    for at in (-44, -12, 22, 48):
        x = geo.BEAM_HALF + at
        hline(img, x - 5, x + 5, 0, "E2")
        hline(img, x - 4, x + 4, 1, "E3")
    return img


def pillar():
    height = geo.HOLLOW_FLOOR - geo.PIVOT[1] - 3
    return textured((26, height), [(9, 0), (16, 0), (22, height - 1), (3, height - 1)], STONE, 1.6, 822)


def boulder():
    return textured((18, 18), [(1, 11), (2, 4), (6, 1), (11, 1), (15, 4), (17, 10), (14, 16), (8, 17), (3, 15)], STONE, 3.0, 823, 1.6)


def sill():
    img = textured((20, 8), [(0, 0), (19, 0), (17, 7), (2, 7)], STONE, 2.0, 824)
    hline(img, 4, 15, 3, "T4")
    return img


def under_door():
    """The stone in the hollow's wall: a mouth, shut, with teeth."""
    img = textured((10, 33), [(0, 0), (9, 0), (9, 32), (0, 32)], STONE, 2.4, 825)
    for y in (12, 18):
        for x in range(10):
            put(img, x, y + (x // 2) % 2 * 2, "E0")
    hline(img, 0, 9, 16, "T4")
    return img


def parapet():
    """Cut stone along the ledge's far edge, with the beam on it as its makers meant it to lie: two stones at one end,
    that end borne down, and under the great ribs a mouth, open."""
    img = textured((46, 100), [(34, 0), (45, 0), (45, 99), (34, 99)], STONE, 2.2, 826)
    panel = textured((46, 40), [(0, 1), (33, 0), (34, 39), (1, 39)], STONE, 1.7, 827)
    img.alpha_composite(panel, (0, 60))
    line(img, 7, 72, 28, 82, "T4")
    line(img, 7, 73, 28, 83, "T4")
    for x, y in ((22, 76), (28, 79)):
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) < 4:
                    put(img, x + dx, y + dy, "C8")
    line(img, 17, 78, 14, 92, "E1")
    line(img, 17, 78, 20, 92, "E1")
    hline(img, 3, 31, 93, "T3")
    for k in range(4):
        line(img, 3 + k * 2, 70 - k, 2, 84, "E1")
    for x, y in ((3, 86), (4, 85), (5, 86), (3, 91), (4, 92), (5, 91), (2, 88), (2, 89), (6, 88), (6, 89)):
        put(img, x, y, "C8")
    return img


# ---------------------------------------------------------------- the temple


def _solid_mask():
    """What is solid under the seabed, from (UNDER_X0, 0)."""
    size = (UNDER_X1 - UNDER_X0, geo.BOTTOM)
    # A pixel is solid if its middle is: drawn at three times the size and read there.
    big = Image.new("L", (size[0] * 3, size[1] * 3), 0)
    draw = ImageDraw.Draw(big)
    for points in geo.SOLIDS.values():
        draw.polygon([((x - UNDER_X0) * 3, y * 3) for x, y in points], fill=255)
    return big.resize(size, Image.NEAREST)


def _carve_line(img, points, dx, cut="C0", lip="T3"):
    """A channel five pixels wide with its lips, along a line of points in the world."""
    middle = set()
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            middle.add((round(x0 + (x1 - x0) * i / steps) - dx, round(y0 + (y1 - y0) * i / steps)))
    grown = lambda r: {(x + ox, y + oy) for x, y in middle for ox in range(-r, r + 1) for oy in range(-r, r + 1)}
    inner = grown(1)
    for x, y in grown(2) - inner:
        put(img, x, y, lip)
    for x, y in inner:
        put(img, x, y, cut)


def kneeler(img, x, foot, color="C6", lip="T4", brass_color="A1", scale=1.0, facing=1):
    """One who kneels: back bent, arms out along the ground, a band at each wrist."""
    shape = [(-10, 0), (-11, -6), (-8, -12), (-2, -16), (3, -15), (6, -19), (11, -18), (12, -13), (8, -10), (5, -8), (13, -3), (17, -2), (17, 0)]
    polygon(img, [(x + facing * px * scale, foot + py * scale) for px, py in shape], color)
    hline(img, x - 9 if facing > 0 else x - 16, x + 16 if facing > 0 else x + 9, foot, lip)
    for k in (0, 1):
        put(img, round(x + facing * (12 + k) * scale), foot - 3, brass_color)
        put(img, round(x + facing * (12 + k) * scale), foot - 2, brass_color)


def stander(img, x, foot, facing, color="C7", brass_color="A1"):
    shape = [(-5, 0), (-6, -14), (-5, -25), (-2, -28), (-3, -34), (0, -37), (4, -36), (6, -32), (3, -28), (5, -25), (13, -20), (13, -18), (5, -20), (6, -10), (6, 0)]
    polygon(img, [(x + facing * px, foot + py) for px, py in shape], color)
    for k in (0, 1):
        put(img, x + facing * 11, foot - 20 + k, brass_color)
    hline(img, x - 6, x + 6, foot, "T4")


def mouth(img, x, y):
    """A carved mouth over a basin, where the channel empties."""
    polygon(img, [(x - 13, y - 9), (x + 13, y - 9), (x + 10, y + 5), (x - 10, y + 5)], "E4")
    polygon(img, [(x - 8, y - 4), (x + 8, y - 4), (x + 5, y + 4), (x - 5, y + 4)], "C0")
    for k in range(-6, 7, 4):
        put(img, x + k, y - 3, "C7")
        put(img, x + k, y - 2, "C6")
    put(img, x - 7, y - 7, "T4")
    put(img, x + 7, y - 7, "T4")


def underground():
    solid = _solid_mask()
    noise = Noise(831)
    stone = Noise(832)
    width, height = solid.size
    img = blank(width, height)
    get = lambda x, y: solid.getpixel((min(max(x, 0), width - 1), min(max(y, 0), height - 1))) != 0
    for col in range(width):
        x = UNDER_X0 + col
        for y in range(height):
            if get(col, y):
                if y < 50:
                    continue
                strata = noise(x / 37.0, y / 6.0)
                value = 1.3 + (strata - 0.5) * 1.5 + (0.5 if noise.fractal(x / 15.0, y / 12.0, 2) > 0.6 else 0) - (y - 50) * 0.002
                if not get(col, y - 1) and y > 0:
                    value = 4.0
                    put(img, col, y, "E5" if noise(x / 7.0, 3.0) > 0.4 else "E4")
                    continue
                if not get(col, y - 2):
                    value = 3.4
                elif not get(col - 1, y) or not get(col + 1, y):
                    value = 2.8
                elif not get(col, y + 1):
                    value = 0.4
                put(img, col, y, ramp(ROCK, value, x, y, 0.3))
                continue
            # Cut stone, in courses. Only what was built has them: the way in and the way up are plain rock.
            built = 1560 < x < 2400 and y > 64
            value = 1.9 + (stone(x / 19.0, y / 15.0) - 0.5) * 1.3
            if built:
                course = y // 13
                joint = (x + (course % 2) * 15 + 5 * (course % 3)) % 31
                if y % 13 == 0 or joint == 0:
                    value -= 1.2
                elif y % 13 == 1:
                    value += 0.5
            put(img, col, y, ramp(WALL, value, x, y, 0.3))
    at = lambda x: x - UNDER_X0
    # Columns of the hall and of the gallery over it, each a bundle of ribs.
    for x, top, foot in ((1660, 144, 240), (1760, 144, 240), (1830, 144, 240), (2030, 144, 240), (1700, 64, 130), (1800, 64, 130), (1920, 64, 130)):
        for y in range(top, foot):
            for k in range(-5, 6):
                shade = 2.0 + 0.9 * math.cos((k + 1) * 0.9) + 0.6 * (k / 5.0)
                put(img, at(x) + k, y, ramp(["C0", "E1", "E2", "E3", "E4"], shade - (0.8 if y - top < 5 else 0), x + k, y, 0.3))
        hline(img, at(x) - 8, at(x) + 8, foot - 4, "E4")
        for y in range(foot - 3, foot):
            hline(img, at(x) - 8, at(x) + 8, y, "E2")
        hline(img, at(x) - 8, at(x) + 8, top + 4, "E3")
    # The channels, cut in the wall and lipped, so that where each goes can be followed from the gallery's end.
    for name, points in geo.CHANNELS.items():
        _carve_line(img, points, UNDER_X0)
    # One channel goes over another on a little arch.
    for x in range(1684, 1717):
        for y in range(181, 192):
            put(img, at(x), y, "E4" if y in (181, 191) else "E0" if 184 <= y <= 188 else "E3")
    # The basins, and over each its mouth.
    left, span = geo.BASINS["Drowned"]
    polygon(img, [(at(left - 24), 202), (at(left + 24), 202), (at(left + 24), 239), (at(left - 24), 239)], "E3")
    polygon(img, [(at(left - 21), 204), (at(left + 21), 204), (at(left + 21), 238), (at(left - 21), 238)], "C0")
    _drowned_carving(img, at(left), 236)
    mouth(img, at(1700), 194)
    left, span = geo.BASINS["Bowl"]
    polygon(img, [(at(left - 24), 220), (at(left + 24), 220), (at(left + 17), 239), (at(left - 17), 239)], "E3")
    polygon(img, [(at(left - 21), 221), (at(left + 21), 221), (at(left + 15), 237), (at(left - 15), 237)], "C0")
    line(img, at(left - 24), 220, at(left - 17), 239, "E5")
    kneeler(img, at(left - 10), 214, scale=0.7)
    kneeler(img, at(left + 14), 214, scale=0.7, facing=-1)
    left, span = geo.BASINS["Well"]
    polygon(img, [(at(left - 20), 172), (at(left + 20), 172), (at(left + 20), 239), (at(left - 20), 239)], "E3")
    polygon(img, [(at(left - 17), 175), (at(left + 17), 175), (at(left + 17), 238), (at(left - 17), 238)], "C0")
    mouth(img, at(left), 164)
    # From the well's head a chain goes to the inner door.
    for x in range(left + 20, 2186, 4):
        put(img, at(x), 170, "E5")
        put(img, at(x) + 1, 171, "E3")
    # The spring: a face in the gallery's end wall.
    mouth(img, at(1984), 78)
    # The inner gallery: those who kneel, their wrists banded, all toward the water; and one who stands, toward them.
    polygon(img, [(at(2206), 170), (at(2290), 170), (at(2290), 236), (at(2206), 236)], "E2")
    hline(img, at(2206), at(2290), 170, "E4")
    hline(img, at(2206), at(2290), 236, "E0")
    for x in (2220, 2241):
        kneeler(img, at(x), 228, scale=0.8)
    stander(img, at(2267), 228, -1)
    for x in range(2274, 2290):
        y = 222 + round(1.5 * math.sin(x))
        line(img, at(x), y, at(x), 232, "T2")
        put(img, at(x), y, "T4")
    # The second slab, against the gallery's end.
    slab = textured((22, 28), [(2, 27), (0, 6), (5, 0), (16, 0), (21, 6), (19, 27)], STONE, 2.6, 834)
    polygon(slab, [(4, 20), (4, 17), (8, 17), (10, 12), (13, 9), (16, 9), (17, 12), (14, 14), (12, 16), (10, 20)], "T4")
    img.alpha_composite(slab, (at(2345), 212))
    # Nothing under the seabed is drawn over what is above it.
    for x in range(at(2281), at(2294)):
        for y in range(0, 50):
            img.putpixel((x, y), (0, 0, 0, 0))
    return img


def _drowned_carving(img, x, foot):
    """On the drowned basin's floor: a weight hung in a well, water under it, and a door standing up."""
    for k in range(-17, -6):
        put(img, x + k, foot, "T4")
    line(img, x - 17, foot, x - 17, foot - 22, "C6")
    line(img, x - 7, foot, x - 7, foot - 22, "C6")
    for y in range(foot - 9, foot):
        hline(img, x - 16, x - 8, y, "T3")
    polygon(img, [(x - 15, foot - 15), (x - 9, foot - 15), (x - 9, foot - 10), (x - 15, foot - 10)], "C8")
    line(img, x - 12, foot - 15, x - 12, foot - 25, "C6")
    line(img, x - 12, foot - 25, x + 10, foot - 25, "C6")
    polygon(img, [(x + 6, foot - 24), (x + 14, foot - 24), (x + 14, foot - 13), (x + 6, foot - 13)], "C8")
    line(img, x + 4, foot - 24, x + 4, foot, "T4")
    line(img, x + 16, foot - 24, x + 16, foot, "T4")


def turning_stone(index):
    """A round stone with a channel cut through it, in as many frames as it has ways to lie. Its water always comes in
    at the same side; where the cut leads out is where the water goes."""
    ways = [
        [((21, 8), (11, 8), (11, 21)), ((21, 8), (0, 8))],
        [((13, 0), (13, 9), (0, 13)), ((12, 0), (12, 18), (21, 18)), ((11, 0), (11, 21))],
        [((11, 0), (11, 8), (0, 8)), ((11, 0), (11, 21)), ((11, 0), (11, 8), (21, 8))],
    ][index]
    sheet = blank(22 * len(ways), 22)
    for i, way in enumerate(ways):
        disc = textured((22, 22), [(11 + 10 * math.cos(a * math.pi / 12), 11 + 10 * math.sin(a * math.pi / 12)) for a in range(24)], STONE, 2.9, 840 + index)
        for (x0, y0), (x1, y1) in zip(way, way[1:]):
            for k in (-2, 2):
                if x0 == x1:
                    line(disc, x0 + k, y0, x1 + k, y1, "C7")
                else:
                    line(disc, x0, y0 + k, x1, y1 + k, "C7")
        for (x0, y0), (x1, y1) in zip(way, way[1:]):
            for k in (-1, 0, 1):
                line(disc, x0 + (k if x0 == x1 else 0), y0 + (k if x0 != x1 else 0), x1 + (k if x0 == x1 else 0), y1 + (k if x0 != x1 else 0), "C0")
        sheet.paste(disc, (i * 22, 0))
    return sheet


def weight():
    img = blank(24, 62)
    for y in range(0, 40, 3):
        put(img, 11, y, "E5")
        put(img, 12, y + 1, "E3")
    img.alpha_composite(textured((24, 22), [(3, 2), (20, 2), (23, 20), (0, 20)], STONE, 3.0, 851), (0, 40))
    hline(img, 6, 17, 50, "T4")
    return img


def lid():
    """A stone cover, high enough to hide what is cut over the bowl."""
    img = textured((48, 24), [(0, 23), (3, 9), (12, 1), (35, 1), (44, 9), (47, 23)], STONE, 2.3, 852)
    hline(img, 4, 43, 18, "E1")
    return img


def inner_door():
    img = textured((12, 64), [(0, 0), (11, 0), (11, 63), (0, 63)], STONE, 2.5, 853)
    for y in (20, 26, 32):
        for x in range(12):
            put(img, x, y + round(1.2 * math.sin(x)), "T4")
    return img


def lift():
    img = textured((36, 8), [(0, 0), (35, 0), (33, 7), (2, 7)], STONE, 2.7, 854)
    hline(img, 8, 27, 3, "T4")
    return img


# ---------------------------------------------------------------- the procession


def relief():
    """The long wall and what is cut in it, but for those who walk, who are the scene's to move. World x from
    WALL[0] - 6, its foot on the ground."""
    left, right = geo.WALL
    width, height = right - left + 12, 66
    top = [(0, 16), (12, 8), (40, 10), (90, 2), (140, 5), (190, 0), (width - 14, 6), (width - 1, 14)]
    img = textured((width, height), top + [(width - 1, height - 1), (0, height - 1)], ["E0", "E1", "E2", "E3", "E4"], 1.9, 861, 0.9)
    at = lambda x: round(x - left + 6)
    foot = height - 5
    hline(img, 8, width - 40, foot + 1, "E4")
    # The empty place: dressed smooth, a man's height, and nothing in it.
    gap = at(geo.GAP_X)
    polygon(img, [(gap - 11, foot), (gap - 11, foot - 36), (gap - 6, foot - 42), (gap + 6, foot - 42), (gap + 11, foot - 36), (gap + 11, foot)], "C5")
    for y in range(foot - 40, foot):
        put(img, gap - 11, y if y > foot - 36 else foot - 36, "E0")
    line(img, gap - 11, foot - 36, gap - 6, foot - 42, "E0")
    hline(img, gap - 6, gap + 6, foot - 42, "E0")
    line(img, gap + 6, foot - 42, gap + 11, foot - 36, "E0")
    # The water they walk to, and what reaches out of it.
    for x in range(gap + 22, width - 6):
        for k, base in enumerate((foot - 12, foot - 5)):
            y = base + round(1.8 * math.sin(x / 2.4 + k))
            put(img, x, y, "T4")
            put(img, x, y + 1, "T3")
    arm = [(gap + 62, foot - 10), (gap + 60, foot - 24), (gap + 50, foot - 34), (gap + 38, foot - 34), (gap + 32, foot - 28), (gap + 36, foot - 24)]
    for (x0, y0), (x1, y1) in zip(arm, arm[1:]):
        for k, name in enumerate(("T4", "T3", "T3", "E1")):
            line(img, x0 + k, y0 + k, x1 + k, y1 + k, name)
    return img


def walkers():
    """One of the procession in three frames: two strides, and on its knees. All face the water, to the right."""
    sheet = blank(28 * 3, 40)
    for i in range(3):
        part = blank(28, 40)
        if i == 2:
            kneeler(part, 11, 39, color="E5", scale=0.9)
        else:
            legs = [(7, 39), (9, 28), (17, 28), (15, 39)] if i == 0 else [(4, 39), (9, 28), (17, 28), (20, 39), (16, 39), (13, 31), (8, 39)]
            polygon(part, legs, "E4")
            polygon(part, [(8, 30), (8, 16), (11, 11), (15, 11), (18, 17), (18, 30)], "E5")
            polygon(part, [(12, 11), (12, 5), (15, 2), (19, 4), (20, 8), (17, 11)], "E5")
            line(part, 16, 16, 23, 21, "E5")
            line(part, 16, 17, 23, 22, "E4")
            put(part, 22, 20, "A1")
            put(part, 22, 21, "A1")
            line(part, 8, 16, 8, 30, "C6")
            line(part, 12, 5, 15, 2, "C6")
        sheet.paste(part, (i * 28, 0))
    return sheet


SAILOR = [(9, 39), (10, 24), (9, 16), (12, 11), (11, 9), (10, 4), (13, 1), (18, 1), (22, 4), (18, 5), (18, 9), (16, 11), (19, 16), (27, 17), (27, 19), (19, 19), (19, 26), (22, 39), (17, 39), (15, 28), (13, 39)]
LANTERN = [(25, 19), (30, 19), (30, 26), (25, 26)]


def sailor(cut=False):
    """His own shape as the light throws it, facing right, the lantern's frame held out. And as the wall keeps it."""
    img = blank(34, 40)
    for points in (SAILOR, LANTERN):
        polygon(img, points, "C0")
    if cut:
        for y in range(40):
            for x in range(34):
                if img.getpixel((x, y))[3] and (y == 39 or not img.getpixel((x, y + 1))[3]):
                    put(img, x, y, "T4")
    return img


def broken_pillar(shadow=False):
    size = (18, 50)
    points = [(3, 49), (4, 8), (8, 0), (11, 5), (14, 3), (15, 49)]
    if shadow:
        img = blank(*size)
        polygon(img, points, "C0")
        return img
    return textured(size, points, STONE, 1.9, 871)


def light_stand():
    img = textured((16, 14), [(1, 0), (14, 0), (11, 4), (12, 13), (3, 13), (4, 4)], STONE, 2.6, 872)
    hline(img, 4, 11, 1, "E0")
    return img


def lamp():
    img = blank(12, 14)
    polygon(img, [(2, 3), (9, 3), (9, 12), (2, 12)], "A0")
    polygon(img, [(4, 5), (7, 5), (7, 10), (4, 10)], "A3")
    hline(img, 2, 9, 2, "E5")
    hline(img, 4, 7, 0, "E4")
    line(img, 1, 3, 1, 12, "A1")
    return img


# ---------------------------------------------------------------- the Monolith's image


def panel(index, lit=False):
    """One square of the broken image, lying as it should. The water is a broad cut along it, the line of sight a row of
    points above. The middle one's figure hangs head down, as things are in water: only its lines say how it lies."""
    size = geo.PANEL
    img = textured((size, size), [(0, 0), (size - 1, 0), (size - 1, size - 1), (0, size - 1)], STONE, 1.5, 880 + index, 0.8)
    water, wave, sight, figure = ("T4", "C9", "C9", "C8") if lit else ("T3", "T4", "C7", "C6")
    if lit:
        img = blank(size, size)
    low, high = 28, 6
    for x in range(size):
        if index == 2 and x > 25:
            break
        for k in range(-2, 3):
            put(img, x, low + k, water if abs(k) < 2 else "C0")
        put(img, x, low + round(math.sin(x * math.pi / 4)), wave)
    start, end = (17, size) if index == 0 else (0, size) if index == 1 else (0, 9)
    for x in range(start, end):
        if x % 4 < 2:
            put(img, x, high, sight)
            put(img, x, high + 1, sight)
    if index == 0:
        shape = [(4, 24), (3, 18), (6, 12), (11, 10), (12, 5), (17, 4), (18, 8), (15, 11), (13, 14), (20, 20), (20, 24)]
        polygon(img, shape, figure)
    elif index == 1:
        # Head down.
        shape = [(12, 9), (22, 9), (21, 16), (19, 19), (20, 23), (17, 25), (14, 23), (15, 19), (13, 16)]
        polygon(img, shape, figure)
        line(img, 21, 14, 27, 19, figure)
        line(img, 12, 14, 7, 19, figure)
    else:
        for x in range(8, 31):
            t = (x - 19) / 11.0
            lift = round(7 * (1 - t * t)) if abs(t) <= 1 else 0
            for k in (0, 1):
                put(img, x, 12 - lift + k, figure)
                put(img, x, 12 + lift - k, figure)
        polygon(img, [(17, 9), (21, 9), (22, 12), (21, 15), (17, 15), (16, 12)], figure)
        line(img, 25, 28, 28, 21, water)
        line(img, 26, 28, 29, 21, water)
    if not lit:
        for k in range(size):
            put(img, k, 0, "E5")
            put(img, 0, k, "E4")
            put(img, k, size - 1, "E0")
            put(img, size - 1, k, "E0")
    return img


def source():
    """Where the water comes to the first panel from: a channel in the stone, that does not turn."""
    img = blank(14, 9)
    for x in range(14):
        for k in range(9):
            put(img, x, k, "E3" if k in (0, 8) else "C0" if k in (1, 7) else "T3")
        put(img, x, 4 + round(math.sin(x * math.pi / 4)), "T4")
    return img


def pictures():
    result = {
        "spar": spar(), "wreck": wreck(), "timber": timber(), "anchor": anchor(), "peg": peg(), "net": net(), "brass": brass(),
        "pattern": pattern(), "cave_eye": pattern("C9", "T4"),
        "beam": beam(), "pillar": pillar(), "boulder": boulder(), "sill": sill(), "under_door": under_door(), "parapet": parapet(),
        "underground": underground(), "weight": weight(), "lid": lid(), "inner_door": inner_door(), "lift": lift(),
        "relief": relief(), "walkers": walkers(), "sailor_shadow": sailor(), "sailor_cut": sailor(True), "broken_pillar": broken_pillar(),
        "pillar_shadow": broken_pillar(True), "light_stand": light_stand(), "lamp": lamp(), "panel_source": source(),
    }
    for i in range(3):
        result[f"turning_stone_{i}"] = turning_stone(i)
        result[f"panel_{i}"] = panel(i)
        result[f"panel_{i}_lit"] = panel(i, True)
    return result
