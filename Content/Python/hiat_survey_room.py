import json, os, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in eas.get_all_level_actors():
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    mp = smc.static_mesh.get_path_name() if smc and smc.static_mesh else ""
    if any(k in mp for k in ("Architecture", "Modular_Interior", "Cube", "Plane")) or a.get_class().get_name() in ("Landscape", "WaterBodyCustom", "InstancedFoliageActor", "PCGWorldActor"):
        o, e = a.get_actor_bounds(False)
        rows.append([a.get_actor_label(), a.get_class().get_name(), mp.split("/")[-1], [round(o.x), round(o.y), round(o.z)], [round(e.x), round(e.y), round(e.z)]])
p = os.path.join(unreal.Paths.project_saved_dir(), "hiat_old_room.json")
json.dump(rows, open(p, "w"), indent=0)
unreal.log("HIAT_ROOM %d" % len(rows))
