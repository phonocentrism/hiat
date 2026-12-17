# Hiat chandelier: a Victorian blackened-iron candle chandelier with brass rings, two tiers of scrolled arms
# (12 + 6 candles), smoky crystal drops, a long chain and a plaster ceiling rose. Built procedurally (no bpy.ops),
# so it runs the same in Blender and in the bpy module.
# Origin = the ceiling attachment point; the whole piece hangs below it (Blender metres, -Z down).
# Material slots: Iron, Brass, Wax, Crystal, Plaster.
# Also writes <out>.json with the candle wick tips (cm, UE axes: Blender +Y -> UE -Y) for flames later.
# Run: blender -b --factory-startup --python chandelier.py -- <out.fbx> [drop_m=5.5] [preview.png]
import bpy, bmesh, math, sys, json, random
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/Chandelier.fbx"
DROP = float(args[1]) if len(args) > 1 else 5.5          # ceiling to the bottom finial tip, metres
PREVIEW = args[2] if len(args) > 2 else ""
MATS = ["Iron", "Brass", "Wax", "Crystal", "Plaster"]
IRON, BRASS, WAX, CRYSTAL, PLASTER = range(5)
rnd = random.Random(1887)

V, F, M = [], [], []          # vertices, faces (tuples of indices), material index per face


def add(verts, faces, mat):
    o = len(V)
    V.extend(verts)
    for f in faces:
        F.append(tuple(i + o for i in f)); M.append(mat)


def lathe(profile, seg, mat, center=(0, 0, 0), twist=0.0):
    """Revolve (r, z) points around Z. A point with r == 0 becomes a pole."""
    cx, cy, cz = center
    verts, faces, rings = [], [], []
    for (r, z) in profile:
        if r <= 1e-6:
            rings.append([len(verts)]); verts.append((cx, cy, cz + z))
        else:
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg + twist
                ring.append(len(verts)); verts.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + z))
            rings.append(ring)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(seg):
                faces.append((a[0], b[(i + 1) % seg], b[i]))
        elif len(b) == 1:
            for i in range(seg):
                faces.append((a[i], a[(i + 1) % seg], b[0]))
        else:
            for i in range(seg):
                faces.append((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    add(verts, faces, mat)


def frames(pts):
    """Parallel-transport frames along a polyline: list of (tangent, normal, binormal)."""
    out = []
    t0 = (pts[1] - pts[0]).normalized()
    n0 = t0.cross(Vector((0, 0, 1)))
    if n0.length < 1e-4:
        n0 = t0.cross(Vector((1, 0, 0)))
    n0.normalize()
    prev_t, prev_n = t0, n0
    for i in range(len(pts)):
        if i == 0:
            t = t0
        elif i == len(pts) - 1:
            t = (pts[i] - pts[i - 1]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        axis = prev_t.cross(t)
        if axis.length > 1e-6:
            ang = math.asin(max(-1.0, min(1.0, axis.length)))
            if prev_t.dot(t) < 0:
                ang = math.pi - ang
            n = Matrix.Rotation(ang, 3, axis.normalized()) @ prev_n
        else:
            n = prev_n.copy()
        n = (n - t * n.dot(t)).normalized()
        out.append((t, n, t.cross(n)))
        prev_t, prev_n = t, n
    return out


def tube(pts, radii, seg, mat, caps=True):
    pts = [Vector(p) for p in pts]
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    verts, faces = [], []
    for p, (t, n, b), r in zip(pts, frames(pts), radii):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append(tuple(p + (n * math.cos(a) + b * math.sin(a)) * r))
    L = len(pts)
    for k in range(L - 1):
        for i in range(seg):
            faces.append((k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i))
    if caps:
        c0 = len(verts); verts.append(tuple(pts[0])); c1 = len(verts); verts.append(tuple(pts[-1]))
        for i in range(seg):
            faces.append((c0, (i + 1) % seg, i))
            faces.append((c1, (L - 1) * seg + i, (L - 1) * seg + (i + 1) % seg))
    add(verts, faces, mat)


def torus(center, R, r, seg_u, seg_v, mat, rot=Matrix.Identity(3), stretch=1.0):
    """Ring around local Z; stretch > 1 elongates it along local X (chain links)."""
    cx = Vector(center)
    verts, faces = [], []
    for i in range(seg_u):
        u = 2 * math.pi * i / seg_u
        cu, su = math.cos(u), math.sin(u)
        for j in range(seg_v):
            v = 2 * math.pi * j / seg_v
            x = (R + r * math.cos(v)) * cu
            y = (R + r * math.cos(v)) * su
            z = r * math.sin(v)
            x += (stretch - 1.0) * R * (1 if cu > 0 else -1) * min(1.0, abs(cu) * 3)
            verts.append(tuple(cx + rot @ Vector((x, y, z))))
    for i in range(seg_u):
        for j in range(seg_v):
            a = i * seg_v + j; b = ((i + 1) % seg_u) * seg_v + j
            c = ((i + 1) % seg_u) * seg_v + (j + 1) % seg_v; d = i * seg_v + (j + 1) % seg_v
            faces.append((a, b, c, d))
    add(verts, faces, mat)


def drop(center, w, h, mat, facets=8):
    """A cut crystal pendant: short upper cone, long lower cone."""
    cx, cy, cz = center
    verts = [(cx, cy, cz)]
    for i in range(facets):
        a = 2 * math.pi * i / facets
        verts.append((cx + w * math.cos(a), cy + w * math.sin(a), cz - h * 0.28))
    verts.append((cx, cy, cz - h))
    faces = []
    for i in range(facets):
        faces.append((0, 1 + (i + 1) % facets, 1 + i))
        faces.append((1 + i, 1 + (i + 1) % facets, facets + 1))
    add(verts, faces, mat)


def bezier(p0, p1, p2, p3, n):
    out = []
    for k in range(n):
        t = k / (n - 1)
        a = (1 - t) ** 3; b = 3 * (1 - t) ** 2 * t; c = 3 * (1 - t) * t * t; d = t ** 3
        out.append(tuple(a * p0[i] + b * p1[i] + c * p2[i] + d * p3[i] for i in range(len(p0))))
    return out


def radial(rz, ang, base_z):
    r, z = rz
    return (r * math.cos(ang), r * math.sin(ang), base_z + z)


def spiral(center_rz, r0, turns, n, ang, base_z, plane_tilt=0.0):
    """A scroll curl in the arm's radial plane, around center_rz=(r, z)."""
    out = []
    for k in range(n):
        t = k / (n - 1)
        a = plane_tilt + t * turns * 2 * math.pi
        rr = r0 * (1 - 0.85 * t)
        out.append(radial((center_rz[0] + rr * math.cos(a), center_rz[1] + rr * math.sin(a)), ang, base_z))
    return out


tips = []


def candle_cup(pos, mat_scale=1.0, burned=0.0):
    """Drip pan, nozzle and candle at pos (x, y, z = top of the arm). Records the wick tip."""
    x, y, z = pos
    s = mat_scale
    lathe([(0.0, -0.030 * s), (0.016 * s, -0.030 * s), (0.020 * s, -0.012 * s), (0.016 * s, 0.0)], 12, IRON, (x, y, z))
    lathe([(0.0, 0.0), (0.050 * s, 0.004 * s), (0.060 * s, 0.014 * s), (0.056 * s, 0.020 * s), (0.044 * s, 0.012 * s),
           (0.020 * s, 0.010 * s), (0.020 * s, 0.012 * s)], 20, BRASS, (x, y, z))           # bobeche
    lathe([(0.020 * s, 0.012 * s), (0.022 * s, 0.050 * s), (0.026 * s, 0.062 * s), (0.017 * s, 0.064 * s),
           (0.0, 0.064 * s)], 14, IRON, (x, y, z))                                           # nozzle
    h = (0.24 - 0.13 * burned) * s; rc = 0.0135 * s
    z0 = z + 0.050 * s
    top = [(rc * (1.0 - 0.12 * (k / 3.0) ** 2), h + 0.006 * s * (1 - k / 3.0) * (1 if k else 0)) for k in range(4)]
    lathe([(0.0, 0.0), (rc, 0.0)] + [(rc * (1 + 0.02 * math.sin(k * 2.1)), h * k / 6.0) for k in range(1, 6)] +
          [(rc, h - 0.004 * s), (rc * 0.88, h), (rc * 0.35, h - 0.006 * s), (0.0, h - 0.004 * s)], 14, WAX, (x, y, z0))
    for d in range(rnd.randint(1, 3)):                                                   # wax drips
        a = rnd.uniform(0, 2 * math.pi); L = rnd.uniform(0.03, 0.09) * s
        p0 = Vector((x + rc * math.cos(a), y + rc * math.sin(a), z0 + h - 0.006 * s))
        pts = [p0 + Vector((0.0015 * math.cos(a) * math.sin(k), 0.0015 * math.sin(a) * math.sin(k), -L * k / 5.0)) for k in range(6)]
        tube(pts, [0.0032 * s * (1 - 0.35 * k / 5.0) for k in range(6)], 6, WAX)
    tube([(x, y, z0 + h - 0.006 * s), (x + 0.001, y, z0 + h + 0.012 * s)], 0.0012 * s, 5, IRON)  # wick
    tips.append((x, y, z0 + h + 0.012 * s))


# ------------------------------------------------------------------ body (local: bottom finial tip at z = 0)
SEG = 28
stem = [(0.0, 0.0), (0.006, 0.012), (0.020, 0.045), (0.036, 0.100), (0.050, 0.165), (0.046, 0.200), (0.030, 0.235),
        (0.022, 0.270), (0.030, 0.300), (0.070, 0.340), (0.120, 0.385), (0.155, 0.425), (0.170, 0.450), (0.172, 0.470),
        (0.150, 0.490), (0.090, 0.505), (0.046, 0.530), (0.040, 0.600), (0.062, 0.660), (0.064, 0.700), (0.045, 0.740),
        (0.036, 0.790), (0.050, 0.820), (0.092, 0.835), (0.094, 0.860), (0.060, 0.875), (0.034, 0.900), (0.030, 1.080),
        (0.048, 1.150), (0.062, 1.215), (0.058, 1.260), (0.034, 1.300), (0.028, 1.420), (0.040, 1.470), (0.022, 1.505),
        (0.0, 1.515)]
lathe(stem, SEG, IRON)
for (rr, zz, th) in ((0.172, 0.460, 0.010), (0.094, 0.848, 0.008), (0.063, 0.680, 0.006), (0.062, 1.238, 0.007), (0.041, 1.470, 0.005)):
    torus((0, 0, zz), rr, th, 48, 8, BRASS)
torus((0, 0, 1.555), 0.040, 0.009, 24, 8, IRON, rot=Matrix.Rotation(math.pi / 2, 3, "X"))   # hanging loop

# lower tier: 12 scrolled arms
N1 = 12
for k in range(N1):
    ang = 2 * math.pi * k / N1
    arm = bezier((0.150, 0.455), (0.420, 0.250), (0.700, 0.380), (0.800, 0.600), 28)
    pts = [radial(p, ang, 0.0) for p in arm]
    tube(pts, [0.016 - 0.006 * (i / 27.0) for i in range(28)], 10, IRON, caps=False)
    # C-scroll bracket from the bowl up under the arm, with a small curl where it leaves the stem
    br = [radial(p, ang, 0.0) for p in bezier((0.060, 0.315), (0.180, 0.200), (0.340, 0.235), (0.405, 0.338), 20)]
    tube(br, [0.006] * 20, 8, IRON)
    tube(spiral((0.078, 0.300), 0.022, 0.95, 14, ang, 0.0, plane_tilt=math.pi * 0.25), [0.005] * 14, 6, IRON)
    tip = radial((0.800, 0.600), ang, 0.0)
    candle_cup(tip, 1.0, burned=rnd.random() * 0.6)
    drop((tip[0] + 0.052 * math.cos(ang), tip[1] + 0.052 * math.sin(ang), tip[2] + 0.004), 0.010, 0.085, CRYSTAL)
    torus((tip[0] + 0.052 * math.cos(ang), tip[1] + 0.052 * math.sin(ang), tip[2] + 0.008), 0.006, 0.0015, 10, 4, BRASS,
          rot=Matrix.Rotation(math.pi / 2, 3, "X") @ Matrix.Rotation(ang, 3, "Z"))
    # festoon of small drops hanging between this arm and the next, under the corona
    a2 = ang + math.pi / N1
    for j in range(3):
        rr = 0.19 + 0.02 * j
        drop((rr * math.cos(a2), rr * math.sin(a2), 0.415 - 0.07 * j), 0.007, 0.05, CRYSTAL)

# upper tier: 6 smaller arms, rotated half a step
N2 = 6
for k in range(N2):
    ang = 2 * math.pi * (k + 0.5) / N2
    arm = bezier((0.090, 0.840), (0.260, 0.700), (0.420, 0.780), (0.470, 0.960), 22)
    pts = [radial(p, ang, 0.0) for p in arm]
    tube(pts, [0.012 - 0.004 * (i / 21.0) for i in range(22)], 10, IRON, caps=False)
    br = [radial(p, ang, 0.0) for p in bezier((0.040, 0.770), (0.120, 0.690), (0.240, 0.705), (0.280, 0.764), 16)]
    tube(br, [0.005] * 16, 8, IRON)
    candle_cup(radial((0.470, 0.960), ang, 0.0), 0.85, burned=rnd.random() * 0.8)

# top crown: 6 C-scrolls from the urn up to the loop
for k in range(6):
    ang = 2 * math.pi * k / 6
    c = bezier((0.050, 1.200), (0.200, 1.260), (0.170, 1.430), (0.035, 1.470), 18)
    tube([radial(p, ang, 0.0) for p in c], 0.006, 8, IRON)

body_top = 1.57

# ------------------------------------------------------------------ move the body down; chain and ceiling rose
off = -DROP
for i, v in enumerate(V):
    V[i] = (v[0], v[1], v[2] + off)
tips = [(x, y, z + off) for (x, y, z) in tips]
rose_bottom = -0.035
canopy_bottom = -0.150
lathe([(0.0, -0.035), (0.060, -0.040), (0.120, -0.034), (0.180, -0.030), (0.240, -0.022), (0.300, -0.014),
       (0.330, -0.006), (0.340, 0.0)], 48, PLASTER)                                              # plaster ceiling rose
for k in range(16):                                                                               # acanthus-ish lobes
    a = 2 * math.pi * k / 16
    tube([(0.12 * math.cos(a), 0.12 * math.sin(a), -0.036), (0.21 * math.cos(a), 0.21 * math.sin(a), -0.028),
          (0.28 * math.cos(a), 0.28 * math.sin(a), -0.016)], [0.012, 0.016, 0.006], 8, PLASTER)
lathe([(0.0, -0.150), (0.030, -0.148), (0.070, -0.120), (0.085, -0.070), (0.080, -0.040), (0.0, -0.036)], 24, IRON)  # canopy
torus((0, 0, -0.165), 0.022, 0.006, 16, 6, IRON, rot=Matrix.Rotation(math.pi / 2, 3, "X"))
chain_top = -0.180
chain_bottom = off + body_top + 0.020
pitch = 0.074
n_links = max(2, int((chain_top - chain_bottom) / pitch))
for i in range(n_links):
    z = chain_top - (i + 0.5) * (chain_top - chain_bottom) / n_links
    rot = Matrix.Rotation(math.pi / 2, 3, "Y") @ Matrix.Rotation((i % 2) * math.pi / 2, 3, "X")
    torus((0, 0, z), 0.021, 0.0065, 20, 7, IRON, rot=Matrix.Rotation((i % 2) * math.pi / 2, 3, "Z") @ Matrix.Rotation(math.pi / 2, 3, "Y"), stretch=1.55)

# ------------------------------------------------------------------ build the object
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("SM_Hiat_Chandelier")
me.from_pydata(V, [], F)
me.update(calc_edges=True)
for name in MATS:
    mat = bpy.data.materials.new(name); me.materials.append(mat)
me.polygons.foreach_set("material_index", M)
me.polygons.foreach_set("use_smooth", [True] * len(F))
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()
try:
    me.set_sharp_from_angle(angle=math.radians(42))
except Exception:
    pass
ob = bpy.data.objects.new("SM_Hiat_Chandelier", me)
bpy.context.scene.collection.objects.link(ob)
for o in bpy.context.scene.objects:
    o.select_set(o == ob)
bpy.context.view_layer.objects.active = ob

if PREVIEW:
    import bpy_extras
    cols = {"Iron": (0.03, 0.03, 0.032, 1), "Brass": (0.55, 0.40, 0.18, 1), "Wax": (0.80, 0.74, 0.62, 1),
            "Crystal": (0.25, 0.25, 0.28, 1), "Plaster": (0.75, 0.73, 0.68, 1)}
    for m in me.materials:
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = cols[m.name]
        b.inputs["Metallic"].default_value = 1.0 if m.name in ("Iron", "Brass") else 0.0
        b.inputs["Roughness"].default_value = {"Iron": 0.5, "Brass": 0.35, "Wax": 0.6, "Crystal": 0.05, "Plaster": 0.8}[m.name]
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"; scn.cycles.samples = 24; scn.cycles.device = "CPU"
    scn.render.resolution_x = 640; scn.render.resolution_y = 900; scn.render.filepath = PREVIEW
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.36, 0.38, 1); scn.world = w
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = 50
    cz = -DROP + 1.0
    cam.location = (3.4, -3.4, cz - 0.4)
    direction = Vector((0, 0, cz)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scn.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    bpy.ops.render.render(write_still=True)

bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_mesh_modifiers=True)
ue_tips = [[round(x * 100, 2), round(-y * 100, 2), round(z * 100, 2)] for (x, y, z) in tips]
with open(OUT[:-4] + ".json", "w") as fh:
    json.dump({"drop_m": DROP, "candles": ue_tips}, fh)
dims = [round(d, 3) for d in ob.dimensions]
print("CHANDELIER_OK", OUT, "verts", len(me.vertices), "faces", len(me.polygons), "dims_m", dims, "candles", len(tips))
