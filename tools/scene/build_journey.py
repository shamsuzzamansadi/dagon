"""Writes the way's problems into the level: one scene for each under project/scenes/level/journey/, and into shore.tscn
their instances, the collision of the ground, and what tells the GameDirector about them. Every place comes from
tools/art/journey_geometry.py. Running it again changes nothing.

Usage: python tools/scene/build_journey.py
"""

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import journey_geometry as geo  # noqa: E402
from scene_edit import Scene  # noqa: E402

LEVEL = ROOT / "project" / "scenes" / "level"
OUT = LEVEL / "journey"
UNDER_X0 = 1300

TEAL = "Color(0.29, 0.478, 0.447, 1)"
DEEP = "Color(0.11, 0.227, 0.251, 1)"
SOUNDS = {
    "creak": "effects/gate_open.ogg", "fall": "effects/slab_fall.ogg", "accept": "effects/stone_accept.ogg", "reject": "effects/stone_reject.ogg",
    "gate": "effects/gate_open.ogg", "rock": "effects/rock_fall_1.ogg", "surge": "effects/water_surge.ogg",
}


def num(v):
    return "%g" % round(v, 3)


def vec(x, y):
    return f"Vector2({num(x)}, {num(y)})"


def points(values):
    return "PackedVector2Array(" + ", ".join(f"{num(x)}, {num(y)}" for x, y in values) + ")"


def rect(x0, y0, x1, y1):
    return points([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


class Section:
    """A scene of its own, written from nothing each time."""

    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        self.ext, self.sub, self.nodes = {}, {}, []

    def texture(self, name):
        self.ext[f"t_{name}"] = f'[ext_resource type="Texture2D" path="res://assets/journey/{name}.png" id="t_{name}"]'
        return f'ExtResource("t_{name}")'

    def stream(self, name):
        self.ext[f"a_{name}"] = f'[ext_resource type="AudioStream" path="res://assets/audio/{SOUNDS[name]}" id="a_{name}"]'
        return f'ExtResource("a_{name}")'

    def box(self, w, h):
        rid = f"box_{num(w)}x{num(h)}".replace(".", "_")
        self.sub[rid] = f'[sub_resource type="RectangleShape2D" id="{rid}"]\nsize = {vec(w, h)}'
        return f'SubResource("{rid}")'

    def node(self, name, kind, parent=".", **props):
        lines = [f'[node name="{name}" type="{kind}" parent="{parent}"]']
        lines += [f"{key} = {value}" for key, value in props.items()]
        self.nodes.append("\n".join(lines))

    def sprite(self, name, texture, x, y, parent=".", **props):
        self.node(name, "Sprite2D", parent, position=vec(x, y), texture=self.texture(texture), centered="false", **props)

    def body(self, name, x, y, parent=".", kind="StaticBody2D", **props):
        self.node(name, kind, parent, position=vec(x, y), collision_layer=1, collision_mask=0, **props)

    def block(self, parent, x0, y0, x1, y1, name="Shape", **props):
        self.node(name, "CollisionPolygon2D", parent, polygon=rect(x0, y0, x1, y1), **props)

    def use(self, name, x, y, ident, prompt=None, line=None, size=(16, 12), parent=".", **props):
        if prompt:
            props["prompt"] = f'"{prompt}"'
        if line:
            props["line_id"] = f'&"{line}"'
        self.node(name, "Interactable", parent, position=vec(x, y), collision_layer=4, collision_mask=0, monitoring="false", interaction_id=f'&"{ident}"', **props)
        path = name if parent == "." else f"{parent}/{name}"
        self.node("Shape", "CollisionShape2D", path, shape=self.box(*size))

    def sound(self, name, stream, x, y, **props):
        self.node(name, "AudioStreamPlayer2D", ".", position=vec(x, y), stream=self.stream(stream), bus='&"Effects"', **props)

    def save(self):
        parts = ["[gd_scene format=3]"] + ["\n".join(self.ext.values())] + list(self.sub.values())
        parts += [f'[node name="{self.name}" type="{self.kind}"]'] + self.nodes
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{snake(self.name)}.tscn").write_text("\n\n".join(p for p in parts if p) + "\n")


def snake(name):
    return re.sub(r"(?<!^)([A-Z])", r"_\1", name).lower()


def salvage():
    s = Section("Salvage", "SalvageSite")
    s.sprite("Wreck", "wreck", 334, -34)
    s.sprite("Timber", "timber", 254, -58)
    s.sprite("Anchor", "anchor", 304, -15)
    s.node("Hull", "Node2D")
    s.node("Boat", "Sprite2D", "Hull", position=vec(40, -43), texture='ExtResource("boat")', centered="false")
    s.ext["boat"] = '[ext_resource type="Texture2D" path="res://assets/shore/boat.png" id="boat"]'
    s.node("Peg", "Node2D")
    s.sprite("Drawn", "peg", 176, -13, "Peg")
    s.node("Stay", "Line2D", "Peg", points=points([(147, -30), (180, -9)]), width="1.0", default_color="Color(0.584, 0.502, 0.412, 1)")
    s.node("Line", "Line2D", points=points([(147, -30), (262, -52), (385, -106)]), width="1.0", default_color="Color(0.584, 0.502, 0.412, 1)")
    s.node("Spar", "Node2D", position=vec(389, -11))
    s.sprite("Drawn", "spar", -13, -103, "Spar")
    s.body("WreckTop", 0, 0)
    s.block("WreckTop", 336, -34, 374, -30, one_way_collision="true")
    s.body("Bridge", 0, 0)
    s.node("Shape", "CollisionPolygon2D", "Bridge", polygon=points(geo.BRIDGE))
    s.use("Chock", 184, -12, "chock", "Knock out the peg")
    s.use("LeadHigh", 262, -14, "lead_high", "Lead the line over the timber")
    s.use("LeadLow", 322, -12, "lead_low", "Lead the line under the anchor")
    s.use("TieFoot", 386, -20, "tie_foot", "Make the line fast at the foot")
    s.use("TieHead", 358, -64, "tie_head", "Haul the line up to the head", size=(24, 8))
    s.body("Net", 612, 0)
    s.block("Net", -3, -90, 5, 0)
    s.node("Drawn", "Node2D", "Net", position=vec(0, 0))
    s.sprite("Art", "net", -10, -60, "Net/Drawn")
    s.use("Brass", 603, -6, "brass", "Pull the brass loose", "shore.talisman")
    s.sprite("Drawn", "brass", -4, -4, "Brass", light_mask=2)
    s.node("Pattern", "Node2D", visible="false", modulate="Color(1, 1, 1, 0.5)")
    s.sprite("Art", "pattern", -14, -14, "Pattern", light_mask=2)
    s.node("CaveEye", "Node2D", visible="false", position=vec(830, -34))
    s.sprite("Art", "cave_eye", -14, -14, "CaveEye", light_mask=2)
    s.sound("Creak", "creak", 330, -20, volume_db="-14.0", pitch_scale="1.7")
    s.sound("Fall", "fall", 420, -10)
    s.sound("EyeSound", "accept", 830, -30, volume_db="-6.0")
    s.save()


def balance():
    s = Section("Balance", "SeabedBalance")
    px, py = geo.PIVOT
    s.sprite("Pillar", "pillar", px - 13, py + 3)
    s.node("Sill", "Node2D")
    s.sprite("Drawn", "sill", 2258, 42, "Sill")
    s.body("Beam", px, py, kind="AnimatableBody2D", rotation="0.53")
    half = geo.BEAM_HALF
    s.block("Beam", -half, -4, half, 4)
    s.sprite("Drawn", "beam", -half, -4, "Beam")
    for name, x, y in (("NearStone", 2133, -66), ("FarStone", 2304, -58)):
        s.node(name, "Node2D", position=vec(x, y))
        s.sprite("Drawn", "boulder", -9, -9, name)
        s.use("Push", 0, -4, snake(name), "Push the stone off", size=(14, 14), parent=name)
    s.body("Door", 2122, 0)
    s.block("Door", -4, 14, 4, 49)
    s.sprite("Drawn", "under_door", -5, 0, "Door", offset=vec(0, 16))
    s.node("Rising", "Polygon2D", visible="false", color="Color(0.11, 0.227, 0.251, 0.85)", polygon=rect(geo.HOLLOW[0], 10, geo.HOLLOW[1], geo.HOLLOW_FLOOR))
    s.sound("Sound", "fall", px, py)
    s.sound("DoorSound", "gate", 2126, 30)
    s.save()


def temple():
    s = Section("Temple", "TempleWaters")
    s.node("Basins", "Node2D")
    for name, top in (("Drowned", 34), ("Bowl", 16), ("Well", 62)):
        x, width = geo.BASINS[name]
        half = {"Drowned": 21, "Bowl": 19, "Well": 17}[name]
        s.node(name, "Node2D", position=vec(x, 238))
        s.node("Water", "Polygon2D", name, color=DEEP if name == "Drowned" else TEAL, polygon=rect(-half, -top, half, 0))
    s.sprite("Lid", "lid", 0, 0, "Bowl", offset=vec(-24, -42))
    s.node("Weight", "Node2D", "Well")
    s.sprite("Drawn", "weight", -12, -62, "Well/Weight")
    s.node("Flow", "Node2D")
    for name, line in geo.CHANNELS.items():
        s.node(name, "Line2D", "Flow", points=points(line), width="3.0", default_color="Color(0.498, 0.659, 0.604, 1)", visible="false")
    for i, (x, y) in enumerate(geo.STONES):
        s.use(f"Stone{i}", x, y + 6, f"stone_{i}", "Turn the stone")
        s.sprite("Drawn", f"turning_stone_{i}", -11, -17, f"Stone{i}", hframes=2 if i == 0 else 3)
    s.use("DrownedClue", 1700, 222, "drowned_clue", "Look into the basin", "abyss.drowned_carving", size=(30, 12))
    s.use("BowlClue", 1880, 222, "bowl_clue", "Look at what the lid hid", "abyss.bowl_carving", size=(30, 12))
    s.body("Door", 2194, 0)
    s.block("Door", -5, 174, 5, 241)
    s.sprite("Drawn", "inner_door", -6, 0, "Door", offset=vec(0, 176))
    s.body("Lift", 2312, 0, kind="AnimatableBody2D")
    s.block("Lift", -17.5, 0, 17.5, 7)
    s.sprite("Drawn", "lift", -18, 0, "Lift")
    s.use("LiftTop", 2304, -14, "lift_top", "Lean on the counterweight's chain")
    s.use("LiftBottom", 2304, 226, "lift_bottom", "Lean on the counterweight's chain")
    s.node("Rising", "Polygon2D", visible="false", color="Color(0.11, 0.227, 0.251, 0.8)", polygon=rect(geo.HALL[0], 214, geo.RAMP[0][0] + 28, 240))
    s.node("Gloom", "Polygon2D", visible="false", color="Color(0.039, 0.055, 0.094, 0.93)", polygon=points([(1576, 64), (1990, 64), (2058, 42), (2090, 42), (2090, 68), (2066, 88), (2042, 109), (2018, 130), (1640, 130), (1640, 142), (1576, 142)]))
    s.sound("TurnSound", "accept", 1860, 130, volume_db="-5.0", pitch_scale="0.8")
    s.sound("DoorSound", "gate", 2194, 200)
    s.sound("LiftSound", "gate", 2312, 120, volume_db="-6.0")
    s.save()


def rite():
    s = Section("Rite", "ProcessionRite")
    left, right = geo.WALL
    s.sprite("Wall", "relief", left - 6, -65)
    s.sprite("Hint", "sailor_shadow", geo.GAP_X + 15, -44, visible="false", flip_h="true")
    s.nodes[-1] = s.nodes[-1].replace(vec(geo.GAP_X + 15, -44), vec(geo.GAP_X - 17, -44)) + "\nself_modulate = Color(1, 1, 1, 0.35)"
    for i, x in enumerate(geo.WALKERS):
        s.sprite(f"Walker{i}", "walkers", x - 14, -44, hframes=3, frame=i % 2)
    s.node("Clip", "Polygon2D", clip_children=1, polygon=rect(left, -58, right, -4), color="Color(1, 1, 1, 1)")
    s.sprite("Pillar", "pillar_shadow", geo.GAP_X - 9, -53, "Clip", visible="false")
    s.sprite("Shadow", "sailor_shadow", 0, 0, "Clip", visible="false", offset="Vector2(-17, -40)")
    s.sprite("Cut", "sailor_cut", geo.GAP_X - 17, -44, visible="false", flip_h="true")
    for i, (x, y) in enumerate(geo.STANDS):
        s.use(f"Stand{i}", x, y - 14, f"stand_{i}", "Set the light and the brass here")
        s.sprite("Drawn", "light_stand", -8, 0, f"Stand{i}")
        s.sprite("Lamp", "lamp", -6, -13, f"Stand{i}", visible="false", light_mask=2)
        s.node("Glow", "PointLight2D", f"Stand{i}/Lamp", position=vec(6, 7), color="Color(1, 0.68, 0.34, 1)", energy="0.7", texture='ExtResource("light")', texture_scale="1.6")
    s.ext["light"] = '[ext_resource type="Texture2D" path="res://assets/shore/light.png" id="light"]'
    s.sprite("BrokenPillar", "broken_pillar", geo.PILLAR_X - 9, -50)
    s.use("Relief", 2712, -14, "relief", None, "abyss.relief", size=(12, 12))
    s.use("Commit", 0, -36, "commit", "Stand for the carving", size=(8, 8), enabled="false")
    s.body("Seal", geo.SEAL_X, 0)
    s.block("Seal", -8, -88, 8, 0)
    s.node("Drawn", "Node2D", "Seal", position=vec(0, -88))
    s.node("Art", "Sprite2D", "Seal/Drawn", position=vec(-8, 0), texture='ExtResource("seal")', centered="false")
    s.ext["seal"] = '[ext_resource type="Texture2D" path="res://assets/abyss/abyss_seal.png" id="seal"]'
    s.use("SealStone", 3030, -28, "seal", None, "abyss.seal", size=(12, 10))
    s.sound("SetSound", "accept", geo.GAP_X, -20, volume_db="-8.0", pitch_scale="1.3")
    s.sound("NoSound", "reject", geo.GAP_X, -20, volume_db="-4.0")
    s.sound("SealSound", "gate", geo.SEAL_X, -30)
    s.save()


def panels():
    s = Section("Panels", "MuralPanels")
    half = geo.PANEL / 2
    x0, y0 = geo.PANELS[0]
    s.sprite("Source", "panel_source", x0 - half - 13, y0 + 7)
    for i, (x, y) in enumerate(geo.PANELS):
        # No pause between turns: while one rested, a second quick press would go to the panel beside it.
        # Reached at his own height, so that whichever he stands before is the nearest: the wall above it, or the mural.
        s.use(f"Panel{i}", x, -14, f"panel_{i}", "Turn the panel", size=(20, 24), cooldown="0.0")
        s.node("Drawn", "Node2D", f"Panel{i}", position=vec(0, y + 14))
        s.sprite("Art", f"panel_{i}", -half, -half, f"Panel{i}/Drawn")
        s.sprite("Lit", f"panel_{i}_lit", -half, -half, f"Panel{i}/Drawn", visible="false", light_mask=2)
        # Where the water has nowhere to go it runs down the wall.
        s.node(f"Spill{i}", "Polygon2D", visible="false", color="Color(0.498, 0.659, 0.604, 1)",
               polygon=points([(x - half - 2, y + 9), (x - half + 2, y + 9), (x - half + 3, y + 30), (x - half + 6, y + 40), (x - half - 6, y + 40), (x - half - 3, y + 30)]))
    s.sound("TurnSound", "accept", geo.PANELS[1][0], -30, volume_db="-8.0", pitch_scale="0.7")
    s.sound("BreakSound", "reject", geo.PANELS[1][0], -30)
    s.save()


def shape_props(scene, name, parent, x, y):
    scene.set_prop(name, parent, "position", vec(x, y))


def level():
    s = Scene(LEVEL / "shore.tscn")
    for name in ("Salvage", "Balance", "Temple", "Rite", "Panels"):
        s.add_ext(f"j_{name.lower()}", f"res://scenes/level/journey/{snake(name)}.tscn", "PackedScene")
    for rid, path in (("j_underground", "underground"), ("j_parapet", "parapet")):
        s.add_ext(rid, f"res://assets/journey/{path}.png")

    # ---- what these took the place of
    gone = [("Seal", None), ("Procession", None), ("Crossing", None), ("CrossingStone", None), ("Boat", None), ("Ribs", None), ("Talisman", None), ("Pillar", None)]
    for name, _ in gone:
        remove_tree(s, name, ".")
    for name in ("Talisman", "Relief", "Seal"):
        remove_tree(s, name, "Props")
    if s.has_node("Alcove", "ActArt"):
        s.remove_node("Alcove", "ActArt")
    s.text = re.sub(r'\[ext_resource [^\n]*id="(?:8_boat|14_talisman|r_ribs|r_abyss_slab|r_abyss_stone|r_abyss_seal|r_abyss_walker|r_abyss_sailor)"\]\n', "", s.text)
    s.text = re.sub(r'\[sub_resource type="\w+" id="(?:relief_shape|seal_shape|place_shape|push_shape)"\]\n[^\n]*\n\n', "", s.text)
    s.text = s.text.replace('[sub_resource type="CircleShape2D" id="stone_shape"]\nradius = 8.0\n\n', "")

    # ---- the ground
    for name, polygon in geo.SOLIDS.items():
        block = f'[node name="{name}" type="CollisionPolygon2D" parent="Terrain"]\npolygon = {points(polygon)}'
        if s.has_node(name, "Terrain"):
            s.replace_node(name, "Terrain", block)
        else:
            s.insert_after("Ground", "Terrain", block)
    for name in ("GreyboxGround", "GroundBlend"):
        if s.has_node(name, "Terrain"):
            s.remove_node(name, "Terrain")
    for name, (left, right, top) in geo.LEDGES.items():
        if name in ("Low", "Mid", "Shelf"):
            continue
        block = (f'[node name="{name}Shape" type="CollisionPolygon2D" parent="CrossingLedges"]\npolygon = {rect(left, top, right, top + 5)}\none_way_collision = true')
        art = f'[node name="{name}" type="Polygon2D" parent="CrossingLedges"]\ncolor = Color(0.31, 0.294, 0.314, 1)\npolygon = {points([(left, top), (right, top), (right - 2, top + 4), (left + 2, top + 4)])}'
        lit = f'[node name="{name}Lit" type="Polygon2D" parent="CrossingLedges"]\ncolor = Color(0.431, 0.408, 0.392, 1)\npolygon = {rect(left, top, right, top + 1)}'
        for full, text in ((f"{name}Shape", block), (name, art), (f"{name}Lit", lit)):
            if s.has_node(full, "CrossingLedges"):
                s.replace_node(full, "CrossingLedges", text)
            else:
                s.insert_after("CrossingLedges" if False else "Shelf", "CrossingLedges", text)
    left, right, top = geo.SHELF_A
    s.set_prop("ShelfAShape", "Ledges", "polygon", rect(left, top, right, top + 8))
    s.set_prop("ShelfA", "Ledges", "polygon", points([(left, top), (right, top), (right - 2, top + 8), (left + 2, top + 8)]))
    if not s.has_node("Underground", "."):
        s.insert_after("Tile3", "AbyssGround", f'[node name="Underground" type="Sprite2D" parent="."]\nposition = {vec(UNDER_X0, 0)}\ntexture = ExtResource("j_underground")\ncentered = false')
    if not s.has_node("Parapet", "."):
        s.insert_after("Underground", ".", "\n\n".join([
            f'[node name="Parapet" type="StaticBody2D" parent="."]\nposition = {vec(2378, -50)}\ncollision_mask = 0',
            f'[node name="Shape" type="CollisionPolygon2D" parent="Parapet"]\npolygon = {rect(-6, -100, 6, 0)}',
            f'[node name="Drawn" type="Sprite2D" parent="Parapet"]\nposition = {vec(-40, -100)}\ntexture = ExtResource("j_parapet")\ncentered = false',
            '[node name="BeamMark" type="Interactable" parent="Parapet"]\nposition = Vector2(-22, -14)\ncollision_layer = 4\ncollision_mask = 0\nmonitoring = false\ninteraction_id = &"beam_mark"\nline_id = &"abyss.beam_mark"',
            '[node name="Shape" type="CollisionShape2D" parent="Parapet/BeamMark"]\nshape = SubResource("talisman_shape")',
        ]))
    # ---- the instances, before the sailor so that he is drawn over them
    if not s.has_node("Salvage", "."):
        for name in ("Salvage", "Balance", "Temple", "Rite"):
            s.insert_before("Player", ".", instance(name))
        s.insert_after("Statues", "Monolith", instance("Panels"))
    # ---- props moved to where there is ground for them
    shape_props(s, "Slab", "Props", 2100, -14)
    shape_props(s, "Footprint", "Props", 3180, -14)
    shape_props(s, "Cairn", "Props", 2966, -56)
    s.set_prop("WatcherSight", "Triggers", "position", vec(2944, -62))
    shape_props(s, "TabletKneel", "Props", 2356, 226)
    shape_props(s, "FishNearRock", "Props", 292, -3)
    s.set_prop("FishNearRock", ".", "position", vec(285, -5))
    s.set_prop("FishOnSlope", ".", "position", vec(486, -5))
    s.set_prop("FishOnTheRise", ".", "position", vec(436, 28))
    s.set_prop("Tentacle", ".", "position", vec(500, -26))
    shape_props(s, "Tentacle", "Props", 542, -6)
    s.set_prop("FishByTheArm", ".", "position", vec(566, -5))
    if not s.has_node("Kneelers", "Props"):
        s.insert_after("Shape", "Props/Statue", "\n\n".join([
            '[node name="Kneelers" type="Interactable" parent="Props"]\nposition = Vector2(2246, 226)\ncollision_layer = 4\ncollision_mask = 0\nmonitoring = false\ninteraction_id = &"kneelers"\nline_id = &"abyss.kneelers"',
            '[node name="Shape" type="CollisionShape2D" parent="Props/Kneelers"]\nshape = SubResource("prop_shape")']))
    shape_props(s, "Mural", "Monolith", 3832, -16)
    s.set_prop("Shape", "Monolith/Mural", "shape", 'SubResource("fish_shape")')
    remove_tree(s, "Fragments", "Monolith")
    # ---- triggers and marks
    s.set_prop("KillPlane", "Triggers", "position", vec(2700, 460))
    s.set_prop("Collapse", "Triggers", "position", vec(1700, -30))
    if not s.has_node("Hall", "Triggers"):
        s.insert_before("KillPlane", "Triggers", '[node name="Hall" type="StoryTrigger" parent="Triggers"]\nposition = Vector2(2054, 60)\ncollision_layer = 8\ncollision_mask = 2\nmonitorable = false\ntrigger_id = &"hall"')
        s.insert_after("Hall", "Triggers", '[node name="Shape" type="CollisionShape2D" parent="Triggers/Hall"]\nshape = SubResource("enter_abyss_shape")')
        for name, x, y in (("Mural", 3968, -1), ("Gallery", 2256, 239), ("Hall", 1996, 129)):
            s.insert_after("Awakened", "Checkpoints", f'[node name="{name}" type="Marker2D" parent="Checkpoints"]\nposition = {vec(x, y)}')
    s.set_prop("CameraRig", ".", "deep_from_y", "50.0")
    s.set_prop("CameraRig", ".", "deep_bottom", "290.0")
    s.set_prop("CameraRig", ".", "dip_zone", vec(2030, 2420))
    s.set_prop("CameraRig", ".", "dip", "50.0")
    # ---- the director
    a, b = s.node_span("GameDirector", ".")
    block = "\n".join(l for l in s.text[a:b].split("\n") if not re.match(r"(crossing|place|procession|relief|passage)_", l))
    s.text = s.text[:a] + block + s.text[b:]
    for prop, value in {
        "salvage_path": 'NodePath("../Salvage")', "balance_path": 'NodePath("../Balance")', "temple_path": 'NodePath("../Temple")', "rite_path": 'NodePath("../Rite")',
        "panels_path": 'NodePath("../Monolith/Panels")', "parapet_path": 'NodePath("../Parapet")', "hall_trigger_path": 'NodePath("../Triggers/Hall")',
        "waypoint_marks": '[NodePath("../Checkpoints/Hall"), NodePath("../Checkpoints/Gallery"), NodePath("../Checkpoints/Mural")]',
        "tide_max_lead": "280.0", "flee_timeout": "120.0",
    }.items():
        s.set_prop("GameDirector", ".", prop, value)
    # ---- the stones speak to the image first
    for glyph in ("GlyphWave", "GlyphKneel", "GlyphEye"):
        s.text = s.text.replace(f'from="Monolith/{glyph}" to="Monolith/Puzzle" method="submit"', f'from="Monolith/{glyph}" to="Monolith/Panels" method="press"')
    passed = '[connection signal="passed" from="Monolith/Panels" to="Monolith/Puzzle" method="submit"]\n'
    if passed not in s.text:
        s.text = s.text.rstrip("\n") + "\n" + passed
    s.save()


def instance(name):
    deep = "../" if name != "Panels" else "../../"
    parent = "." if name != "Panels" else "Monolith"
    return (f'[node name="{name}" parent="{parent}" instance=ExtResource("j_{name.lower()}")]\nplayer_path = NodePath("{deep}Player")\n'
            f'hud_path = NodePath("{deep}Hud")\ncamera_path = NodePath("{deep}CameraRig")')


def remove_tree(scene, name, parent):
    if not scene.has_node(name, parent):
        return
    path = name if parent == "." else f"{parent}/{name}"
    scene.remove_node(name, parent)
    pattern = r'\[node name="[^"]*" [^\]]*parent="%s(?:/[^"]*)?"[^\]]*\]\n(?:[^\n]+\n)*\n' % re.escape(path)
    scene.text = re.sub(pattern, "", scene.text)


if __name__ == "__main__":
    for build in (salvage, balance, temple, rite, panels, level):
        build()
    print("Wrote the journey's scenes and shore.tscn")
