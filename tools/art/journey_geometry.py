"""Where everything solid is on the way from the lifeboat to the Monolith. The level's collision is written from this by
tools/scene/build_journey.py, and the ground is drawn from it by gen_shore.py, gen_abyss.py and gen_journey.py, so what
is seen is what is stood on. World pixels, y down, the seabed at 0."""

# ---- the Shore: the gully the spar has to cross
GULLY = (400, 480)
GULLY_FLOOR = 34
GULLY_LEDGE = (412, 13)
SHORE_SURFACE = [(24, 0), (200, 0), (200, -14), (240, -14), (240, 0), (320, 0), (360, -10), (400, -10), (400, 13), (412, 13), (412, 34),
                 (480, 34), (480, 0), (640, 0)]
BRIDGE = [(398, -10), (482, 0), (482, 6), (398, -4)]

CAVE_SURFACE = [(640, 14), (710, 14), (710, 0), (900, 0), (900, -12), (930, -12), (930, -22), (980, -22), (980, 0), (1420, 0)]

# ---- the hollow and what is under the seabed
HOLLOW = (2126, 2281)
HOLLOW_FLOOR = 48
PIVOT = (2214, 4)
BEAM_HALF = 66
GALLERY = (1640, 2018, 130)  # Left end, foot of the stairs, floor.
HALL = (1576, 2186, 240)
WEST_WALL = 1576
SHAFT = (2294, 2330)
INNER = (2202, 2380)
RAMP = ((2380, 240), (2640, 0))
HOLE = (2590, 2640)
BANK_TOP = -50  # The observation ledge, and the block behind the recess.
BLOCK = (2330, 2384)
BOTTOM = 330

# The seabed as someone walking over it all would find it. The pictures of the ground are drawn to this.
SURFACE = [(1420, 0), (1480, -10), (1540, -10), (1600, 0), (2126, 0), (2126, 48), (2281, 48), (2281, 0), (2330, 0), (2330, -50), (2384, -50),
           (2384, -25), (2404, -25), (2404, 0), (3004, 0), (3004, -14), (3036, -14), (3036, 0), (3584, 0), (3584, -14), (3612, -14), (3612, 0), (4520, 0)]

WEST = ([(0, -300), (24, -300)] + SHORE_SURFACE + CAVE_SURFACE + [(1480, -10), (1540, -10), (1600, 0), (2126, 0), (2126, 16), (2084, 16), (2058, 42),
        (1990, 64), (1576, 64), (1576, BOTTOM), (0, BOTTOM)])
MIDDLE = [(2126, 48), (2281, 48), (2281, 0), (2294, 0), (2294, 150), (2202, 150), (2202, 176), (2186, 176), (2186, 144), (1640, 144), (1640, 130),
          (2018, 130), (2018, 109), (2042, 109), (2042, 88), (2066, 88), (2066, 68), (2090, 68), (2090, 48)]
ROOF = [(2330, -50), (2384, -50), (2384, -25), (2404, -25), (2404, 0), (2590, 0), (2590, 6), (2572, 6), (2420, 142), (2420, 150), (2330, 150)]
EAST = [(1576, 240), (2380, 240), (2640, 0), (3004, 0), (3004, -14), (3036, -14), (3036, 0), (3584, 0), (3584, -14), (3612, -14), (3612, 0), (4520, 0),
        (4520, -300), (4544, -300), (4544, BOTTOM), (1576, BOTTOM)]
SOLIDS = {"Ground": WEST, "GroundMiddle": MIDDLE, "GroundRoof": ROOF, "GroundEast": EAST}

# One-way ledges, as (left, right, top).
LEDGES = {
    "Low": (2034, 2078, -18), "Mid": (2054, 2110, -38), "Shelf": (2078, 2142, -58),
    "PegLow": (2127, 2141, 28), "PegHigh": (2127, 2141, 8),
    "Observation": (2294, 2332, -50),
    "StairA": (1577, 1618, 152), "StairB": (1611, 1641, 174), "StairC": (1577, 1618, 196), "StairD": (1611, 1641, 218),
    "Lintel": (2588, 2618, 0),
}

# ---- the temple's water
STONES = [(1860, 104), (1624, 160), (1960, 226)]  # The middle of each turning stone.
BASINS = {"Drowned": (1700, 44), "Bowl": (1880, 44), "Well": (2110, 36)}  # Middle and width.
# Every length of channel, by the name of the water that runs in it.
CHANNELS = {
    "Spring": [(1984, 84), (1984, 98), (1870, 98)],
    "FirstDrowned": [(1860, 114), (1860, 160), (1706, 160), (1706, 202)],
    "FirstOn": [(1850, 98), (1626, 98), (1626, 150)],
    "SecondCrack": [(1614, 162), (1590, 162), (1580, 172)],
    "SecondDrowned": [(1634, 168), (1694, 168), (1694, 202)],
    "SecondOn": [(1624, 170), (1624, 186), (1960, 186), (1960, 216)],
    "ThirdBowl": [(1950, 212), (1896, 212), (1896, 220)],
    "ThirdCrack": [(1960, 236), (1960, 244), (1966, 252)],
    "ThirdWell": [(1970, 212), (2098, 212), (2098, 220)],
}

# ---- the procession
WALL = (2706, 2934)
GAP_X = 2854
WALKERS = [2744, 2772, 2800, 2828]
STANDS = [(2740, 0), (2980, 0), (2924, -36)]
PILLAR_X = 2901
SHELF_A = (2900, 2990, -36)
SEAL_X = 3044

# ---- the Monolith's image
PANELS = [(3864, -46), (3898, -46), (3932, -46)]
PANEL = 34


def inside(polygon, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            hit = not hit
    return hit


def solid(x, y):
    return any(inside(p, x, y) for p in SOLIDS.values())


def surface_y(points, x):
    best = points[-1][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 != x1 and x0 <= x < x1:
            best = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return best
