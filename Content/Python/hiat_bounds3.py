import unreal, json
paths = ["/Game/Project/Props/Candlestick/Meshes/SM_22_obj", "/Game/Project/Props/Candlestick/Meshes/SM_22_obj1"]
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for d in ("/Game/Project/Props/Candles/Meshes", "/Game/Project/Props/Clock/Meshes", "/Game/Project/Props/Decor/Meshes", "/Game/Project/Props/SideTable/Meshes", "/Game/Project/Props/Glass/Meshes", "/Game/Project/Props/FlowerVase/Meshes", "/Game/Project/Props/Vase/Meshes", "/Game/Project/Props/Books/Meshes", "/Game/Project/Props/Chess/Meshes", "/Game/Project/Props/Piano/Meshes", "/Game/Project/Props/Carpet/Meshes"):
    for ad in reg.get_assets_by_path(d, recursive=True):
        if str(ad.asset_class_path.asset_name) == "StaticMesh":
            paths.append(str(ad.package_name))
out = {}
for p in paths:
    m = unreal.load_asset(p)
    if not m: continue
    b = m.get_bounding_box()
    mats = []
    try:
        mats = [s.material_interface.get_name() if s.material_interface else None for s in m.static_materials][:4]
    except Exception: pass
    out[p] = {"min": [round(b.min.x,2), round(b.min.y,2), round(b.min.z,2)], "max": [round(b.max.x,2), round(b.max.y,2), round(b.max.z,2)], "tris": m.get_num_triangles(0) if hasattr(m, "get_num_triangles") else None, "mats": mats}
open(unreal.Paths.project_saved_dir() + "hiat_bounds3.json", "w").write(json.dumps(out, indent=1))
print("BOUNDS3", len(out))
