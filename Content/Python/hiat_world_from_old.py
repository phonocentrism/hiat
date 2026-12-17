"""Create /Game/Hiat/Maps/L_Hiat: a copy of FirstPersonMap's world (Ultra Dynamic Sky, atmosphere
director, fog, dust FX, window key lights, post process, landscape, water, PCG grass, exterior trees)
with the old interior removed, ready for the new room. FirstPersonMap itself is not modified.
Interior = actors whose bounds centre is inside the old room box, except those in Lighting/* folders."""
import json, os, unreal
OLD = "/Game/FirstPerson/Maps/FirstPersonMap"
NEW = "/Game/Hiat/Maps/L_Hiat"
ROOM_MIN, ROOM_MAX = (140, 200, -60), (1960, 1580, 900)
KEEP_CLASSES = {"Landscape", "LandscapeStreamingProxy", "WaterBodyCustom", "InstancedFoliageActor", "PCGWorldActor",
                "PCGVolume", "Ultra_Dynamic_Sky_C", "BP_AtmosphereDirector_C", "WorldDataLayers",
                "WorldPartitionMiniMap", "WindDirectionalSource", "LocationVolume", "PlayerStart"}
DROP_ANYWHERE = {"Emitter"}  # candle flames belonged to the old props
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eal = unreal.EditorAssetLibrary
rep = {"deleted": [], "kept_inside": []}
if eal.does_asset_exist(NEW):
    raise RuntimeError(NEW + " already exists; not overwriting")
les.save_all_dirty_levels()
les.load_level(OLD)
ok = unreal.EditorLoadingAndSavingUtils.save_map(ues.get_editor_world(), NEW)
if not ok:
    raise RuntimeError("save_map failed")
les.load_level(NEW)
w = ues.get_editor_world()
assert w.get_path_name().startswith(NEW), w.get_path_name()


def inside(a):
    o, e = a.get_actor_bounds(False)
    return all(ROOM_MIN[i] <= (o.x, o.y, o.z)[i] <= ROOM_MAX[i] for i in range(3))


for a in eas.get_all_level_actors():
    c = a.get_class().get_name()
    f = str(a.get_folder_path())
    if c in KEEP_CLASSES or f.startswith("Lighting"):
        if inside(a):
            rep["kept_inside"].append(a.get_actor_label())
        continue
    if c in DROP_ANYWHERE or inside(a):
        rep["deleted"].append(a.get_actor_label())
        eas.destroy_actor(a)
les.save_all_dirty_levels()
p = os.path.join(unreal.Paths.project_saved_dir(), "hiat_world_report.json")
json.dump(rep, open(p, "w"), indent=0)
unreal.log("HIAT_WORLD deleted %d, kept lighting inside %d" % (len(rep["deleted"]), len(rep["kept_inside"])))
