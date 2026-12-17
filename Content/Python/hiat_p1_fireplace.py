# Hiat P1 fireplace on the east wall. Re-runnable on its own; hiat_p1_room.py runs it after rebuilding the shell.
# SM_spkamindet_obj is modelled in metres. At x60 the mantel shelf sits at about 1.24 m and the firebox opening is
# about 0.9 m tall, real Victorian sizes; with its overmantel mirror the piece is 3 m tall and 2 m wide. Its front
# faces local +X and local X=0 is the wall plane, so yaw 180 faces it west into the room. About 1.3 m of the model
# sits behind the wall plane, out of sight from the room.
import unreal
FP_S, WALL_X, CENTRE_Y = 60.0, 1880.0, 895.0
_eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
_fp = unreal.load_asset("/Game/Project/Architecture/Fireplace/Meshes/SM_spkamindet_obj")
_bb = _fp.get_bounding_box()
_loc = unreal.Vector(WALL_X - 2.0, CENTRE_Y + (_bb.min.y + _bb.max.y) / 2.0 * FP_S, -_bb.min.z * FP_S)   # local Y centre flips with yaw 180
_a = next((x for x in _eas.get_all_level_actors()
           if x.get_actor_label() == "Fireplace" and "HIAT_ROOM" in [str(t) for t in x.tags]), None)
if _a is None:
    _a = _eas.spawn_actor_from_object(_fp, _loc, unreal.Rotator(0, 0, 180))
    _a.set_actor_label("Fireplace"); _a.tags = [unreal.Name("HIAT_ROOM")]; _a.set_folder_path("Room/Fireplace")
_a.modify()   # without this a transform edit from Python does not dirty the actor's package and the save skips it
_a.set_actor_location_and_rotation(_loc, unreal.Rotator(0, 0, 180), False, False)
_a.set_actor_scale3d(unreal.Vector(FP_S, FP_S, FP_S))
# slot 8 (MI_Material_014_1001, the only metallic one) is the overmantel mirror: an antique, foxed mirror instead of a
# perfect one, which reflected the sky fallback as a flat lavender panel
_mir = unreal.load_asset("/Game/Hiat/Materials/M_Hiat_AntiqueMirror")
if _mir:
    _c = _a.get_component_by_class(unreal.StaticMeshComponent); _c.modify(); _c.set_material(8, _mir)
else:
    unreal.log_warning("HIAT fireplace: run hiat_p2_materials.py first for the antique mirror")
_o, _e = _a.get_actor_bounds(False)
print("HIAT_FIREPLACE front_x %.1f back_x %.1f y %.1f-%.1f top %.1f" % (_o.x - _e.x, _o.x + _e.x, _o.y - _e.y, _o.y + _e.y, _o.z + _e.z))
