"""Checks the generated Shore art: one palette, feet that do not slide, and a drawn ground that is
where the collision is.

Usage: python tools/art/check_art.py
Exits non-zero on any failure.
"""

import math
import pathlib
import re
import sys

from PIL import Image

from gen_sailor import FRAME_H, FRAME_W, STEP
from gen_shore import GROUND_ROW
import journey_geometry as geometry
from palette import ALLOWED, rgba

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "project" / "assets" / "shore"
SCENE = ROOT / "project" / "scenes" / "level" / "shore.tscn"
UI_OUT = ROOT / "project" / "assets" / "ui"
# light.png is a light mask, not artwork: its values multiply the lantern colour.
JOURNEY_OUT = ROOT / "project" / "assets" / "journey"
JOURNEY_ARTWORK = sorted(path.stem for path in JOURNEY_OUT.glob("*.png"))
ARTWORK = ["sky", "clouds", "far", "glints", "flats", "bank", "terrain", "foreground", "fish", "boat", "sailor", "talisman", "tentacle", "ribs"]
REVEAL_OUT = ROOT / "project" / "assets" / "reveal"
# Not dagon_*_reach: those are data, how far each pixel lies from the ridge, for the reveal's shader (D119).
REVEAL_ARTWORK = ["monolith", "crossing_carving", "dagon_ridge", "ridge_water", "water_drop"] + [f"dagon_{part}{lit}" for part in ("body", "head", "crest", "arm", "shoulder") for lit in ("", "_lit")]
# The finished reference section, and the prologue. shaft.png is a light mask, like light.png.
CAVE_OUT = ROOT / "project" / "assets" / "cave"
CAVE_ARTWORK = ["cave_front", "cave_wall", "abyss_far", "ritual_far", "foreground_cave", "ritual_stones", "distant_shape", "ritual_watcher", "far_watcher", "canyon_figure", "ritual_ground"] + [f"ritual_kneeler_{i}" for i in range(1, 5)]
ABYSS_OUT = ROOT / "project" / "assets" / "abyss"
ABYSS_TILES = 4
ABYSS_ARTWORK = [f"abyss_ground_{i}" for i in range(ABYSS_TILES)] + ["abyss_far_plain", "abyss_escarpment", "abyss_slab", "abyss_stone", "abyss_canyon", "abyss_statues",
    "abyss_gate", "abyss_seal", "abyss_walker", "abyss_sailor", "abyss_trench", "abyss_trench_water", "abyss_trench_surge", "abyss_mural_lit", "abyss_mural_fragments",
    "abyss_tide"] + [f"abyss_{kind}_{n}" for kind in ("rock", "dust") for n in ("near", "mid", "far")] + [f"abyss_glyph{n}{lit}" for n in ("kneel", "eye", "wave") for lit in ("", "_lit")]
ABYSS_X0 = 1440
ABYSS_GROUND = range(1440, 4520)
ESCARPMENT_X0 = 700
PROLOGUE_OUT = ROOT / "project" / "assets" / "prologue"
# Not prologue_4_*: those are photographs of the Shore as the game lights it (project/tests/capture_opening.gd, D97),
# so their colours are the palette's under the game's tint and lantern, and are not the palette's own.
PROLOGUE_ARTWORK = ["prologue_1_raider", "prologue_2_escape", "prologue_3_drift", "prologue_1_lamp", "prologue_2_lamp", "prologue_2_boat", "prologue_2_oars_0", "prologue_2_oars_1", "prologue_3_boat", "ending_1_found", "ending_2_listen", "ending_3_shop", "ending_4_rising"]
CAVE_X0 = 600
CAVE_OPEN_GROUND = range(640, 1440)
IDLE_FRAMES = 8
WALK_FRAMES = 8
# Walkable columns between the feet of the side cliffs, and the space a figure stands in above them.
OPEN_GROUND = range(30, 615)
HEADROOM_ROWS = 30
# Weed and small stones may lie on the ground. A standing surface, such as the rock's top, may not.
DRESSING_ROWS = 3
ROCK_TOP = -14
ROCK_FLARE_COLUMNS = 3


def bottom_row_columns(sheet, frame, color):
    left = frame * FRAME_W
    return [x for x in range(FRAME_W) if sheet.getpixel((left + x, FRAME_H - 1)) == color]


def collision_polygon():
    text = SCENE.read_text()
    match = re.search(r'\[node name="Ground" type="CollisionPolygon2D".*?polygon = PackedVector2Array\(([^)]*)\)', text, re.S)
    numbers = [float(n) for n in match.group(1).split(",")]
    return list(zip(numbers[0::2], numbers[1::2]))


def collision_top(polygon, x):
    """The highest point of the collision at world x."""
    if x < 1576:
        polygon = geometry.WEST
    else:
        return geometry.surface_y(geometry.SURFACE, x)
    tops = []
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if min(x0, x1) <= x < max(x0, x1):
            tops.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return min(tops)


def check_surface(problems):
    """Compares the drawn ground with the scene's collision, column by column."""
    terrain = Image.open(OUT / "terrain.png").convert("RGBA")
    polygon = collision_polygon()
    near_rock = 0
    for x in OPEN_GROUND:
        top = collision_top(polygon, x + 0.5)
        surface = round(top) + GROUND_ROW
        if geometry.GULLY[0] <= x < geometry.GULLY[1]:
            # Down in the gully the far wall is drawn behind him, so only that its floor is there can be read.
            if any(terrain.getpixel((x, y))[3] == 0 for y in range(surface, terrain.height)):
                problems.append(f"gully column {x} has no floor at row {surface}")
            continue
        solid = [y for y in range(surface - HEADROOM_ROWS, terrain.height) if terrain.getpixel((x, y))[3] != 0]
        first = solid[0]
        if solid != list(range(first, terrain.height)):
            problems.append(f"terrain column {x} has a gap below row {first}")
        if top <= ROCK_TOP:
            if first != surface:
                problems.append(f"rock column {x} is drawn from row {first}, but its collision top is row {surface}")
            continue
        if any(collision_top(polygon, x + 0.5 + d) <= ROCK_TOP for d in range(-ROCK_FLARE_COLUMNS, ROCK_FLARE_COLUMNS + 1)):
            near_rock += 1
            continue
        if not surface - DRESSING_ROWS <= first <= surface + 1:
            problems.append(f"ground column {x} is drawn from row {first}, but its collision top is row {surface}")
    print(f"surface: compared {len(OPEN_GROUND)} columns with the collision in {SCENE.name}, {near_rock} of them beside the rock")


def check_cave_surface(problems):
    """The reference section's drawn ground against the collision, column by column, including its steps."""
    front = Image.open(CAVE_OUT / "cave_front.png").convert("RGBA")
    polygon = collision_polygon()
    checked = 0
    for x in CAVE_OPEN_GROUND:
        top = collision_top(polygon, x + 0.5)
        surface = round(top) + GROUND_ROW
        column = x - CAVE_X0
        solid = [y for y in range(surface - HEADROOM_ROWS, front.height) if front.getpixel((column, y))[3] != 0]
        # The roof hangs above the walkable space, so only the run of solid rows reaching the bottom counts.
        first = front.height
        while first - 1 >= surface - HEADROOM_ROWS and front.getpixel((column, first - 1))[3] != 0:
            first -= 1
        if not solid or first == front.height:
            problems.append(f"cave column {x} has no ground drawn")
            continue
        if not surface - DRESSING_ROWS <= first <= surface + 1:
            # The cave's jamb and steps stand on the ground: their faces are drawn, not walked on.
            above = [y for y in range(first, surface) if front.getpixel((column, y))[3] != 0]
            if first > surface + 1:
                problems.append(f"cave column {x} is drawn from row {first}, below its collision top at row {surface}")
            elif not above:
                problems.append(f"cave column {x} is drawn from row {first}, but its collision top is row {surface}")
        checked += 1
    print(f"cave surface: compared {checked} columns with the collision")


def clip_polygon(name):
    text = SCENE.read_text()
    match = re.search(r'\[node name="%s" type="Polygon2D" parent="\."\]\nclip_children = 1\npolygon = PackedVector2Array\(([^)]*)\)' % name, text)
    numbers = [float(n) for n in match.group(1).split(",")]
    return list(zip(numbers[0::2], numbers[1::2]))


def clip_sides(polygon, y):
    """Where the polygon's outline crosses world row y: its sides there, left to right."""
    xs = []
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if min(y0, y1) <= y < max(y0, y1):
            xs.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    return sorted(xs)


def check_clip_edges(problems):
    """The cave's interior and the Abyss's far view are drawn in clips. A side of a clip is a straight cut, so on every
    drawn row each side must lie under rock drawn in front of it: the Shore's cliff (terrain.png, to x = 640) or the
    cave's front (cave_front.png, from x = 600). CaveView's polygon is the one gen_cave.py draws its rock around."""
    import gen_cave

    terrain = Image.open(OUT / "terrain.png").convert("RGBA")
    front = Image.open(CAVE_OUT / "cave_front.png").convert("RGBA")

    def covered(x, row):
        x = math.floor(x)
        in_terrain = 0 <= x < terrain.width and terrain.getpixel((x, row))[3] != 0
        in_front = 0 <= x - CAVE_X0 < front.width and front.getpixel((x - CAVE_X0, row))[3] != 0
        return in_terrain or in_front

    cave = clip_polygon("CaveView")
    expected = [(float(x), float(y)) for x, y in gen_cave.cave_clip_polygon()]
    if cave != expected:
        problems.append("CaveView's polygon in shore.tscn is not gen_cave.cave_clip_polygon(): regenerate it")
    checked = 0
    for name, polygon, sides in (("CaveView", cave, (0, -1)), ("AbyssView", clip_polygon("AbyssView"), (0,))):
        for row in range(0, front.height):
            crossing = clip_sides(polygon, row - GROUND_ROW + 0.5)
            if len(crossing) < 2:
                continue
            for side in sides:
                x = crossing[side] + (0.5 if side == 0 else -0.5)
                checked += 1
                if not covered(x, row):
                    problems.append(f"{name}'s {'left' if side == 0 else 'right'} side shows at world x {x:.0f}, row {row}: nothing is drawn in front of it")
    # The Shore cliff's image ends at x = 640 in a straight column: the cave's front covers that joint on every row
    # above the floor, so the joint seen is the ragged one gen_cave.py draws.
    for row in range(0, GROUND_ROW):
        for x in (639, 640):
            if front.getpixel((x - CAVE_X0, row))[3] == 0:
                problems.append(f"the Shore cliff's straight end shows at world x {x}, row {row}")
    print(f"clip edges: {checked} row ends of CaveView and AbyssView, each under rock drawn in front; the cliff's end covered")


def check_abyss_surface(problems):
    """The Abyss's drawn ground against the collision, column by column: solid from the collision's top down, and
    nothing of the ground itself above it. Things that stand on the ground are drawn above it, and are counted."""
    tiles = [Image.open(ABYSS_OUT / f"abyss_ground_{i}.png").convert("RGBA") for i in range(ABYSS_TILES)]
    width = tiles[0].width
    polygon = collision_polygon()
    standing = 0
    for x in ABYSS_GROUND:
        surface = round(collision_top(polygon, x + 0.5)) + GROUND_ROW
        tile, column = tiles[(x - ABYSS_X0) // width], (x - ABYSS_X0) % width
        gaps = [y for y in range(surface, tile.height) if tile.getpixel((column, y))[3] == 0]
        if gaps:
            problems.append(f"abyss column {x} has no ground at row {gaps[0]}, below its collision top at row {surface}")
        if any(tile.getpixel((column, y))[3] != 0 for y in range(surface - DRESSING_ROWS - 1, surface - DRESSING_ROWS + 1)):
            standing += 1
    if standing > len(ABYSS_GROUND) // 3:
        problems.append(f"{standing} abyss columns are drawn above their collision top: more than what stands on the ground can explain")
    print(f"abyss surface: compared {len(ABYSS_GROUND)} columns with the collision, {standing} of them under something standing")


def scene_node(name, parent):
    text = SCENE.read_text()
    block = re.search(r'\[node name="%s" type="Polygon2D" parent="%s"\]\n(.*?)\n\n' % (name, parent), text, re.S).group(1)
    numbers = [float(n) for n in re.search(r"polygon = PackedVector2Array\(([^)]*)\)", block).group(1).split(",")]
    offset = re.search(r"position = Vector2\(([-0-9.]+), ([-0-9.]+)\)", block)
    ox, oy = (float(offset.group(1)), float(offset.group(2))) if offset else (0.0, 0.0)
    return [(x + ox, y + oy) for x, y in zip(numbers[0::2], numbers[1::2])]


def check_far_cliff(problems):
    """The far cliff carries two silhouettes that later milestones draw: the watcher must have its top to stand on
    and to drop behind, and the distant shape's foot must stay behind it, before it moves and after."""
    cliff = Image.open(ABYSS_OUT / "abyss_escarpment.png").convert("RGBA")

    def top(x):
        column = round(x) - ESCARPMENT_X0
        return next((y for y in range(cliff.height) if cliff.getpixel((column, y))[3] != 0), cliff.height) - GROUND_ROW

    watcher = scene_node("WatcherFar", "FarRidges")
    feet = max(y for _, y in watcher)
    for x in range(math.floor(min(x for x, _ in watcher)), math.ceil(max(x for x, _ in watcher)) + 1):
        if top(x) != feet:
            problems.append(f"the far cliff's top is at {top(x)} under the watcher at {x}, whose feet are at {feet:.0f}")
    shape = scene_node("DistantShape", "FarRidges")
    moved = re.search(r'NodePath\("FarRidges/DistantShape:position"\).*?"values": \[.*?Vector2\(([-0-9.]+), ([-0-9.]+)\)\]', SCENE.read_text(), re.S)
    moves = [(0.0, 0.0), (float(moved.group(1)) - (min(x for x, _ in shape)), float(moved.group(2)))]
    for dx, dy in moves:
        foot = max(y for _, y in shape) + dy
        for x in range(math.ceil(min(x for x, _ in shape) + dx), math.floor(max(x for x, _ in shape) + dx)):
            if top(x) > foot - 1:
                problems.append(f"the distant shape's foot shows above the far cliff at {x}")
                break
    print("far cliff: the watcher's footing and the distant shape's foot compared with the scene")


def sprite_position(name, parent):
    block = re.search(r'\[node name="%s" type="Sprite2D" parent="%s"\]\n(.*?)\n\n' % (name, re.escape(parent)), SCENE.read_text(), re.S).group(1)
    match = re.search(r"position = Vector2\(([-0-9.]+), ([-0-9.]+)\)", block)
    return round(float(match.group(1))), round(float(match.group(2)))


def opaque(image, x, y):
    return 0 <= x < image.width and 0 <= y < image.height and image.getpixel((x, y))[3] != 0


def check_ridge(problems):
    """The ridge is the creature's near shoulder before the reveal (D105). Over its left side and its top its edge is
    the body's own, so the line followed along it is the shoulder's as it rises (D116); it goes on below the walkway
    farther than the creature rises, so its cut foot never shows; and the water past the walkway covers its foot."""
    body = Image.open(REVEAL_OUT / "dagon_body.png").convert("RGBA")
    ridge = Image.open(REVEAL_OUT / "dagon_ridge.png").convert("RGBA")
    bx, by = sprite_position("Art", "Dagon/Body")
    rx, ry = sprite_position("Art", "Dagon/Ridge")
    crest = min(range(ridge.width), key=lambda c: next((r for r in range(ridge.height) if opaque(ridge, c, r)), ridge.height))
    for c in range(crest + 1):
        top = next((r for r in range(ridge.height) if opaque(ridge, c, r)), None)
        body_top = next((r for r in range(body.height) if opaque(body, c + rx - bx, r)), None)
        if top is None or top + ry != body_top + by:
            problems.append(f"the ridge's top at x {c + rx} is at {None if top is None else top + ry}, the body's at {body_top + by}")
            break
    for r in range(ridge.height):
        left = next((c for c in range(ridge.width) if opaque(ridge, c, r)), None)
        if left is None:
            continue
        body_left = next(c for c in range(body.width) if opaque(body, c, r + ry - by))
        if left + rx != body_left + bx:
            problems.append(f"the ridge's left edge at y {r + ry} is at {left + rx}, the body's at {body_left + bx}")
            break
    rise = 64
    if ry + ridge.height - 1 < rise:
        problems.append(f"the ridge ends {ry + ridge.height - 1} below the walkway; the creature rises {rise}")
    water = Image.open(REVEAL_OUT / "ridge_water.png").convert("RGBA")
    wx, wy = sprite_position("Shallows", "TrenchFront")
    dagon_x = 4700
    uncovered = [c + rx + dagon_x for c in range(ridge.width) if opaque(ridge, c, -1 - ry) and not opaque(water, c + rx + dagon_x - wx, -1 - wy)]
    if uncovered:
        problems.append(f"the ridge's foot shows past the water at {len(uncovered)} columns, from x {uncovered[0]}")
    # The body rises out of the same water across its whole width (D119), and below the waterline nothing of it shows,
    # down past the lowest the camera shows with its shake (limit_bottom 50, max_shake 8).
    left, right = bx + dagon_x, bx + dagon_x + body.width
    if wx > left or wx + water.width < right or wy + water.height < 58:
        problems.append(f"the water from x {wx} to {wx + water.width}, down to {wy + water.height}, does not stand before the whole body, {left} to {right}")
    if any(water.getpixel((x, y))[3] != 255 for y in range(water.height) for x in range(water.width)):
        problems.append("the water has clear pixels")
    print(f"ridge: its top over {crest + 1} columns and its left side over {ridge.height} rows are the body's; the water covers its foot and stands before the whole body")


def check_shoulder(problems):
    """The arm turns about a point on the body's outline (shoulder.SHOULDER, D107). Wherever, at any turn of the
    clip's, its drawing lies over the body's, the shoulder's drawing, the body's own pixels, lies over it, so the arm
    always comes out from under the body's outline and its root never shows (D120)."""
    import shoulder

    body = Image.open(REVEAL_OUT / "dagon_body.png").convert("RGBA")
    over = Image.open(REVEAL_OUT / "dagon_shoulder.png").convert("RGBA")
    arm = Image.open(REVEAL_OUT / "dagon_arm.png").convert("RGBA")
    bx, by = sprite_position("Art", "Dagon/Body")
    ox, oy = sprite_position("Art", "Dagon/Shoulder")
    ax, ay = sprite_position("Art", "Dagon/Arm")
    for y in range(over.height):
        for x in range(over.width):
            if over.getpixel((x, y))[3] and over.getpixel((x, y)) != body.getpixel((x + ox - bx, y + oy - by)):
                problems.append(f"the shoulder's pixel at ({x + ox}, {y + oy}) is not the body's")
                return
    cx, cy = shoulder.SHOULDER
    points = [(x + ax + 0.5, y + ay + 0.5) for y in range(arm.height) for x in range(arm.width) if arm.getpixel((x, y))[3]]
    turns = 0
    for step in range(0, 73):
        turn = shoulder.ARM_TURN[0] + (shoulder.ARM_TURN[1] - shoulder.ARM_TURN[0]) * step / 72
        c, s = math.cos(turn), math.sin(turn)
        open_ = 0
        for px, py in points:
            x = math.floor(cx + (px - cx) * c - (py - cy) * s)
            y = math.floor(cy + (px - cx) * s + (py - cy) * c)
            if opaque(body, x - bx, y - by) and not opaque(over, x - ox, y - oy):
                open_ += 1
        if open_:
            problems.append(f"turned {turn:.3f}, {open_} of the arm's pixels lie over the body and out from under the shoulder")
            return
        turns += 1
    print(f"shoulder: the body's own pixels; over the arm wherever it crosses the body, at {turns} turns from {shoulder.ARM_TURN[0]} to {shoulder.ARM_TURN[1]}")


def check_ritual(problems):
    """The four who kneel rest their knees on the crest the backdrop draws. When the clip bows them, four pixels down,
    whatever goes below the crest is behind the strip of ground laid before them, which is the backdrop's own pixels
    (D118), except over a standing stone, which comes down to the crest itself."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import gen_figures

    backdrop = Image.open(CAVE_OUT / "ritual_far.png").convert("RGBA")
    back_x, back_y = sprite_position("Backdrop", "RitualLayer")
    ground = Image.open(CAVE_OUT / "ritual_ground.png").convert("RGBA")
    gx, gy = sprite_position("Ground", "RitualLayer")
    for y in range(ground.height):
        for x in range(ground.width):
            if opaque(ground, x, y) and ground.getpixel((x, y)) != backdrop.getpixel((x + gx - back_x, y + gy - back_y)):
                problems.append(f"the ritual's ground strip differs from the backdrop at ({x + gx}, {y + gy})")
                return
    stones = [scene_node(n, "RitualLayer") for n in ("Stone1", "Stone2", "Stone3", "Stone4", "MarkStone")]
    on_stone = lambda x: any(min(px for px, _ in st) - 1 <= x <= max(px for px, _ in st) + 1 for st in stones)
    bob = 4
    for i in range(1, 5):
        image = Image.open(CAVE_OUT / f"ritual_kneeler_{i}.png").convert("RGBA")
        kx, ky = sprite_position("Drawn", f"RitualLayer/Figures/Kneeling/Figure{i}")
        crest = {x: gen_figures.crest(x) for x in range(kx, kx + image.width)}
        lit = {x: backdrop.getpixel((x - back_x, crest[x] - back_y)) for x in crest}
        if any(c not in (rgba("C3"), rgba("C4")) for c in lit.values()):
            problems.append(f"the crest under kneeler {i} is not where the backdrop draws it")
        _start, face_right = gen_figures.KNEELERS[i]
        knee = kx + (gen_figures.KNEE_COLUMN if face_right else image.width - 1 - gen_figures.KNEE_COLUMN)
        lowest = max(y for y in range(image.height) if opaque(image, knee - kx, y)) + ky
        if lowest != crest[knee] - 1:
            problems.append(f"kneeler {i}'s knee is at row {lowest}, the crest under it at {crest[knee]}")
        shown = [(x + kx, y + ky + bob) for y in range(image.height) for x in range(image.width) if opaque(image, x, y)]
        bare = [(x, y) for x, y in shown if y >= crest[x] and not on_stone(x) and not opaque(ground, x - gx, y - gy)]
        if bare:
            problems.append(f"bowing, kneeler {i} shows below the crest at {len(bare)} pixels, first {bare[0]}")
    print("ritual: the ground strip is the backdrop's; each kneeler's knee on the crest; bowing, nothing shows below it")


def main():
    problems = []
    for name in ARTWORK:
        image = Image.open(OUT / f"{name}.png").convert("RGBA")
        off_palette = {c for _, c in image.getcolors(1 << 24) if c[3] != 0 and c not in ALLOWED}
        if off_palette:
            problems.append(f"{name}.png has {len(off_palette)} colours outside the palette")
    # The font atlas is white by design: the theme colours it from the palette.
    for name in ["slider_grabber", "slider_grabber_focus"]:
        image = Image.open(UI_OUT / f"{name}.png").convert("RGBA")
        if {c for _, c in image.getcolors(1 << 24) if c[3] != 0} - ALLOWED:
            problems.append(f"{name}.png has colours outside the palette")
    for folder, names in ((CAVE_OUT, CAVE_ARTWORK), (ABYSS_OUT, ABYSS_ARTWORK), (PROLOGUE_OUT, PROLOGUE_ARTWORK), (REVEAL_OUT, REVEAL_ARTWORK), (JOURNEY_OUT, JOURNEY_ARTWORK)):
        for name in names:
            image = Image.open(folder / f"{name}.png").convert("RGBA")
            if {c for _, c in image.getcolors(1 << 24) if c[3] != 0} - ALLOWED:
                problems.append(f"{name}.png has colours outside the palette")
    print(f"palette: checked {len(ARTWORK) + len(CAVE_ARTWORK) + len(ABYSS_ARTWORK) + len(PROLOGUE_ARTWORK) + len(REVEAL_ARTWORK) + len(JOURNEY_ARTWORK) + 2} images against {len(ALLOWED)} colours")

    # Each foot's sole has its own colour, so its position can be read from the shipped pixels.
    sheet = Image.open(OUT / "sailor.png").convert("RGBA")
    for label, color, frames in (("near", rgba("E0"), (1, 2, 3)), ("far", rgba("C0"), (5, 6, 7))):
        positions = []
        for f in frames:
            columns = bottom_row_columns(sheet, IDLE_FRAMES + f, color)
            if not columns:
                problems.append(f"{label} foot is not on the ground in walk frame {f}")
                continue
            positions.append(columns[0])
        steps = [a - b for a, b in zip(positions, positions[1:])]
        print(f"{label} foot heel columns in frames {frames}: {positions}, back by {steps} px per frame")
        if any(step != STEP for step in steps):
            problems.append(f"{label} planted foot moves {steps}, expected {STEP} per frame")
    for f in range(WALK_FRAMES):
        left = (IDLE_FRAMES + f) * FRAME_W
        if not any(sheet.getpixel((left + x, FRAME_H - 1))[3] for x in range(FRAME_W)):
            problems.append(f"walk frame {f} has no foot on the ground")

    check_surface(problems)
    check_cave_surface(problems)
    check_clip_edges(problems)
    check_abyss_surface(problems)
    check_far_cliff(problems)
    check_ridge(problems)
    check_shoulder(problems)
    check_ritual(problems)

    for problem in problems:
        print(f"PROBLEM {problem}")
    print(f"CHECK_ART problems={len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
