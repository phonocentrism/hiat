# Read UCX_ boxes from a NoirBed FBX and write NoirBed_collision.json in Unreal mesh-local cm (x, -y, z) * 100.
import bpy, sys, json, os
fbx = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
out = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith("UCX_"):
        continue
    mesh = o.name[4:].rsplit("_", 1)[0]
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = [min(v[i] for v in vs) for i in range(3)]; mx = [max(v[i] for v in vs) for i in range(3)]
    # Blender metres -> UE cm, Y flipped
    c = [(mn[0] + mx[0]) * 50, -(mn[1] + mx[1]) * 50, (mn[2] + mx[2]) * 50]
    e = [(mx[0] - mn[0]) * 100, (mx[1] - mn[1]) * 100, (mx[2] - mn[2]) * 100]
    out.setdefault(mesh, []).append({"center": [round(v, 2) for v in c], "size": [round(v, 2) for v in e]})
p = os.path.join(os.path.dirname(fbx), "NoirBed_collision.json")
json.dump(out, open(p, "w"), indent=1)
print("UCXJSON", p, {k: len(v) for k, v in out.items()})
