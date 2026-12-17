import unreal, json
EAL = unreal.EditorAssetLibrary
out = {}
for folder in ["/Game/Project/Props/Table/Meshes", "/Game/Project/Props/Bed/Meshes", "/Game/Project/Props/Chandelier/Meshes", "/Game/Project/Props/Bookcase/Meshes", "/Game/Project/Props/Piano/Meshes", "/Game/Project/Props/Carpet", "/Game/Project/Props/Curtains/Meshes", "/Game/AnimalVarietyPack/Crow/Meshes"]:
    for p in EAL.list_assets(folder, True, False):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            b = a.get_bounding_box()
        elif isinstance(a, unreal.SkeletalMesh):
            bb = a.get_bounds(); b = unreal.Box(bb.origin - bb.box_extent, bb.origin + bb.box_extent)
        else:
            continue
        out[p.split(".")[0]] = [round(b.min.x,1),round(b.min.y,1),round(b.min.z,1),round(b.max.x,1),round(b.max.y,1),round(b.max.z,1)]
open(unreal.Paths.project_saved_dir()+"hiat_bounds2.json","w").write(json.dumps(out,indent=0))
print("B2", len(out))
