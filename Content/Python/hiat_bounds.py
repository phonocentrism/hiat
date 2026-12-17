import unreal, json
paths = [
 "/Game/Megascans/3D_Assets/Modular_Interior_Window_Wall_ugztdfmdw/S_Modular_Interior_Window_Wall_ugztdfmdw_high_Var1",
 "/Game/Megascans/3D_Assets/Modular_Interior_Corner_Wall_ugztcjpdw/S_Modular_Interior_Corner_Wall_ugztcjpdw_high_Var1",
 "/Game/Megascans/3D_Assets/Modular_Wooden_Door_ugywdfqdw/S_Modular_Wooden_Door_ugywdfqdw_lod3_Var1",
 "/Game/Project/Architecture/Ceiling/Meshes/SM_lp_obj",
 "/Game/Project/Architecture/Ceiling/Meshes/SM_plosk",
 "/Game/Project/Architecture/Fireplace/Meshes/SM_spkamindet_obj",
 "/Game/Project/Architecture/Window/Meshes/SM_root",
]
out = {}
for p in paths:
    m = unreal.load_asset(p)
    if not m: out[p] = None; continue
    b = m.get_bounding_box()
    out[p] = {"min":[b.min.x,b.min.y,b.min.z],"max":[b.max.x,b.max.y,b.max.z],"mats":[str(s.material_interface.get_path_name()) if s.material_interface else None for s in m.static_materials]}
# also walls/floors used in old map
w = unreal.EditorLevelLibrary.get_editor_world()
out["_world"] = w.get_path_name()
open(unreal.Paths.project_saved_dir()+"hiat_bounds.json","w").write(json.dumps(out,indent=1))
print("BOUNDS_DONE")
