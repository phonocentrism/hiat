# Hiat beam dust: N camera-facing dust quads filling the chamber interior, for M_Hiat_BeamDust.
# Each mote is a 1 mm quad (UV0 = corners, UV1 = per-mote random size/phase); the material billboards and drifts it.
# UV2 = (x, y) and UV3 = (z, 0) carry the mote's room-local position in UE cm, so the material's sunbeam test does not
# depend on the Local Position node. Two import flips are undone here: the FBX import turns Blender +Y into UE -Y, and it
# flips every UV's V (v' = 1 - v). So V is baked as 1 + 100*y, which lands on UE local Y = -100*y after import.
# Positions are room-local (UE cm / 100): X +-8.35 m, Y +-6.4 m, Z 0.05..7 m; the actor sits at the room centre (1040, 895, 0).
# Run: blender -b --factory-startup --python beam_dust.py -- <out.fbx> [count]
import bpy, random, sys
args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]; N = int(args[1]) if len(args) > 1 else 50000
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(1717)
q = 0.0005   # half size of the 1 mm quad, metres
co = []; uv0 = []; uv1 = []; uv2 = []; uv3 = []
for i in range(N):
    x = rnd.uniform(-8.35, 8.35); y = rnd.uniform(-6.40, 6.40); z = rnd.uniform(0.05, 7.0)
    a, b = rnd.random(), rnd.random()
    co += [(x - q, y, z - q), (x + q, y, z - q), (x + q, y, z + q), (x - q, y, z + q)]
    uv0 += [(0, 0), (1, 0), (1, 1), (0, 1)]
    uv1 += [(a, b)] * 4
    uv2 += [(x * 100.0, 1.0 + y * 100.0)] * 4
    uv3 += [(z * 100.0, 0.0)] * 4
faces = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(N)]
me = bpy.data.meshes.new("SM_Hiat_BeamDust")
me.from_pydata(co, [], faces)
l0 = me.uv_layers.new(name="UV0"); l1 = me.uv_layers.new(name="UV1")
l2 = me.uv_layers.new(name="UV2"); l3 = me.uv_layers.new(name="UV3")
flat0 = [c for uv in uv0 for c in uv]; flat1 = [c for uv in uv1 for c in uv]
l0.data.foreach_set("uv", flat0); l1.data.foreach_set("uv", flat1)
l2.data.foreach_set("uv", [c for uv in uv2 for c in uv]); l3.data.foreach_set("uv", [c for uv in uv3 for c in uv])
me.update()
ob = bpy.data.objects.new("SM_Hiat_BeamDust", me)
bpy.context.scene.collection.objects.link(ob); ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_mesh_modifiers=True)
print("BEAM_DUST_OK", out, N, len(me.loops))
