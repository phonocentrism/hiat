"""Hiat P1 greybox: builds the chamber shell and furniture blocks at real scale
into L_Hiat_Chamber_Geo. Re-runnable: deletes every actor tagged HIAT_GREYBOX first.

Coordinates: cm, origin = inner north-west corner at finished floor level,
+X east, +Y south, +Z up. Ceiling 900 (Nikita, 16 Dec 2026; supersedes 5.5 m).
Each box is (label, folder, (x0, y0, z0), (x1, y1, z1)).
"""
import unreal

MAP = "/Game/Hiat/Maps/L_Hiat_Chamber"
GEO = "L_Hiat_Chamber_Geo"
TAG = "HIAT_GREYBOX"
CUBE = "/Engine/BasicShapes/Cube.Cube"          # 100 cm, pivot at centre
CYL = "/Engine/BasicShapes/Cylinder.Cylinder"   # 100 cm dia x 100 cm, pivot at centre

W, D, H = 1000, 980, 900     # chamber inner
EXT, INT = 45, 25            # exterior (W, S) / interior (N, E) wall thickness
DOOR_Y0, DOOR_Y1, DOOR_H = 445, 575, 340
BAYS = [(195, 442), (475, 722), (820, 950)]   # west wall openings (Y)
SILL, HEAD = 60, 620

SHELL = [
    ("Floor", "Shell", (-EXT, -INT, -20), (W + INT, D + EXT, 0)),
    ("Ceiling", "Shell", (-EXT, -INT, H), (W + INT, D + EXT, H + 20)),
    ("Wall_N", "Shell", (-EXT, -INT, 0), (W + INT, 0, H)),
    ("Wall_S", "Shell", (-EXT, D, 0), (W + INT, D + EXT, H)),
    ("Wall_E_North", "Shell", (W, 0, 0), (W + INT, DOOR_Y0, H)),
    ("Wall_E_South", "Shell", (W, DOOR_Y1, 0), (W + INT, D, H)),
    ("Wall_E_Lintel", "Shell", (W, DOOR_Y0, DOOR_H), (W + INT, DOOR_Y1, H)),
]
# West wall: solid piers between bays, sill + head blocks inside each opening
y = 0
for i, (b0, b1) in enumerate(BAYS):
    SHELL.append(("Wall_W_Pier%d" % i, "Shell", (-EXT, y, 0), (0, b0, H)))
    SHELL.append(("Wall_W_Sill%d" % i, "Shell", (-EXT, b0, 0), (0, b1, SILL)))
    SHELL.append(("Wall_W_Head%d" % i, "Shell", (-EXT, b0, HEAD), (0, b1, H)))
    SHELL.append(("WindowSeat%d" % i, "Shell", (0, b0 + 10, 0), (50, b1 - 10, 45)))
    y = b1
SHELL.append(("Wall_W_PierEnd", "Shell", (-EXT, y, 0), (0, D, H)))

# Wall bands as thin reference strips on the north wall (read the section in the viewport)
BANDS = [
    ("Ref_Skirting", "Shell/Bands", (0, 0, 0), (W, 2, 30)),
    ("Ref_DadoRail", "Shell/Bands", (0, 0, 118), (W, 3, 122)),
    ("Ref_PictureRail", "Shell/Bands", (0, 0, 598), (W, 3, 602)),
    ("Ref_FriezeBottom", "Shell/Bands", (0, 0, 798), (W, 3, 802)),
]

ARCH = [
    ("Hearth", "Architecture", (380, 0, 0), (620, 115, 3)),
    ("Fireplace_Surround", "Architecture", (400, 0, 0), (600, 30, 135)),
    ("Mantel_Shelf", "Architecture", (390, 0, 132), (610, 35, 137)),
    ("Overmantel", "Architecture", (420, 0, 137), (580, 25, 420)),
    ("Gallery_Deck", "Architecture/Gallery", (570, 0, 300), (W, 90, 320)),
    ("Gallery_Balustrade", "Architecture/Gallery", (570, 86, 320), (W, 90, 410)),
    ("Door_Leaf", "Architecture", (W + 5, DOOR_Y0, 0), (W + 10, DOOR_Y1, DOOR_H)),
]

FURN = [
    ("Bed_HalfTester", "Furniture", (410, 765, 0), (570, D, 70)),
    ("Bed_Tester", "Furniture", (410, 900, 360), (570, D, 420)),
    ("Bed_Headboard", "Furniture", (410, D - 10, 0), (570, D, 360)),
    ("Cassone", "Furniture", (405, 700, 0), (575, 760, 65)),
    ("FloorTable_7", "Furniture", (370, 415, 0), (630, 565, 35)),   # oval in P5, box for now
    ("Carpet_Ardabil", "Furniture", (250, 315, 0), (750, 665, 1)),
    ("Wardrobe", "Furniture", (20, 2, 0), (240, 67, 260)),
    ("Bookcase", "Furniture", (240, 2, 0), (400, 42, 240)),
    ("Piano_Upright", "Furniture", (672, 2, 0), (827, 67, 130)),
    ("TeakScreen", "Furniture", (15, 100, 0), (55, 270, 210)),
    ("Washstand", "Furniture", (945, 695, 0), (1000, 825, 80)),
    ("Washstand_Splash", "Furniture", (990, 695, 80), (1000, 825, 130)),
    ("Cheval_Mirror", "Furniture", (862, 890, 0), (937, 950, 190)),
    ("ChessTable", "Furniture", (95, 775, 0), (165, 845, 75)),
    ("Painting_Canvas", "Hero", (996, 180, 120), (1000, 320, 310)),
    ("Painting_Frame", "Hero", (993, 160, 100), (996, 340, 330)),
    ("Zone_Tree", "Zones", (650, 120, 0), (950, 400, 2)),
    ("Zone_WakingCell", "Zones", (250, 640, 0), (730, 980, 1)),
]

CUSHIONS = []
import math
for i in range(7):
    a = math.radians(-90 + i * 360 / 7)
    cx, cy = 500 + 175 * math.cos(a), 490 + 115 * math.sin(a)
    CUSHIONS.append(("Cushion%d" % i, "Furniture/Cushions", (cx - 30, cy - 30, 0), (cx + 30, cy + 30, 15)))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
cube = unreal.load_asset(CUBE)
cyl = unreal.load_asset(CYL)


def box(label, folder, a, b, mesh=None):
    c = unreal.Vector((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    s = unreal.Vector((b[0] - a[0]) / 100, (b[1] - a[1]) / 100, (b[2] - a[2]) / 100)
    act = eas.spawn_actor_from_object(mesh or cube, c, unreal.Rotator(0, 0, 0))
    act.set_actor_scale3d(s)
    act.set_actor_label("GB_" + label)
    act.set_folder_path("Greybox/" + folder)
    act.set_editor_property("tags", [unreal.Name(TAG)])
    return act


les.load_level(MAP)
les.set_current_level_by_name(GEO)
old = [a for a in eas.get_all_level_actors() if unreal.Name(TAG) in a.tags]
for a in old:
    eas.destroy_actor(a)
n = 0
for item in SHELL + BANDS + ARCH + FURN + CUSHIONS:
    box(*item)
    n += 1
# Hoop chandelier on long chains: hoop bottom at 270, dia 150, over the floor table
box("Chandelier_Hoop", "Lighting", (425, 415, 270), (575, 565, 290), cyl)
n += 1
les.save_all_dirty_levels()
unreal.log("HIAT_P1 greybox built: %d blocks (removed %d old)" % (n, len(old)))
