# Hiat: finish the bed v7 swap in L_Hiat. Run with L_Hiat open, after hiat_noirbed_import.py. Re-runnable.
#  1. Simple collision from SourceArt/Bed/<ver>/NoirBed_collision.json (the FBX's UCX_ boxes, which the UE 5.9 FBX
#     import dropped): one box per post, rail, gate jamb, lintel, platform, step, canopy, kang table; one for the mattress.
#  2. Frame collision uses those boxes (not complex-as-simple), so the player capsule walks through the 80 cm gate.
#  3. Pulls the bed off the west wall (back of the frame at X 200.6 instead of 195.6) and stops the inherited charcoal
#     decal from printing on it.
import unreal, json
VER = open(unreal.Paths.project_saved_dir() + "hiat_noirbed_ver.txt").read().strip()
COLL = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Bed/%s/NoirBed_collision.json" % VER
DEST = "/Game/Hiat/Props/Bed"
BED_X = 212.0                      # pivot X: back of the canopy (11.4 cm behind the pivot) clears the wall face at X 200
EAL = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
boxes = json.load(open(COLL))
rep = {"ver": VER, "collision": {}, "actors": []}

def set_boxes(sm, items):
    bs = sm.get_editor_property("body_setup")
    geom = bs.get_editor_property("agg_geom")
    elems = []
    for b in items:
        e = unreal.KBoxElem()
        e.set_editor_property("center", unreal.Vector(*b["center"]))
        e.set_editor_property("x", b["size"][0]); e.set_editor_property("y", b["size"][1]); e.set_editor_property("z", b["size"][2])
        elems.append(e)
    geom.set_editor_property("box_elems", elems)
    for k in ("sphere_elems", "sphyl_elems", "convex_elems"):
        geom.set_editor_property(k, [])
    bs.set_editor_property("agg_geom", geom)
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    sm.set_editor_property("body_setup", bs)
    return sme.get_simple_collision_count(sm)

for part, key in (("Frame", "SM_NoirBed_Frame"), ("Bedding", "SM_NoirBed_Bedding")):
    p = DEST + "/NoirBed_SM_NoirBed_" + part
    sm = unreal.load_asset(p)
    if not sm or key not in boxes:
        rep["collision"][part] = "skipped"; continue
    try:
        rep["collision"][part] = set_boxes(sm, boxes[key])
    except Exception as e:                      # fallback: at least a box, never complex-as-simple on the frame
        unreal.log_warning("HIAT bed boxes via agg_geom failed: %s" % e)
        sme.remove_collisions(sm); sme.add_simple_collisions(sm, unreal.ScriptingCollisionShapeType.BOX)
        rep["collision"][part] = "fallback box: %s" % e
    EAL.save_asset(p)
dp = DEST + "/NoirBed_SM_NoirBed_Drapes"
dr = unreal.load_asset(dp)
if dr:
    sme.remove_collisions(dr); EAL.save_asset(dp)

for a in eas.get_all_level_actors():
    if not a.get_actor_label().startswith("NoirBed"):
        continue
    loc = a.get_actor_location()
    a.modify()
    a.set_actor_location(unreal.Vector(BED_X, loc.y, loc.z), False, False)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        c.modify(); c.set_editor_property("receives_decals", False)
    rep["actors"].append([a.get_actor_label(), BED_X, loc.y, loc.z, a.get_actor_rotation().yaw])
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
open(unreal.Paths.project_saved_dir() + "hiat_noirbed_place.json", "w").write(json.dumps(rep, indent=1))
print("HIAT_NOIRBED_PLACE", json.dumps(rep))
