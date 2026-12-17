"""Hiat P1 greybox, concept C "Two-level bedroom" (17 Dec 2026).
Chamber 10 x 9.8 x 9 m. A 3.5 m mezzanine along the south wall carries the bed; under it a
low library (3.5 m) compresses before the tall room opens. A monumental 3.2 x 6 m painting on the
north wall is seen from the floor (lower layers) and from the mezzanine (upper layers). The tree
rises from the floor to the ceiling in the north-west. Spiral iron stair in the south-east.
Re-runnable: deletes actors tagged HIAT_GREYBOX in L_Hiat_Chamber_Geo first.
cm; origin inner NW corner at floor; +X east, +Y south, +Z up. Boxes: (label, folder, min, max)."""
import math
import unreal

MAP = "/Game/Hiat/Maps/L_Hiat_Chamber"
GEO = "L_Hiat_Chamber_Geo"
TAG = unreal.Name("HIAT_GREYBOX")
W, D, H = 1000, 980, 900
EXT, INT = 45, 25
MZ, MZT = 350, 30                 # mezzanine deck underside, thickness
MZY = 630                         # mezzanine front edge (Y)
MZF = MZ + MZT                    # mezzanine floor level = 380
DOOR = (150, 280, 340)            # east wall door Y0, Y1, height

B = []
def add(label, folder, a, b): B.append((label, folder, a, b))

# Shell
add("Floor", "Shell", (-EXT, -INT, -20), (W + INT, D + EXT, 0))
add("Ceiling", "Shell", (-EXT, -INT, H), (W + INT, D + EXT, H + 20))
add("Wall_N", "Shell", (-EXT, -INT, 0), (W + INT, 0, H))
add("Wall_S", "Shell", (-EXT, D, 0), (W + INT, D + EXT, H))
add("Wall_E_a", "Shell", (W, 0, 0), (W + INT, DOOR[0], H))
add("Wall_E_b", "Shell", (W, DOOR[1], 0), (W + INT, D, H))
add("Wall_E_Lintel", "Shell", (W, DOOR[0], DOOR[2]), (W + INT, DOOR[1], H))
# West wall: two tall windows in the open room, one low window under the mezzanine, one clerestory above it
OPEN = [(100, 290, 60, 650), (380, 570, 60, 650), (720, 880, 90, 300), (720, 880, 450, 800)]
add("Wall_W_Pier0", "Shell", (-EXT, 0, 0), (0, 100, H))
add("Wall_W_Pier1", "Shell", (-EXT, 290, 0), (0, 380, H))
add("Wall_W_Pier2", "Shell", (-EXT, 570, 0), (0, 720, H))
add("Wall_W_Pier3", "Shell", (-EXT, 880, 0), (0, D, H))
for i, (y0, y1) in enumerate([(100, 290), (380, 570)]):
    add("Wall_W_Sill%d" % i, "Shell", (-EXT, y0, 0), (0, y1, 60))
    add("Wall_W_Head%d" % i, "Shell", (-EXT, y0, 650), (0, y1, H))
    add("WindowSeat%d" % i, "Shell", (0, y0 + 10, 0), (50, y1 - 10, 45))
add("Wall_W_S_Sill", "Shell", (-EXT, 720, 0), (0, 880, 90))
add("Wall_W_S_Mid", "Shell", (-EXT, 720, 300), (0, 880, 450))
add("Wall_W_S_Head", "Shell", (-EXT, 720, 800), (0, 880, H))
# Wall band references on the north wall
for lbl, z in [("Dado", 120), ("PictureRail", 600), ("FriezeBottom", 800)]:
    add("Ref_" + lbl, "Shell/Bands", (0, 0, z - 2), (W, 3, z + 2))

# Mezzanine and stair
add("Mezz_Deck", "Mezzanine", (0, MZY, MZ), (W, D, MZF))
add("Mezz_Balustrade_W", "Mezzanine", (0, MZY, MZF), (800, MZY + 6, MZF + 100))
add("Mezz_Balustrade_E", "Mezzanine", (950, MZY, MZF), (W, MZY + 6, MZF + 100))
add("Mezz_Column_1", "Mezzanine", (310, MZY, 0), (340, MZY + 30, MZ))
add("Mezz_Column_2", "Mezzanine", (660, MZY, 0), (690, MZY + 30, MZ))

# North wall: the painting (portal), monumental, read from floor and mezzanine
add("Painting_Frame", "Hero/Painting", (320, 0, 40), (680, 8, 680))
add("Painting_Canvas", "Hero/Painting", (340, 8, 60), (660, 12, 660))
add("Bookcase_NW", "Furniture", (60, 2, 0), (300, 42, 240))
add("Piano_Upright", "Furniture", (760, 2, 0), (915, 67, 130))

# East wall: fireplace on the entry side
add("Hearth", "Architecture/Fireplace", (885, 330, 0), (W, 570, 3))
add("Fireplace_Surround", "Architecture/Fireplace", (970, 350, 0), (W, 550, 135))
add("Mantel_Shelf", "Architecture/Fireplace", (965, 340, 132), (W, 560, 137))
add("Overmantel", "Architecture/Fireplace", (975, 370, 137), (W, 530, 420))
add("Door_Leaf", "Architecture", (W + 5, DOOR[0], 0), (W + 10, DOOR[1], DOOR[2]))

# Centre: oriental floor table for 7 under the chandelier
TX, TY = 560, 360
add("Carpet_Ardabil", "Furniture", (TX - 250, TY - 175, 0), (TX + 250, TY + 175, 1))
add("FloorTable_7", "Furniture", (TX - 130, TY - 75, 0), (TX + 130, TY + 75, 35))
for i in range(7):
    a = math.radians(-90 + i * 360 / 7)
    cx, cy = TX + 175 * math.cos(a), TY + 115 * math.sin(a)
    add("Cushion%d" % i, "Furniture/Cushions", (cx - 30, cy - 30, 0), (cx + 30, cy + 30, 15))
add("ChessTable", "Furniture", (85, 435, 0), (155, 505, 75))

# Under the mezzanine: the library (compression zone)
add("Library_Shelves_S", "Library", (100, D - 45, 0), (900, D, 330))
add("WolfLegTable", "Library", (370, 760, 0), (530, 850, 78))
add("ReadingChair", "Library", (560, 770, 0), (640, 850, 100))

# On the mezzanine: the bed and the dressing corner
add("Bed_HalfTester", "Mezzanine/Bed", (410, 765, MZF), (570, D, MZF + 70))
add("Bed_Headboard", "Mezzanine/Bed", (410, D - 10, MZF), (570, D, MZF + 370))
add("Bed_Tester", "Mezzanine/Bed", (410, 860, MZF + 310), (570, D, MZF + 370))
add("Cassone", "Mezzanine/Bed", (405, 700, MZF), (575, 760, MZF + 65))
add("Wardrobe", "Mezzanine", (0, 650, MZF), (65, 870, MZF + 260))
add("Washstand", "Mezzanine", (945, 760, MZF), (W, 890, MZF + 80))
add("Cheval_Mirror", "Mezzanine", (860, 900, MZF), (935, 960, MZF + 190))

# Zones and markers
add("Zone_WakingCell", "Zones", (250, 640, MZF), (730, D, MZF + 1))
add("Zone_TreeCanopy", "Zones", (40, 40, 650), (560, 600, 660))
add("Crow_Perch_PaintingTop", "Zones/Crows", (480, 0, 680), (520, 20, 690))
add("Crow_Perch_Balustrade", "Zones/Crows", (600, MZY, MZF + 100), (620, MZY + 10, MZF + 110))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")


def box(label, folder, a, b, mesh=None):
    c = unreal.Vector((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    s = unreal.Vector(max(b[0] - a[0], 1) / 100, max(b[1] - a[1], 1) / 100, max(b[2] - a[2], 1) / 100)
    act = eas.spawn_actor_from_object(mesh or cube, c, unreal.Rotator(0, 0, 0))
    act.set_actor_scale3d(s)
    act.set_actor_label("GB_" + label)
    act.set_folder_path("Greybox/" + folder)
    act.set_editor_property("tags", [TAG])


w = ues.get_editor_world()
if not w or not w.get_path_name().startswith(MAP):
    les.load_level(MAP)
les.set_current_level_by_name(GEO)
old = [a for a in eas.get_all_level_actors() if TAG in a.tags]
for a in old:
    eas.destroy_actor(a)
for item in B:
    box(*item)
box("Tree_Trunk", "Hero/Tree", (175, 285, 0), (265, 375, H), cyl)
box("Stair_Spiral", "Mezzanine", (790, 450, 0), (1000 - 10, 650, MZF), cyl)
box("Chandelier_Hoop", "Lighting", (TX - 75, TY - 75, 270), (TX + 75, TY + 75, 290), cyl)
for ps in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]:
    ps.set_actor_location(unreal.Vector(930, 215, 100), False, False)
    ps.set_actor_rotation(unreal.Rotator(0, 0, 180), False)
les.save_all_dirty_levels()
unreal.log("HIAT_P1C greybox built: %d blocks (removed %d)" % (len(B) + 3, len(old)))
