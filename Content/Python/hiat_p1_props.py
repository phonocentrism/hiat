# Hiat P1: hero props in L_Hiat. Re-runnable (tag HIAT_PROPS).
# Multi-part kits (table, bed) were exported with a shared pivot, so all parts spawn at one transform.
import unreal
TAG = "HIAT_PROPS"
EAL = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
n = [0]
def put(asset, loc, yaw=0.0, scale=1.0, label=None, folder="Props"):
    obj = unreal.load_asset(asset) if isinstance(asset, str) else asset
    a = eas.spawn_actor_from_object(obj, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw))
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    if label: a.set_actor_label(label)
    a.tags = [unreal.Name(TAG)]; a.set_folder_path(folder); n[0] += 1
    return a
def kit(folder, loc, yaw, scale, label, skip=()):
    for p in EAL.list_assets(folder, True, False):
        o = unreal.load_asset(p)
        if isinstance(o, unreal.StaticMesh) and not any(s in p for s in skip):
            put(o, loc, yaw, scale, label + "_" + p.split(".")[-1].replace("SM_", ""), "Props/" + label)

# The room-centre table is the low oriental sitting table now, with the old still life and Crow_0 on it
# (hiat_p5_table.py, tag HIAT_TABLE). The wolf-leg table kit (/Game/Project/Props/Table) is kept but no longer placed.

# Noir four-poster (SourceArt/Bed/noir_bed.py in Blender), head against the west wall, centred on the room's depth.
fr = unreal.load_asset("/Game/Hiat/Props/Bed/NoirBed_SM_NoirBed_Frame")
if fr:
    bb = fr.get_bounding_box()
    foot_neg_y = abs(bb.min.y) > abs(bb.max.y)          # which local axis the foot points along after FBX import
    yaw = 90.0 if foot_neg_y else -90.0                   # turn the foot to +X (east, into the room)
    behind = bb.max.y if foot_neg_y else -bb.min.y        # how far the head end sits behind the pivot
    loc = (200 + behind + 1.0, 895, 0)
    for part in ("Frame", "Bedding", "Drapes"):     # v3: the seat is part of the frame, no separate bench
        if unreal.EditorAssetLibrary.does_asset_exist("/Game/Hiat/Props/Bed/NoirBed_SM_NoirBed_" + part):
            put("/Game/Hiat/Props/Bed/NoirBed_SM_NoirBed_" + part, loc, yaw, 1.0, "NoirBed_" + part, "Props/Bed")

# Bookcases flanking the painting on the north wall (384 x 68 x 451 cm as authored).
BC = "/Game/Project/Props/Bookcase/Meshes/SM_bottom_lp_001_bookcase_0"
put(BC, (430, 252, 0), 0, 1.0, "Bookcase_W", "Props/Library")
put(BC, (1650, 252, 0), 0, 1.0, "Bookcase_E", "Props/Library")

# The painting: the carved frame (SM_rama, plane at local y=-20) on the north wall, centre ~3.5 m up.
# 7.5x -> ~330 x 285 cm. Canvas is a stand-in panel until the painting-layer portal is built.
P = 7.5
put("/Game/Project/Props/Bed/Meshes/SM_rama", (1040 - 20 * P, 256 + 20.6 * P, 350 + 17 * P), 0, P, "Painting_Frame", "Props/Painting")
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
cv = put(cube, (1040, 254, 350), 0, 1.0, "Painting_Canvas", "Props/Painting")
cv.set_actor_scale3d(unreal.Vector(3.0, 0.02, 2.55))
cv.static_mesh_component.set_material(0, unreal.load_asset("/Game/Project/Architecture/Room/Materials/M_DarkPlaster"))

# Crows: two on the window sills, idling. Crow_0 sits on the oriental table and is placed by hiat_p5_table.py.
crow = unreal.load_asset("/Game/AnimalVarietyPack/Crow/Meshes/SK_Crow")
anims = ["/Game/AnimalVarietyPack/Crow/Animations/ANIM_Crow_IdleLookAround", "/Game/AnimalVarietyPack/Crow/Animations/ANIM_Crow_IdleScratchWing", "/Game/AnimalVarietyPack/Crow/Animations/ANIM_Crow_IdleStretchWings"]
spots = [(1, (560, 1555, 72), 260), (2, (1520, 1555, 72), 300)]
for i, loc, yaw in spots:
    a = put(crow, loc, yaw, 0.45, "Crow_%d" % i, "Creatures/Crows")
    sk = a.skeletal_mesh_component
    sk.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    sk.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    d = unreal.SingleAnimationPlayData()
    d.set_editor_property("anim_to_play", unreal.load_asset(anims[i]))
    d.set_editor_property("saved_looping", True); d.set_editor_property("saved_playing", True)
    d.set_editor_property("saved_position", 0.3)
    sk.set_editor_property("animation_data", d)

# Inherited room dust motes read as a star field at this room size: hide until the atmosphere pass.
for a in eas.get_all_level_actors():
    if a.get_actor_label() in ("FX_RoomDustMotes", "FX_SunbeamDust_1", "FX_SunbeamDust_2", "FX_SunbeamDust_3"):
        nc = a.get_component_by_class(unreal.NiagaraComponent)
        if nc: nc.set_editor_property("auto_activate", False); nc.deactivate(); nc.set_visibility(False, True)
        a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("HIAT_PROPS spawned %d" % n[0])
