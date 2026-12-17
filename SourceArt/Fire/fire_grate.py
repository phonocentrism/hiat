# Hiat fireplace: a Victorian cast-iron fire basket with a heap of coal and a spill of ash, for the chamber's firebox.
# The coal carries per-lump heat in vertex colour R (1 = glowing deep in the heap) and a random phase in G, which
# M_Hiat_Embers turns into glowing cracks that breathe.
# Origin: hearth floor, centre of the basket footprint. Front faces Blender +X (place in UE with the fireplace's yaw).
# Material slots: GrateIron, Brass, Coal, Ash.
# Run: blender -b --factory-startup --python fire_grate.py -- <out.fbx> [width_m=0.56] [preview.png]
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, noise

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/FireGrate.fbx"
WID = float(args[1]) if len(args) > 1 else 0.56
PREVIEW = args[2] if len(args) > 2 else ""
MATS = ["GrateIron", "Brass", "Coal", "Ash"]
IRON, BRASS, COAL, ASH = range(4)
rnd = random.Random(1851)
V, F, M, COL = [], [], [], []          # COL: per-vertex (r, g, b) heat colour


def add(verts, faces, mat, col=(0.0, 0.0, 0.0)):
    o = len(V)
    V.extend(verts); COL.extend([col] * len(verts))
    for f in faces:
        F.append(tuple(i + o for i in f)); M.append(mat)


def box(c, s, mat):
    cx, cy, cz = c; sx, sy, sz = (v / 2 for v in s)
    vs = [(cx + x * sx, cy + y * sy, cz + z * sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    add(vs, fs, mat)


def tube(p0, p1, r, seg, mat):
    p0, p1 = Vector(p0), Vector(p1)
    t = (p1 - p0).normalized()
    n = t.cross(Vector((0, 0, 1)))
    if n.length < 1e-4:
        n = t.cross(Vector((1, 0, 0)))
    n.normalize(); b = t.cross(n)
    vs = []
    for p in (p0, p1):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append(tuple(p + (n * math.cos(a) + b * math.sin(a)) * r))
    fs = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    fs.append(tuple(range(seg))[::-1]); fs.append(tuple(seg + i for i in range(seg)))
    add(vs, fs, mat)


def lathe(profile, seg, mat, center):
    cx, cy, cz = center
    vs, rings = [], []
    for (r, z) in profile:
        if r <= 1e-6:
            rings.append([len(vs)]); vs.append((cx, cy, cz + z))
        else:
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                ring.append(len(vs)); vs.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + z))
            rings.append(ring)
    fs = []
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        if len(a) == 1:
            fs += [(a[0], b[(i + 1) % seg], b[i]) for i in range(seg)]
        elif len(b) == 1:
            fs += [(a[i], a[(i + 1) % seg], b[0]) for i in range(seg)]
        else:
            fs += [(a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]) for i in range(seg)]
    add(vs, fs, mat)


def lump(c, size, heat, phase):
    """An irregular coal lump: a displaced, squashed icosphere."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    sx, sy, sz = (size * rnd.uniform(0.75, 1.25) for _ in range(3))
    rot = Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.uniform(-0.6, 0.6), 3, "X")
    seed = Vector((rnd.uniform(0, 50), rnd.uniform(0, 50), rnd.uniform(0, 50)))
    cut = rnd.uniform(0.35, 1.0)
    vs = []
    for v in bm.verts:
        d = 1.0 + 0.45 * noise.noise(v.co * 1.9 + seed)
        z = min(v.co.z, cut)                                              # a broken flat face on many lumps
        p = rot @ Vector((v.co.x * sx * d, v.co.y * sy * d, z * sz * d * 0.75))
        vs.append(tuple(Vector(c) + p))
    fs = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    add(vs, fs, COAL, (heat, phase, 0.0))


# ------------------------------------------------------------------ the basket
W, D = WID, 0.28                       # width (Blender Y), depth (Blender X)
ZB, ZT = 0.120, 0.330                  # basket floor and rim
for sx in (-1, 1):                     # four legs, front pair taller as firedog posts with brass knobs
    for sy in (-1, 1):
        x = sx * (D / 2 - 0.015); y = sy * (W / 2 - 0.015)
        top = 0.43 if sx > 0 else ZT
        box((x, y, top / 2), (0.026, 0.026, top), IRON)
        if sx > 0:
            lathe([(0.0, 0.0), (0.020, 0.006), (0.024, 0.022), (0.016, 0.038), (0.008, 0.046), (0.0, 0.050)], 14, BRASS, (x, y, top))
box((0.0, 0.0, ZB), (D, W, 0.014), IRON)                                   # floor plate
for i in range(9):                                                         # floor slots (bars across)
    x = -D / 2 + (i + 0.5) * D / 9
    box((x, 0.0, ZB + 0.010), (0.010, W - 0.02, 0.008), IRON)
for k in range(4):                                                         # front bars
    z = ZB + 0.040 + k * (ZT - ZB - 0.040) / 3
    tube((D / 2, -W / 2, z), (D / 2, W / 2, z), 0.008, 10, IRON)
for k in range(3):                                                         # side bars
    z = ZB + 0.050 + k * (ZT - ZB - 0.050) / 2
    for sy in (-1, 1):
        tube((-D / 2, sy * W / 2, z), (D / 2, sy * W / 2, z), 0.007, 8, IRON)
box((-D / 2 + 0.006, 0.0, (ZB + ZT + 0.12) / 2), (0.012, W, ZT - ZB + 0.12), IRON)   # back plate
# front apron: a curved plate under the basket with a row of pierced slots
for i in range(13):
    y = -W / 2 + 0.02 + i * (W - 0.04) / 12
    h = 0.055 + 0.025 * math.cos((i - 6) / 6 * math.pi / 2)
    box((D / 2 + 0.004, y, ZB - h / 2), (0.006, (W - 0.04) / 12 * 0.6, h), IRON)
tube((D / 2 + 0.004, -W / 2, ZB - 0.004), (D / 2 + 0.004, W / 2, ZB - 0.004), 0.006, 8, BRASS)

# ------------------------------------------------------------------ coal heap
placed = []
for n in range(260):
    for _ in range(30):
        x = rnd.uniform(-D / 2 + 0.03, D / 2 - 0.02); y = rnd.uniform(-W / 2 + 0.03, W / 2 - 0.03)
        u = (x / (D / 2)) ** 2 * 0.6 + (y / (W / 2)) ** 2
        top = ZB + 0.06 + 0.24 * max(0.0, 1.0 - u)                     # mound, peaking above the rim
        z = rnd.uniform(ZB + 0.025, top)
        size = rnd.uniform(0.018, 0.040)
        if all((Vector((x, y, z)) - p).length > (size + s) * 0.75 for p, s in placed):
            break
    placed.append((Vector((x, y, z)), size))
    depth01 = max(0.0, 1.0 - (z - ZB) / 0.30)                           # deeper in the heap = hotter: a dying fire
    heat = max(0.0, min(1.0, 0.95 * depth01 * depth01 + rnd.uniform(-0.20, 0.12)))
    if rnd.random() < 0.07:
        heat = rnd.uniform(0.80, 1.0)                                    # a few bright coals anywhere
    lump((x, y, z), size, heat, rnd.random())
for n in range(14):                                                       # spilled lumps and cinders on the hearth
    x = rnd.uniform(D / 2 + 0.03, D / 2 + 0.22); y = rnd.uniform(-W / 2, W / 2)
    lump((x, y, 0.012), rnd.uniform(0.010, 0.022), rnd.uniform(0.0, 0.35), rnd.random())

# ------------------------------------------------------------------ ash under and in front of the basket
seg = 40; vs = [(0.04, 0.0, 0.002)]
for i in range(seg):
    a = 2 * math.pi * i / seg
    r = 1.0 + 0.18 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 3.3)))
    vs.append((0.04 + math.cos(a) * (D / 2 + 0.16) * r, math.sin(a) * (W / 2 + 0.10) * r, 0.002))
add(vs, [(0, i + 1, (i + 1) % seg + 1) for i in range(seg)], ASH)

# ------------------------------------------------------------------ build
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("SM_Hiat_FireGrate")
me.from_pydata(V, [], F)
me.update(calc_edges=True)
for name in MATS:
    me.materials.append(bpy.data.materials.new(name))
me.polygons.foreach_set("material_index", M)
me.polygons.foreach_set("use_smooth", [M[i] in (BRASS,) for i in range(len(F))])
ca = me.color_attributes.new("Heat", "FLOAT_COLOR", "POINT")
for i, c in enumerate(COL):
    ca.data[i].color = (c[0], c[1], c[2], 1.0)
ob = bpy.data.objects.new("SM_Hiat_FireGrate", me)
bpy.context.scene.collection.objects.link(ob)
for o in bpy.context.scene.objects:
    o.select_set(o == ob)
bpy.context.view_layer.objects.active = ob

if PREVIEW:
    scn = bpy.context.scene
    for m in me.materials:
        m.use_nodes = True
        nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
        if m.name == "Coal":
            attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "Heat"
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(attr.outputs["Color"], sep.inputs[0])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
            ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (1.0, 0.25, 0.04, 1)
            nt.links.new(sep.outputs[0], ramp.inputs[0])
            nt.links.new(ramp.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 6.0
            b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1); b.inputs["Roughness"].default_value = 0.6
        else:
            b.inputs["Base Color"].default_value = {"GrateIron": (0.03, 0.03, 0.03, 1), "Brass": (0.55, 0.40, 0.18, 1), "Ash": (0.32, 0.31, 0.30, 1)}[m.name]
            b.inputs["Metallic"].default_value = 1.0 if m.name in ("GrateIron", "Brass") else 0.0
            b.inputs["Roughness"].default_value = 0.55
    scn.render.engine = "CYCLES"; scn.cycles.samples = 32; scn.cycles.device = "CPU"
    scn.render.resolution_x = 800; scn.render.resolution_y = 560; scn.render.filepath = PREVIEW
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.055, 1); scn.world = w
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = 40; cam.location = (1.05, -0.55, 0.62)
    cam.rotation_euler = (Vector((0, 0, 0.22)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)

bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_mesh_modifiers=True,
                         colors_type="LINEAR")
print("FIRE_GRATE_OK", OUT, "verts", len(me.vertices), "faces", len(me.polygons), "dims_m", [round(d, 3) for d in ob.dimensions])
