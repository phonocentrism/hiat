# Hiat: noir four-poster bed (Gothic-revival posts + spindle gallery, Galle-style inlaid headboard,
# black lace and tulle veils, oxblood satin, kneeler bench).
# Run: blender -b --factory-startup --python noir_bed.py -- <out_dir> [frames]
# Units: metres. Bed head at y=0 (against the wall), foot toward +y, x = width, z up. Pivot = floor, head-centre.
import bpy, bmesh, math, random, sys, os, time
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.dirname(os.path.abspath(__file__))
FRAMES = int(argv[1]) if len(argv) > 1 else 70
T0 = time.time()
def log(*a):
    print("[NOIRBED %6.1fs]" % (time.time() - T0), *a, flush=True)

random.seed(1904)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, FRAMES
coll = scene.collection

# ---------------------------------------------------------------- materials (slot names drive UE materials)
MAT = {}
def material(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0); m.roughness = rough; m.metallic = metal
    try:
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        if b:
            b.inputs["Base Color"].default_value = (*rgb, 1.0)
            b.inputs["Roughness"].default_value = rough
            b.inputs["Metallic"].default_value = metal
    except Exception:
        pass
    MAT[name] = m
for n, c, r, mt in (("Ebony", (0.05, 0.04, 0.035), 0.25, 0), ("Brass", (0.62, 0.46, 0.2), 0.35, 1),
                    ("Inlay", (0.16, 0.02, 0.03), 0.2, 0), ("Velvet", (0.05, 0.03, 0.05), 0.9, 0),
                    ("Lace", (0.04, 0.04, 0.045), 0.5, 0), ("Tulle", (0.03, 0.03, 0.035), 0.45, 0),
                    ("SilkBlack", (0.04, 0.04, 0.05), 0.2, 0), ("SatinOxblood", (0.30, 0.02, 0.04), 0.25, 0)):
    material(n, c, r, mt)

GROUPS = {}
def finish(name, bm, mats, group, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(MAT[m])
    if me.uv_layers: me.uv_layers[0].name = "UVMap"
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if group: GROUPS.setdefault(group, []).append(o)
    return o

def new_faces(bm, before):
    return [f for f in bm.faces if f not in before]

def box(bm, x0, x1, y0, y1, z0, z1, mi=0, bevel=0.0, seg=2):
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    r = bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    for v in r["verts"]:
        v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
    if bevel > 0:
        edges = list({e for v in r["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    for f in new_faces(bm, before): f.material_index = mi

def frame4(bm, x0, x1, y0, y1, z0, z1, w, mi=0, bevel=0.0):
    box(bm, x0, x1, y0, y0 + w, z0, z1, mi, bevel); box(bm, x0, x1, y1 - w, y1, z0, z1, mi, bevel)
    box(bm, x0, x0 + w, y0 + w, y1 - w, z0, z1, mi, bevel); box(bm, x1 - w, x1, y0 + w, y1 - w, z0, z1, mi, bevel)

def lathe(bm, prof, cx=0.0, cy=0.0, seg=16, mi=0, zs=1.0, zo=0.0, rs=1.0, matrix=None):
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    vc = [0.0]
    for i in range(1, len(prof)):
        vc.append(vc[-1] + math.hypot((prof[i][0] - prof[i-1][0]) * rs, (prof[i][1] - prof[i-1][1]) * zs))
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * rs * math.cos(2 * math.pi * k / seg), r * rs * math.sin(2 * math.pi * k / seg), zo + z * zs)) for k in range(seg)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            f = bm.faces.new((a[k], a[k2], b[k2], b[k]))
            u0, u1 = k / seg, (k + 1) / seg
            for lp, uv in zip(f.loops, ((u0, vc[i]), (u1, vc[i]), (u1, vc[i + 1]), (u0, vc[i + 1]))):
                lp[uvl].uv = uv
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    verts = [v for ring in rings for v in ring]
    M = matrix if matrix is not None else Matrix.Translation((cx, cy, 0))
    bmesh.ops.transform(bm, matrix=M, verts=verts)
    nf = new_faces(bm, before)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    for f in nf: f.material_index = mi

def sphere(bm, c, r, mi=0, u=10, v=8):
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=Matrix.Translation(c), calc_uvs=True)
    for f in new_faces(bm, before): f.material_index = mi

def outline(bm, pts, y0, y1, mi=0):
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    fr = [bm.verts.new((x, y0, z)) for x, z in pts]
    bk = [bm.verts.new((x, y1, z)) for x, z in pts]
    caps = [bm.faces.new(fr), bm.faces.new(list(reversed(bk)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
    nf = new_faces(bm, before)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    bmesh.ops.triangulate(bm, faces=[f for f in caps if f.is_valid])
    bm.normal_update()
    for f in new_faces(bm, before):
        f.material_index = mi
        for lp in f.loops:
            c = lp.vert.co
            lp[uvl].uv = (c.x, c.z) if abs(f.normal.y) > 0.7 else (c.x + c.z, c.y)

def curve_obj(name, pts, radius, mat, group, radii=None, cyclic=False, poly=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2; cu.use_fill_caps = True
    cu.resolution_u = 10
    if poly:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, co in zip(sp.points, pts): p.co = (*co, 1.0)
    else:
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
        for i, (bp, co) in enumerate(zip(sp.bezier_points, pts)):
            bp.co = co; bp.handle_left_type = bp.handle_right_type = 'AUTO'
            if radii: bp.radius = radii[i]
    sp.use_cyclic_u = cyclic
    cu.materials.append(MAT[mat])
    o = bpy.data.objects.new(name, cu); coll.objects.link(o)
    GROUPS.setdefault(group, []).append(o)
    return o

def linspace(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]
def ss(a, b, t):
    t = max(0.0, min(1.0, (t - a) / (b - a))); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- dimensions
PX, PY_HEAD, PY_FOOT = 1.10, 0.05, 2.42          # post centres
Z_TEST = 3.30                                      # tester underside
COL = []                                           # collision proxies

# ---------------------------------------------------------------- frame (ebony + brass + inlay)
E, B, I, V = 0, 1, 2, 3                            # material indices for the frame mesh
FRAME_MATS = ["Ebony", "Brass", "Inlay", "Velvet"]
bm = bmesh.new()
BUN = [(0.03, 0.0), (0.055, 0.012), (0.068, 0.04), (0.06, 0.085), (0.05, 0.10)]
SHAFT = [(0.040, 0.60), (0.056, 0.62), (0.056, 0.66), (0.038, 0.70), (0.042, 0.95), (0.046, 1.30), (0.053, 1.36),
         (0.060, 1.40), (0.053, 1.44), (0.046, 1.50), (0.044, 2.10), (0.053, 2.16), (0.058, 2.20), (0.053, 2.24),
         (0.043, 2.30), (0.040, 2.95), (0.038, 3.02), (0.056, 3.08), (0.056, 3.12)]
URN = [(0.02, 0.0), (0.05, 0.02), (0.034, 0.05), (0.058, 0.10), (0.064, 0.13), (0.04, 0.17), (0.014, 0.20),
       (0.026, 0.215), (0.012, 0.235), (0.003, 0.29)]
for sx in (-1, 1):
    for py in (PY_HEAD, PY_FOOT):
        x = sx * PX
        lathe(bm, BUN, x, py, 16, E)
        box(bm, x - .065, x + .065, py - .065, py + .065, 0.10, 0.60, E, 0.008)
        box(bm, x - .073, x + .073, py - .073, py + .073, 0.55, 0.60, E, 0.006)
        lathe(bm, SHAFT, x, py, 16, E)
        box(bm, x - .065, x + .065, py - .065, py + .065, 3.12, Z_TEST, E, 0.008)
        box(bm, x - .073, x + .073, py - .073, py + .073, 3.12, 3.15, E, 0.006)
        lathe(bm, URN, x, py, 14, B, zo=3.72)
        COL.append(("post", (x - .07, x + .07, py - .07, py + .07, 0.0, Z_TEST)))

# headboard: ogee crest, inlaid dusk panel
def head_top(x):
    t = min(abs(x) / 1.035, 1.0)
    return 2.08 + 0.42 * (1 - ss(0.0, 0.82, t)) + 0.07 * math.exp(-((t - 0.93) / 0.05) ** 2)
hb = [(-1.035, 0.28)] + [(x, head_top(x)) for x in linspace(-1.035, 1.035, 81)] + [(1.035, 0.28)]
outline(bm, hb, 0.02, 0.09, E)
inl = [(-0.92, 0.42)] + [(x, head_top(x * 1.035 / 0.92) - 0.14) for x in linspace(-0.92, 0.92, 71)] + [(0.92, 0.42)]
outline(bm, inl, 0.09, 0.098, I)
COL.append(("headboard", (-1.04, 1.04, 0.0, 0.10, 0.28, 2.52)))

# footboard: inlaid dawn panel, spindle gallery, capping rail
box(bm, -1.035, 1.035, 2.385, 2.455, 0.28, 0.80, E, 0.006)
box(bm, -0.92, 0.92, 2.455, 2.463, 0.36, 0.72, I, 0.002)
box(bm, -1.035, 1.035, 2.375, 2.465, 0.80, 0.85, E, 0.008)
BAL = [(0.55, 0.0), (0.8, 0.04), (0.8, 0.10), (0.45, 0.18), (0.7, 0.36), (0.88, 0.5), (0.7, 0.64), (0.45, 0.82),
       (0.8, 0.90), (0.8, 0.96), (0.55, 1.0)]
def balusters(p0, p1, z0, h, spacing, rmax, seg=10):
    L = (Vector(p1) - Vector(p0)).length
    n = max(2, int(L / spacing))
    for i in range(n):
        t = (i + 0.5) / n
        lathe(bm, [(r * rmax, z) for r, z in BAL], p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, seg, E, zs=h, zo=z0)
balusters((-1.0, 2.42), (1.0, 2.42), 0.85, 0.19, 0.07, 0.017)
box(bm, -1.05, 1.05, 2.365, 2.475, 1.04, 1.09, E, 0.012)
COL.append(("footboard", (-1.05, 1.05, 2.365, 2.475, 0.28, 1.09)))

# side rails with inlay strips, base under the mattress
for sx in (-1, 1):
    x0, x1 = (0.995, 1.055) if sx > 0 else (-1.055, -0.995)
    box(bm, x0, x1, 0.115, 2.355, 0.30, 0.50, E, 0.008)
    xo = 1.055 if sx > 0 else -1.061
    box(bm, xo, xo + 0.006, 0.25, 2.22, 0.34, 0.46, I, 0.0015)
    COL.append(("rail", (min(x0, x1) - .005, max(x0, x1) + .005, 0.11, 2.36, 0.30, 0.50)))
box(bm, -0.995, 0.995, 0.10, 2.38, 0.42, 0.46, E)

# tester: frieze with inlay band, spindle gallery, stepped crown, velvet ceiling
X0, X1, Y0, Y1 = -1.18, 1.18, -0.03, 2.50
frame4(bm, X0, X1, Y0, Y1, Z_TEST, 3.44, 0.10, E, 0.006)
box(bm, -1.07, 1.07, Y1, Y1 + 0.006, 3.33, 3.41, I, 0.002)
for sx in (-1, 1):
    xo = X1 if sx > 0 else X0 - 0.006
    box(bm, xo, xo + 0.006, 0.08, 2.39, 3.33, 3.41, I, 0.002)
for p0, p1 in (((-1.07, 2.45), (1.07, 2.45)), ((-1.07, 0.02), (1.07, 0.02)), ((-1.13, 0.10), (-1.13, 2.37)), ((1.13, 0.10), (1.13, 2.37))):
    balusters(p0, p1, 3.44, 0.18, 0.075, 0.016, seg=8)
frame4(bm, -1.17, 1.17, -0.02, 2.49, 3.62, 3.66, 0.08, E, 0.006)
for sx in (-1, 1):
    for py in (0.035, 2.435):
        box(bm, sx * 1.12 - 0.065, sx * 1.12 + 0.065, py - 0.065, py + 0.065, 3.44, 3.66, E, 0.006)
frame4(bm, -1.19, 1.19, -0.04, 2.51, 3.66, 3.69, 0.12, E, 0.008)
frame4(bm, -1.21, 1.21, -0.06, 2.53, 3.69, 3.72, 0.14, E, 0.01)
box(bm, -1.08, 1.08, 0.07, 2.40, 3.31, 3.33, V)
frame_obj = finish("NB_Frame", bm, FRAME_MATS, "Frame")
frame_obj.data.set_sharp_from_angle(angle=math.radians(40))

# brass: gilt bead border around the head inlay, whiplash tendrils (dusk), crescent moon, stars; footboard mayflies
yb = 0.101
border = [(x, yb, z) for x, z in inl[1:-1]] + [(0.92, yb, 0.42), (-0.92, yb, 0.42)]
curve_obj("NB_HeadBorder", border, 0.006, "Brass", "Frame", cyclic=True, poly=True)
left = [(-0.78, 0.50), (-0.52, 0.78), (-0.70, 1.12), (-0.42, 1.42), (-0.16, 1.62), (-0.05, 1.98), (-0.18, 2.12), (-0.26, 2.02), (-0.19, 1.96)]
rad = linspace(1.0, 0.35, len(left))
for sx in (-1, 1):
    curve_obj("NB_Whiplash%+d" % sx, [((x if sx < 0 else -x), yb + 0.004, z) for x, z in left], 0.010, "Brass", "Frame", radii=rad)
moon = [(0.17 * math.cos(math.radians(a)), yb + 0.004, 1.30 + 0.17 * math.sin(math.radians(a))) for a in linspace(50, 310, 9)]
curve_obj("NB_Moon", moon, 0.016, "Brass", "Frame", radii=[0.25, 0.6, 0.9, 1.0, 1.0, 1.0, 0.9, 0.6, 0.25])
bm = bmesh.new()
for i in range(16):
    for _ in range(40):
        x, z = random.uniform(-0.78, 0.78), random.uniform(0.60, 1.95)
        if abs(x) > 0.35 or z < 0.95 or z > 1.70:
            break
    sphere(bm, (x, yb + 0.004, z), random.uniform(0.006, 0.012), 0, 8, 6)
finish("NB_Stars", bm, ["Brass"], "Frame")
yf = 2.466
for sx in (-1, 1):
    fly = [(sx * 0.80, yf, 0.42), (sx * 0.62, yf, 0.62), (sx * 0.40, yf, 0.50), (sx * 0.22, yf, 0.64), (sx * 0.12, yf, 0.58)]
    curve_obj("NB_Mayfly%+d" % sx, fly, 0.008, "Brass", "Frame", radii=[1.0, 0.9, 0.7, 0.5, 0.3])

# ---------------------------------------------------------------- bedding
bm = bmesh.new()
box(bm, -0.985, 0.985, 0.11, 2.37, 0.46, 0.74, 0, 0.045, 3)
mattress = finish("NB_Mattress", bm, ["SilkBlack"], "Bedding")

def proxy(name, b):
    bmp = bmesh.new(); box(bmp, *b)
    o = finish("PROXY_" + name, bmp, ["Ebony"], None, smooth=False)
    o.hide_render = True
    return o
def make_collider(o, friction=15.0, thick=0.004):
    o.modifiers.new("Collision", 'COLLISION')
    o.collision.thickness_outer = thick
    o.collision.cloth_friction = friction
    return o

floor = proxy("floor", (-8, 8, -8, 8, -0.2, 0.0)); make_collider(floor, 60.0, 0.003)
proxies = [floor]
for k, b in COL:
    proxies.append(make_collider(proxy(k, b)))
make_collider(mattress, 20.0)

def grid(name, rows, cols, pos_fn, uv_fn, mat, group, pins=None):
    bmg = bmesh.new()
    uvl = bmg.loops.layers.uv.verify()
    vs = [[bmg.verts.new(pos_fn(i, j)) for j in range(cols)] for i in range(rows)]
    for i in range(rows - 1):
        for j in range(cols - 1):
            f = bmg.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = uv_fn(ii, jj)
    bmesh.ops.recalc_face_normals(bmg, faces=bmg.faces[:])
    o = finish(name, bmg, [mat], group)
    if pins:
        vg = o.vertex_groups.new(name="pin")
        idx = [i * cols + j for i in range(rows) for j in range(cols) if pins(i, j)]
        if idx: vg.add(idx, 1.0, 'REPLACE')
    return o

def cloth(o, mass, tension, bend, air, quality=7, shear=None, pinned=False):
    m = o.modifiers.new("Cloth", 'CLOTH')
    s = m.settings
    s.quality = quality; s.mass = mass
    s.tension_stiffness = tension; s.compression_stiffness = tension
    s.shear_stiffness = shear if shear is not None else tension * 0.5
    s.bending_stiffness = bend; s.air_damping = air
    if pinned: s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    c = m.collision_settings
    c.use_collision = True; c.distance_min = 0.004; c.collision_quality = 3
    c.use_self_collision = False
    m.point_cache.frame_start = 1; m.point_cache.frame_end = FRAMES
    return m

def simulate(objs):
    t = time.time()
    for f in range(1, FRAMES + 1):
        scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.clear(); o.data = me; me.shade_smooth()
    scene.frame_set(1)
    log("simulated", [o.name for o in objs], "in %.1fs" % (time.time() - t))

# coverlet: oxblood satin dropped onto the mattress
CW, C0, C1 = 1.20, 0.80, 2.33
rows, cols = int((C1 - C0) / 0.03) + 1, int(2 * CW / 0.03) + 1
cover = grid("NB_Coverlet", rows, cols,
             lambda i, j: (-CW + 2 * CW * j / (cols - 1), C0 + (C1 - C0) * i / (rows - 1), 0.80 + 0.004 * math.sin(j * 0.7 + i * 0.3)),
             lambda i, j: (2 * CW * j / (cols - 1), (C1 - C0) * i / (rows - 1)), "SatinOxblood", "Bedding")
cloth(cover, 0.3, 15, 0.4, 1.0, 6)
simulate([cover])
make_collider(cover, 20.0)

# pillows and bolster
def pillow(bmp, w, d, h, M, mi=0, cuts=9, puffpow=3.0):
    # built in its own bmesh and appended, so nothing else in bmp is touched
    t = bmesh.new()
    t.loops.layers.uv.verify()
    bmesh.ops.create_cube(t, size=2.0, calc_uvs=True)
    bmesh.ops.subdivide_edges(t, edges=t.edges[:], cuts=cuts, use_grid_fill=True)
    for v in t.verts:
        x, y, z = v.co
        m = max(abs(x), abs(y))
        puff = max(1.0 - 0.88 * m ** puffpow, 0.10)
        v.co = M @ Vector((x * w / 2 * (1 - 0.05 * y * y), y * d / 2 * (1 - 0.05 * x * x), z * h / 2 * puff))
    for f in t.faces: f.material_index = mi
    tmp = bpy.data.meshes.new("_pillow_tmp")
    t.to_mesh(tmp); t.free()
    bmp.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)
bmp = bmesh.new()
for sx in (-1, 1):
    pillow(bmp, 0.72, 0.72, 0.20, Matrix.Translation((sx * 0.40, 0.33, 1.08)) @ Matrix.Rotation(math.radians(110), 4, 'X') @ Matrix.Rotation(math.radians(sx * 3), 4, 'Z'), 0)
    pillow(bmp, 0.66, 0.46, 0.17, Matrix.Translation((sx * 0.36, 0.55, 0.94)) @ Matrix.Rotation(math.radians(122), 4, 'X') @ Matrix.Rotation(math.radians(-sx * 4), 4, 'Z'), 1)
BOL = [(0.02, 0.0), (0.075, 0.015), (0.10, 0.07), (0.10, 1.38), (0.075, 1.435), (0.02, 1.45)]
lathe(bmp, BOL, seg=20, mi=1, matrix=Matrix.Translation((-0.725, 0.84, 0.86)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
pillows = finish("NB_Pillows", bmp, ["SilkBlack", "SatinOxblood"], "Bedding")
make_collider(pillows, 20.0)

# kneeler bench at the foot: turned legs, apron, black velvet cushion
bmk = bmesh.new()
LEG = [(0.025, 0.0), (0.035, 0.02), (0.03, 0.06), (0.022, 0.12), (0.03, 0.20), (0.034, 0.26), (0.028, 0.30), (0.035, 0.34)]
for sx in (-1, 1):
    for py in (2.82, 3.10):
        lathe(bmk, LEG, sx * 0.62, py, 12, 0)
box(bmk, -0.68, 0.68, 2.77, 3.15, 0.30, 0.38, 0, 0.01)
pillow(bmk, 1.36, 0.38, 0.13, Matrix.Translation((0.0, 2.96, 0.44)), 1, cuts=10, puffpow=4.0)
bench = finish("NB_Bench", bmk, ["Ebony", "Velvet"], "Bench")
bench.data.set_sharp_from_angle(angle=math.radians(40))
make_collider(bench, 25.0)

# ---------------------------------------------------------------- hangings
def lerp2(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def panel(name, top, ztop, tie, ztie, flo, pool_dir, pool_len, fabric_w, npl, mat, cols,
          row=0.04, cap_top=0.03, cap=0.08, slack=1.05, seed=0):
    rnd = random.Random(seed)
    L1 = (ztop - (ztie if tie else 0.0)) * slack
    L2 = (ztie * slack) if tie else 0.0
    S = L1 + L2 + pool_len
    rows = int(S / row) + 1
    pd = Vector((pool_dir[0], pool_dir[1], 0)).normalized()
    amps = [0.7 + 0.3 * rnd.random() for _ in range(npl + 2)]
    def line(s):
        if tie and s <= L1:
            t = s / L1; e = t ** 1.5
            return lerp2(top[0], tie[0], e), lerp2(top[1], tie[1], e), ztop + (ztie - ztop) * t
        if tie and s <= L1 + L2:
            t = (s - L1) / L2; e = t ** 0.8
            return lerp2(tie[0], flo[0], e), lerp2(tie[1], flo[1], e), ztie * (1 - t)
        if not tie and s <= L1:
            t = s / L1; e = t ** 1.2
            return lerp2(top[0], flo[0], e), lerp2(top[1], flo[1], e), ztop * (1 - t)
        d = s - L1 - L2
        return (flo[0][0] + pd.x * d, flo[0][1] + pd.y * d), (flo[1][0] + pd.x * d, flo[1][1] + pd.y * d), 0.006
    def pos(i, j):
        s = min(i * row, S); u = j / (cols - 1)
        p0, p1, z = line(s)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        Lg = math.hypot(dx, dy) or 1e-4
        tx, ty = dx / Lg, dy / Lg
        nx, ny = -ty, tx
        d = math.sqrt(max((fabric_w / (2 * npl)) ** 2 - (Lg / (2 * npl)) ** 2, 0.0))
        d = min(d, cap_top + (cap - cap_top) * min(s / 0.35, 1.0))
        # uneven pleat spacing so the folds don't read as a pleated skirt
        uw = u + 0.03 * math.sin(2 * math.pi * 2.3 * u + seed) + 0.015 * math.sin(2 * math.pi * 5.1 * u + 2.0 * seed)
        k = min(max(uw * npl, 0.0), npl)
        a = amps[int(k)] * (1 - (k % 1)) + amps[min(int(k) + 1, npl + 1)] * (k % 1)
        off = d * a * math.sin(2 * math.pi * k + 0.45 * math.sin(s * 1.7 + seed))
        dp = max(0.0, s - L1 - L2)                 # distance into the floor pool
        fade = math.exp(-dp / 0.05)                # pleats lie down into ridges on the floor
        spread = 0.6 * dp * (2 * u - 1)            # the pool fans out
        zz = z + (abs(off) * 0.6 * (1 - fade) if dp > 0 else 0.0)
        return (p0[0] + dx * u + tx * spread + nx * off * fade, p0[1] + dy * u + ty * spread + ny * off * fade, zz)
    tie_rows = set()
    if tie:
        tr = L1 / row
        tie_rows = {int(round(tr)) - 1, int(round(tr)), int(round(tr)) + 1}
    return grid(name, rows, cols, pos, lambda i, j: (fabric_w * j / (cols - 1), min(i * row, S)), mat, "Drapes",
                pins=lambda i, j: i == 0 or i in tie_rows)

hang = []
for sx in (-1, 1):
    # head corners: lace, tied back to the head posts
    hang.append(panel("NB_LaceHead%+d" % sx, ((sx * 1.13, 0.14), (sx * 1.13, 0.86)), 3.29,
                      ((sx * 1.19, 0.14), (sx * 1.19, 0.26)), 1.12, ((sx * 1.26, 0.10), (sx * 1.30, 0.62)),
                      (sx * 1.0, 0.15), 0.22, 1.7, 8, "Lace", 50, seed=1 + sx))
    # foot corners: lace across the foot, tied to the foot posts, pooling toward the bench
    hang.append(panel("NB_LaceFoot%+d" % sx, ((sx * 1.01, 2.455), (sx * 0.31, 2.455)), 3.29,
                      ((sx * 1.06, 2.59), (sx * 0.94, 2.61)), 1.16, ((sx * 1.30, 2.66), (sx * 0.78, 2.70)),
                      (sx * 0.2, 1.0), 0.25, 1.7, 8, "Lace", 50, seed=3 + sx))
    # loose black tulle along the long sides, untied, pooling outward
    hang.append(panel("NB_Tulle%+d" % sx, ((sx * 1.12, 0.98), (sx * 1.12, 1.78)), 3.29, None, 0.0,
                      ((sx * 1.17, 0.94), (sx * 1.19, 1.84)), (sx * 1.0, 0.1), 0.30, 1.9, 10, "Tulle", 56,
                      cap=0.07, seed=5 + sx))
for o in hang:
    cloth(o, 0.10 if "Lace" in o.name else 0.06, 8 if "Lace" in o.name else 5, 0.15 if "Lace" in o.name else 0.03,
          1.5 if "Lace" in o.name else 2.5, 6, pinned=True)

# tulle throw: dropped over the footboard gallery, spilling onto the bench and the floor
TL, TW = 2.6, 0.94
S0, D = Vector((0.10, 1.05)), Vector((0.10, 1.0)).normalized()
Nrm = Vector((-D.y, D.x))
rows, cols = int(TL / 0.04) + 1, int(TW / 0.035) + 1
throw = grid("NB_Throw", rows, cols,
             lambda i, j: (*(S0 + D * (TL * i / (rows - 1)) + Nrm * (-TW / 2 + TW * j / (cols - 1))), 1.25 + 0.02 * math.sin(i * 0.5) * math.sin(j * 0.9)),
             lambda i, j: (TW * j / (cols - 1), TL * i / (rows - 1)), "Tulle", "Drapes")
cloth(throw, 0.05, 5, 0.03, 2.0, 7)
simulate(hang + [throw])

# velvet back cloth behind the headboard (static pleats) and lace valance (scalloped swags)
def ribbon(name, p0, p1, ztop, nrm, swags, dmin, dmax, mat, rows=10, pleat=0.05, amp=(0.006, 0.014)):
    L = (Vector(p1) - Vector(p0)).length
    cols = int(L / 0.012) + 1
    def pos(i, j):
        u = j / (cols - 1); r = i / (rows - 1)
        drop = dmin + (dmax - dmin) * math.sin(math.pi * ((u * swags) % 1.0))
        a = amp[0] + (amp[1] - amp[0]) * r
        off = a * math.sin(2 * math.pi * u * L / pleat)
        return (p0[0] + (p1[0] - p0[0]) * u + nrm[0] * off, p0[1] + (p1[1] - p0[1]) * u + nrm[1] * off, ztop - drop * r)
    return grid(name, rows, cols, pos, lambda i, j: (L * j / (cols - 1), i / (rows - 1) * dmax), mat, "Drapes")
ribbon("NB_Valance_Foot", (-1.18, 2.507), (1.18, 2.507), 3.315, (0, 1), 3, 0.16, 0.30, "Lace")
ribbon("NB_Valance_L", (-1.187, -0.03), (-1.187, 2.50), 3.315, (1, 0), 3, 0.16, 0.30, "Lace")
ribbon("NB_Valance_R", (1.187, -0.03), (1.187, 2.50), 3.315, (1, 0), 3, 0.16, 0.30, "Lace")
ribbon("NB_BackCloth", (-1.03, -0.004), (1.03, -0.004), Z_TEST, (0, 1), 1, 3.0, 3.0, "Velvet", rows=6, pleat=0.11, amp=(0.010, 0.012))

# oxblood satin tie-backs around the gathered lace at each tie
bmt = bmesh.new()
for sx in (-1, 1):
    for c, ax in (((sx * 1.19, 0.20, 1.12), 'X'), ((sx * 1.00, 2.60, 1.16), 'Y')):
        bmesh.ops.create_cone(bmt, cap_ends=False, cap_tris=False, segments=24, radius1=0.10, radius2=0.10, depth=0.045,
                              matrix=Matrix.Translation(c), calc_uvs=True)
finish("NB_TieBacks", bmt, ["SatinOxblood"], "Drapes")

# ---------------------------------------------------------------- cleanup, save, merge, export
for o in list(scene.objects):
    if o.name.startswith("PROXY_"):
        bpy.data.objects.remove(o, do_unlink=True)
for o in scene.objects:
    for m in list(o.modifiers):
        o.modifiers.remove(m)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "noir_bed_parts.blend"))

def bake(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    if me.uv_layers: me.uv_layers[0].name = "UVMap"
    n = bpy.data.objects.new(o.name + "_baked", me); coll.objects.link(n)
    return n
final = []
for g, objs in GROUPS.items():
    baked = [bake(o) for o in objs]
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    act = baked[0]
    for b in baked: b.select_set(True)
    bpy.context.view_layer.objects.active = act
    with bpy.context.temp_override(active_object=act, object=act, selected_objects=baked, selected_editable_objects=baked):
        bpy.ops.object.join()
    act.name = "SM_NoirBed_" + g; act.data.name = act.name
    final.append(act)
    log(act.name, "verts", len(act.data.vertices), "mats", [m.name for m in act.data.materials])

for o in scene.objects: o.select_set(o in final)
fbx = os.path.join(OUT, "NoirBed.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_mesh_modifiers=True,
                         add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
log("exported", fbx, os.path.getsize(fbx))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "noir_bed.blend"))

# quick workbench preview
try:
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")); coll.objects.link(cam)
    cam.location = (3.4, 5.4, 2.3)
    d = Vector((0.0, 1.25, 1.45)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 32
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 1500
    w = bpy.data.worlds.new("W"); scene.world = w; w.color = (0.55, 0.55, 0.58)
    scene.render.filepath = os.path.join(OUT, "noir_bed_preview.png")
    bpy.ops.render.render(write_still=True)
    log("preview written")
except Exception as e:
    log("preview failed:", e)
log("DONE")
