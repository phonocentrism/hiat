# Hiat: noir four-poster bed v3, after Nikita's kneeler-bed reference (17 Dec): carved posts with capitals, deep cornice
# with dentils and a spindle frieze, a full-height carved back panel (blind arcade, moonlit tree-and-crows arch, lancets,
# roundel tracery), arched foot corner, a seat built into the frame on +x, curtains hung from the top and tied back to
# every post (sheer tulle with lace edges), lace valance, oxblood satin.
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

# ---------------------------------------------------------------- v3 helpers
def dedupe(pts, eps=1e-6):
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > eps:
            out.append(p)
    if len(out) > 2 and math.dist(out[0], out[-1]) <= eps:
        out.pop()
    return out

def outline_x(bm, pts, x0, x1, mi=0):
    """Extrude a (y, z) polygon along x from x0 to x1 (panels standing in the side planes)."""
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    pts = dedupe(pts)
    a = [bm.verts.new((x0, y, z)) for y, z in pts]
    b = [bm.verts.new((x1, y, z)) for y, z in pts]
    caps = [bm.faces.new(a), bm.faces.new(list(reversed(b)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    nf = new_faces(bm, before)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    bmesh.ops.triangulate(bm, faces=[f for f in caps if f.is_valid])
    bm.normal_update()
    for f in new_faces(bm, before):
        f.material_index = mi
        for lp in f.loops:
            c = lp.vert.co
            lp[uvl].uv = (c.y, c.z) if abs(f.normal.x) > 0.7 else (c.y + c.z, c.x)

def flat(bm, pts, y0, y1, mi):
    outline(bm, dedupe(pts), y0, y1, mi)

STRANDS = {}
def strand(key, pts3, radii, cyclic=False):
    STRANDS.setdefault(key, []).append((pts3, radii, cyclic))
def flush_tubes(name, key, mat, group, res=1):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    for pts, radii, cyc in STRANDS.get(key, []):
        if len(pts) < 2:
            continue
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, co, r in zip(sp.points, pts, radii):
            p.co = (co[0], co[1], co[2], 1.0); p.radius = r
        sp.use_cyclic_u = cyc
    cu.materials.append(MAT[mat])
    o = bpy.data.objects.new(name, cu); coll.objects.link(o)
    GROUPS.setdefault(group, []).append(o)
    return o
def xz_tube(key, pts2, y, r, cyclic=False):
    strand(key, [(x, y, z) for x, z in pts2], [r] * len(pts2), cyclic)
def yz_tube(key, pts2, x, r, cyclic=False):
    strand(key, [(x, y, z) for y, z in pts2], [r] * len(pts2), cyclic)

def circle(cx, cz, R, n=40):
    return [(cx + R * math.cos(2 * math.pi * k / n), cz + R * math.sin(2 * math.pi * k / n)) for k in range(n)]
def quatrefoil(cx, cz, R, n=72):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        r = R * (0.60 + 0.40 * abs(math.cos(2 * t)) ** 0.6)
        pts.append((cx + r * math.cos(t), cz + r * math.sin(t)))
    return pts
def pointed_arch(x0, x1, zs, h, n=24):
    """Two-centred arch from (x0, zs) over the apex to (x1, zs); h = rise above the springing line."""
    w = x1 - x0; xc = (x0 + x1) / 2
    R = (w * w / 4 + h * h) / w
    cl, cr = x0 + R, x1 - R
    ta = math.acos(max(-1.0, min(1.0, (xc - cl) / R)))
    tb = math.acos(max(-1.0, min(1.0, (xc - cr) / R)))
    left = [(cl + R * math.cos(t), zs + R * math.sin(t)) for t in linspace(math.pi, ta, n)]
    right = [(cr + R * math.cos(t), zs + R * math.sin(t)) for t in linspace(tb, 0.0, n)]
    return left + right[1:]
def arch_inside(x0, x1, zs, h, zb, m=0.0):
    w = x1 - x0; R = (w * w / 4 + h * h) / w
    cl, cr = x0 + R, x1 - R
    def f(x, z):
        if x < x0 + m or x > x1 - m or z < zb + m:
            return False
        if z <= zs:
            return True
        return math.hypot(x - cl, z - zs) <= R - m and math.hypot(x - cr, z - zs) <= R - m
    return f

# ---------------------------------------------------------------- dimensions
PX, PY_HEAD, PY_FOOT = 1.10, 0.05, 2.42          # post centres
Z_TEST = 3.30                                      # tester underside
ZTIE = 1.10                                        # curtain tie-back height
SX0, SX1, SY0, SY1, ZD = 1.055, 1.72, 0.38, 2.10, 0.40   # built-in seat on +x (south in L_Hiat)
COL = []                                           # collision proxies

# ---------------------------------------------------------------- frame (ebony + brass + inlay + velvet)
E, B, I, V = 0, 1, 2, 3
FRAME_MATS = ["Ebony", "Brass", "Inlay", "Velvet"]
bm = bmesh.new()
BUN = [(0.03, 0.0), (0.055, 0.012), (0.068, 0.04), (0.06, 0.085), (0.05, 0.10)]
SHAFT = [(0.040, 0.60), (0.056, 0.62), (0.056, 0.66), (0.038, 0.70), (0.042, 0.95), (0.046, 1.30), (0.053, 1.36),
         (0.060, 1.40), (0.053, 1.44), (0.046, 1.50), (0.044, 2.10), (0.053, 2.16), (0.058, 2.20), (0.053, 2.24),
         (0.043, 2.30), (0.040, 2.93), (0.050, 2.945), (0.050, 2.96), (0.041, 2.975), (0.044, 3.00), (0.054, 3.05),
         (0.066, 3.09), (0.074, 3.11), (0.074, 3.12)]                       # turned shaft ending in a bell capital
URN = [(0.02, 0.0), (0.05, 0.02), (0.034, 0.05), (0.058, 0.10), (0.064, 0.13), (0.04, 0.17), (0.014, 0.20),
       (0.026, 0.215), (0.012, 0.235), (0.003, 0.29)]
for sx in (-1, 1):
    for py in (PY_HEAD, PY_FOOT):
        x = sx * PX
        lathe(bm, BUN, x, py, 16, E)
        box(bm, x - .065, x + .065, py - .065, py + .065, 0.10, 0.60, E, 0.008)
        box(bm, x - .073, x + .073, py - .073, py + .073, 0.55, 0.60, E, 0.006)
        box(bm, x - .073, x + .073, py - .073, py + .073, 0.10, 0.14, E, 0.006)
        # inlaid plaque with a brass stud on every face of the block
        for fx, fy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if fx:
                box(bm, x + fx * 0.065 - (0.004 if fx < 0 else 0), x + fx * 0.065 + (0.004 if fx > 0 else 0), py - .032, py + .032, 0.19, 0.50, I, 0.001)
                sphere(bm, (x + fx * 0.072, py, 0.345), 0.013, B, 10, 8)
            else:
                box(bm, x - .032, x + .032, py + fy * 0.065 - (0.004 if fy < 0 else 0), py + fy * 0.065 + (0.004 if fy > 0 else 0), 0.19, 0.50, I, 0.001)
                sphere(bm, (x, py + fy * 0.072, 0.345), 0.013, B, 10, 8)
        lathe(bm, SHAFT, x, py, 18, E)
        box(bm, x - .065, x + .065, py - .065, py + .065, 3.12, Z_TEST, E, 0.008)
        box(bm, x - .076, x + .076, py - .076, py + .076, 3.12, 3.15, E, 0.006)
        lathe(bm, URN, x, py, 14, B, zo=3.80)
        COL.append(("post", (x - .07, x + .07, py - .07, py + .07, 0.0, Z_TEST)))

# ---------------------------------------------------------------- full-height back panel
XB, YB0, YB1 = 1.035, 0.02, 0.09
yf = YB1
box(bm, -XB, XB, YB0, YB1, 0.28, Z_TEST, E, 0.004)
COL.append(("backpanel", (-1.04, 1.04, 0.0, 0.13, 0.28, Z_TEST)))
for sx in (-1, 1):                                  # stiles with twin inlay lines
    for xo in (0.995, 1.015):
        box(bm, sx * xo - 0.004, sx * xo + 0.004, yf, yf + 0.004, 0.80, 3.24, I, 0.0)

# lower register: blind arcade of seven round arches on colonnettes, quatrefoil in every bay
ZL0, ZCOL = 0.80, 0.30
box(bm, -0.99, 0.99, yf, yf + 0.02, ZL0 - 0.04, ZL0, E, 0.005)
COLN = [(0.016, 0.0), (0.016, 0.05), (0.011, 0.09), (0.009, 0.14), (0.009, 0.86), (0.011, 0.90), (0.017, 0.95), (0.017, 1.0)]
xs = linspace(-0.96, 0.96, 8)
for x in xs:
    lathe(bm, COLN, x, yf + 0.010, 10, E, zs=ZCOL, zo=ZL0)
zsl = ZL0 + ZCOL
for k in range(7):
    a, b = xs[k], xs[k + 1]; c = (a + b) / 2; hw = (b - a) / 2
    arc = [(c - hw * math.cos(math.radians(t)), zsl + hw * math.sin(math.radians(t))) for t in linspace(0, 180, 20)]
    xz_tube("ebony_roll", arc, yf + 0.014, 0.010)
    field = [(a + 0.014, ZL0 + 0.01)] + [(c - (hw - 0.014) * math.cos(math.radians(t)), zsl + (hw - 0.014) * math.sin(math.radians(t))) for t in linspace(0, 180, 20)] + [(b - 0.014, ZL0 + 0.01)]
    flat(bm, field, yf, yf + 0.005, I)
    xz_tube("brass_fine", quatrefoil(c, ZL0 + 0.17, 0.070), yf + 0.009, 0.0045, cyclic=True)
    sphere(bm, (c, yf + 0.010, ZL0 + 0.17), 0.011, B, 10, 8)
box(bm, -0.99, 0.99, yf, yf + 0.025, 1.24, 1.30, E, 0.006)
# bead-and-reel rail
box(bm, -1.0, 1.0, yf, yf + 0.034, 1.30, 1.40, E, 0.01)
for x in linspace(-0.97, 0.97, 61):
    sphere(bm, (x, yf + 0.036, 1.35), 0.0075, B, 8, 6)

# main register: pointed arch with a brass moonlit tree, black crows, crescent moon and stars
ZM0 = 1.42
AX0, AX1, AZS, AH = -0.62, 0.62, 2.12, 0.70
box(bm, AX0 - 0.03, AX1 + 0.03, yf, yf + 0.03, ZM0 - 0.03, ZM0 + 0.004, E, 0.006)
xz_tube("ebony_roll", [(AX0, ZM0)] + pointed_arch(AX0, AX1, AZS, AH, 40) + [(AX1, ZM0)], yf + 0.020, 0.018)
xz_tube("brass_bead", [(AX0 - 0.036, ZM0)] + pointed_arch(AX0 - 0.036, AX1 + 0.036, AZS, AH + 0.036, 40) + [(AX1 + 0.036, ZM0)], yf + 0.012, 0.0065)
fld = [(AX0 + 0.02, ZM0 + 0.004)] + pointed_arch(AX0 + 0.02, AX1 - 0.02, AZS, AH - 0.02, 40) + [(AX1 - 0.02, ZM0 + 0.004)]
flat(bm, fld, yf, yf + 0.006, I)
YT = yf + 0.006                                    # relief ground (front of the inlay field)
MOON = (0.30, 2.50)
ins = arch_inside(AX0 + 0.02, AX1 - 0.02, AZS, AH - 0.02, ZM0, m=0.045)
def tree_ok(x, z):
    return ins(x, z) and math.hypot(x - MOON[0], z - MOON[1]) > 0.17
rnd = random.Random(2412)
branches, perches = [], []
def grow(x, z, ang, length, r, d, curl):
    """Gnarled branch: 5 jittered, curling segments that steer back inside the arch, then 2-3 children and a side shoot."""
    pts, rr = [(x, z)], [r]
    a = ang
    for k in range(5):
        a += curl + rnd.uniform(-0.30, 0.30)
        step = length / 5
        ok = False
        for steer in ((0.0, 0.35, -0.35, 0.7, -0.7) if d >= 4 else (0.0,)):
            nx, nz = x + step * math.cos(a + steer), z + step * math.sin(a + steer)
            if tree_ok(nx, nz):
                a += steer; ok = True
                break
        if not ok:
            break
        x, z = nx, nz
        pts.append((x, z)); rr.append(max(r * (1 - 0.22 * (k + 1) / 5), 0.0025))
    if len(pts) < 2:
        return
    branches.append((pts, rr))
    if 0.006 < rr[-1] < 0.022 and abs(math.sin(a)) < 0.5:
        perches.append((pts[len(pts) // 2], rr[len(rr) // 2], a))
    if d > 0 and len(branches) < 900:
        nb = 3 if d >= 7 else (2 if rnd.random() < 0.55 else 3)
        for bi in range(nb):
            na = a + (bi - (nb - 1) / 2) * rnd.uniform(0.45, 0.95) + rnd.uniform(-0.15, 0.15)
            if d >= 5:
                na = min(max(na, math.radians(12)), math.radians(168))
            grow(x, z, na, length * rnd.uniform(0.70, 0.86), rr[-1] * 0.72, d - 1, rnd.uniform(-0.09, 0.09))
        if 2 <= d <= 6 and len(pts) >= 4 and rnd.random() < 0.6:
            m_ = len(pts) // 2
            grow(pts[m_][0], pts[m_][1], a + rnd.choice((-1, 1)) * rnd.uniform(0.7, 1.2), length * 0.55, rr[m_] * 0.6, d - 2, rnd.uniform(-0.1, 0.1))
grow(-0.03, ZM0 + 0.07, math.radians(92), 0.40, 0.048, 8, 0.0)
for ang, L in ((196, 0.16), (212, 0.10), (-16, 0.17), (-32, 0.09)):      # root flare into the hill
    grow(-0.03, ZM0 + 0.075, math.radians(ang), L, 0.018, 0, 0.0)
for pts, rr in branches:
    strand("brass_tree", [(x, YT + r * 0.55, z) for (x, z), r in zip(pts, rr)], rr)
hill = [(x, ZM0 + 0.055 + 0.022 * math.sin(3.1 * x + 0.4) + 0.012 * math.sin(7.3 * x)) for x in linspace(AX0 + 0.03, AX1 - 0.03, 40)]
xz_tube("brass_tree", hill, YT + 0.004, 0.006)
# gilt fillet just inside the arch, around the picture
xz_tube("brass_fine", [(AX0 + 0.034, ZM0 + 0.03)] + pointed_arch(AX0 + 0.034, AX1 - 0.034, AZS, AH - 0.034, 40) + [(AX1 - 0.034, ZM0 + 0.03)], YT + 0.002, 0.0032, cyclic=True)
# crescent moon
cx, cz = MOON
moon = [(cx + 0.105 * math.cos(math.radians(t)), cz + 0.105 * math.sin(math.radians(t))) for t in linspace(62, 298, 30)]
tx, tz = moon[-1][0], moon[-1][1]
d0 = 0.05; ri = math.hypot(tx - (cx + d0), tz - cz)
moon += [(cx + d0 + ri * math.cos(math.radians(t)), cz + ri * math.sin(math.radians(t))) for t in linspace(math.degrees(math.atan2(tz - cz, tx - cx - d0)) % 360, math.degrees(math.atan2(moon[0][1] - cz, moon[0][0] - cx - d0)), 24)]
flat(bm, moon, YT, YT + 0.006, B)
# stars: four-pointed brass stars and a few studs, kept clear of the branches
pts_all = [p for pts, rr in branches for p in pts]
def clear(x, z, dmin):
    return min(math.hypot(x - px, z - pz) for px, pz in pts_all) > dmin
nstar = ndot = 0
for _ in range(600):
    if nstar >= 9 and ndot >= 10: break
    x, z = rnd.uniform(AX0 + 0.06, AX1 - 0.06), rnd.uniform(2.10, 2.74)
    if not ins(x, z) or math.hypot(x - cx, z - cz) < 0.17: continue
    if nstar < 9 and clear(x, z, 0.06):
        R = rnd.uniform(0.013, 0.022)
        star = [(x + (R if k % 2 == 0 else R * 0.32) * math.cos(math.pi * k / 4 + math.pi / 2), z + (R if k % 2 == 0 else R * 0.32) * math.sin(math.pi * k / 4 + math.pi / 2)) for k in range(8)]
        flat(bm, star, YT, YT + 0.004, B); nstar += 1
    elif ndot < 10 and clear(x, z, 0.035):
        sphere(bm, (x, YT + 0.003, z), rnd.uniform(0.004, 0.007), B, 8, 6); ndot += 1
# crows perched on the limbs (black lacquer silhouettes)
CROW = [(1.00, 0.40), (0.87, 0.45), (0.80, 0.52), (0.70, 0.55), (0.62, 0.51), (0.45, 0.47), (0.28, 0.42), (0.10, 0.34),
        (-0.10, 0.25), (-0.16, 0.20), (0.02, 0.21), (0.20, 0.21), (0.33, 0.18), (0.39, 0.09), (0.40, 0.0), (0.45, 0.0),
        (0.46, 0.10), (0.52, 0.18), (0.64, 0.23), (0.75, 0.30), (0.85, 0.36), (0.90, 0.385)]
rnd.shuffle(perches)
perches.sort(key=lambda p: -p[1])
crows = []
for (px, pz), pr, pa in perches:
    if len(crows) >= 4: break
    s = rnd.uniform(0.17, 0.21); facing = rnd.choice((-1, 1))
    body = [(px + facing * (u - 0.43) * s, pz + pr * 0.8 + v * s) for u, v in CROW]
    if all(math.hypot(px - qx, pz - qz) > 0.26 for qx, qz in crows) and all(ins(bx, bz) for bx, bz in body) \
            and math.hypot(px - cx, pz - cz) > 0.25 and pz > ZM0 + 0.35:
        flat(bm, body, YT, YT + 0.014, E)
        sphere(bm, (px + facing * (0.80 - 0.43) * s, YT + 0.015, pz + pr * 0.8 + 0.47 * s), 0.0045, B, 8, 6)   # brass eye
        crows.append((px, pz))
log("tree branches", len(branches), "crows", len(crows), "stars", nstar, "studs", ndot)
# spandrel rosettes
for sx in (-1, 1):
    sphere(bm, (sx * 0.58, yf + 0.012, 2.72), 0.016, B, 10, 8)
    xz_tube("brass_fine", quatrefoil(sx * 0.58, 2.72, 0.045), yf + 0.008, 0.0040, cyclic=True)
# engaged half-columns between the arch and the lancets
for sx in (-1, 1):
    lathe(bm, COLN, sx * 0.685, yf + 0.012, 12, E, zs=1.44, zo=ZM0)
# flanking lancets: two stacked pointed panels on each side, quatrefoil and stud in each
for sx in (-1, 1):
    x0, x1 = (0.725, 0.965) if sx > 0 else (-0.965, -0.725)
    for zb, zs_, h in ((1.46, 1.86, 0.20), (2.10, 2.52, 0.24)):
        box(bm, x0 - 0.012, x1 + 0.012, yf, yf + 0.02, zb - 0.025, zb, E, 0.004)
        xz_tube("ebony_roll", [(x0, zb)] + pointed_arch(x0, x1, zs_, h, 18) + [(x1, zb)], yf + 0.012, 0.011)
        flat(bm, [(x0 + 0.014, zb + 0.004)] + pointed_arch(x0 + 0.014, x1 - 0.014, zs_, h - 0.012, 18) + [(x1 - 0.014, zb + 0.004)], yf, yf + 0.005, I)
        c = ((x0 + x1) / 2, (zb + zs_) / 2 + 0.04)
        xz_tube("brass_fine", quatrefoil(c[0], c[1], 0.062), yf + 0.009, 0.0042, cyclic=True)
        sphere(bm, (c[0], yf + 0.010, c[1]), 0.012, B, 10, 8)
        xz_tube("brass_fine", circle(c[0], zs_ + h * 0.45, 0.026, 24), yf + 0.009, 0.0035, cyclic=True)
        xz_tube("brass_fine", [(x0 + 0.03, zb + 0.03)] + pointed_arch(x0 + 0.03, x1 - 0.03, zs_, h - 0.026, 18) + [(x1 - 0.03, zb + 0.03)], yf + 0.007, 0.0028, cyclic=True)
# crest frieze: nine pierced roundels with quatrefoils, studs between, crowned by a moulding under the tester
box(bm, -0.99, 0.99, yf, yf + 0.03, 2.86, 2.92, E, 0.008)
for k, x in enumerate(linspace(-0.88, 0.88, 9)):
    flat(bm, circle(x, 3.07, 0.074, 32), yf, yf + 0.005, I)
    xz_tube("ebony_roll", circle(x, 3.07, 0.080, 32), yf + 0.012, 0.012, cyclic=True)
    xz_tube("brass_fine", quatrefoil(x, 3.07, 0.055), yf + 0.008, 0.0042, cyclic=True)
    sphere(bm, (x, yf + 0.010, 3.07), 0.010, B, 8, 6)
    if k < 8:
        sphere(bm, (x + 0.11, yf + 0.008, 3.07), 0.012, B, 10, 8)
box(bm, -1.0, 1.0, yf, yf + 0.045, 3.22, Z_TEST, E, 0.01)

# ---------------------------------------------------------------- footboard, rails, arched foot corner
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
for x in linspace(-0.9, 0.9, 7):                   # studs on the capping rail
    sphere(bm, (x, 2.478, 1.065), 0.010, B, 8, 6)
COL.append(("footboard", (-1.05, 1.05, 2.365, 2.475, 0.28, 1.09)))
for sx in (-1, 1):
    fly = [(sx * 0.80, 2.466, 0.42), (sx * 0.62, 2.466, 0.62), (sx * 0.40, 2.466, 0.50), (sx * 0.22, 2.466, 0.64), (sx * 0.12, 2.466, 0.58)]
    strand("brass_fine", fly, [0.008, 0.007, 0.0055, 0.004, 0.0025])
for sx in (-1, 1):
    x0, x1 = (0.995, 1.055) if sx > 0 else (-1.055, -0.995)
    box(bm, x0, x1, 0.115, 2.355, 0.30, 0.50, E, 0.008)
    xo = 1.055 if sx > 0 else -1.061
    box(bm, xo, xo + 0.006, 0.25, 2.22, 0.34, 0.46, I, 0.0015)
    COL.append(("rail", (min(x0, x1) - .005, max(x0, x1) + .005, 0.11, 2.36, 0.30, 0.50)))
box(bm, -0.995, 0.995, 0.10, 2.38, 0.42, 0.46, E)
# -x: arched panel at the foot corner, in the side plane, with an inlaid medallion
arm = [(1.96, 0.50)] + [(1.96 + 0.395 * t, 0.62 + 0.40 * math.sin(t * math.pi / 2)) for t in linspace(0, 1, 24)] + [(2.355, 0.50)]
outline_x(bm, arm, -1.06, -1.0, E)
outline_x(bm, circle(2.18, 0.72, 0.075, 32), -1.064, -1.06, I)
yz_tube("brass_fine", circle(2.18, 0.72, 0.080, 32), -1.066, 0.005, cyclic=True)
sphere(bm, (-1.068, 2.18, 0.72), 0.014, B, 10, 8)
COL.append(("footarm", (-1.07, -0.99, 1.95, 2.36, 0.5, 1.03)))

# ---------------------------------------------------------------- seat built into the frame on +x
box(bm, SX0, SX1 - 0.045, SY0, SY1, ZD - 0.05, ZD, E, 0.005)                      # deck
box(bm, SX1 - 0.05, SX1, SY0 - 0.05, SY1 + 0.05, 0.14, ZD + 0.03, E, 0.012)       # outer apron
box(bm, SX1, SX1 + 0.005, SY0 + 0.05, SY1 - 0.05, 0.20, 0.36, I, 0.0015)
for y in linspace(SY0 + 0.12, SY1 - 0.12, 9):
    sphere(bm, (SX1 + 0.008, y, 0.28), 0.011, B, 8, 6)
box(bm, SX0 + 0.02, SX1 - 0.05, SY0 - 0.05, SY1 + 0.05, 0.14, 0.18, E, 0.006)     # lower stretcher
LEG_S = [(0.03, 0.0), (0.044, 0.015), (0.038, 0.05), (0.029, 0.08), (0.035, 0.11), (0.042, 0.13), (0.042, 0.14)]
for y in linspace(SY0 - 0.02, SY1 + 0.02, 4):
    lathe(bm, LEG_S, SX1 - 0.03, y, 14, E)
sarm = [(SX0, 0.14)] + [(SX0 + (SX1 - SX0) * t, 0.48 + 0.32 * math.cos(t * math.pi / 2)) for t in linspace(0, 1, 28)] + [(SX1, 0.14)]
for yy0, yy1, face, ym in ((SY0 - 0.05, SY0, SY0 - 0.05, -1), (SY1, SY1 + 0.05, SY1 + 0.05, 1)):
    outline(bm, sarm, yy0, yy1, E)
    yo = face + ym * 0.004
    outline(bm, circle(SX0 + 0.30, 0.44, 0.075, 32), min(face, yo), max(face, yo), I)
    xz_tube("brass_fine", circle(SX0 + 0.30, 0.44, 0.080, 32), face + ym * 0.006, 0.005, cyclic=True)
    sphere(bm, (SX0 + 0.30, face + ym * 0.008, 0.44), 0.014, B, 10, 8)
    lathe(bm, URN, SX1 - 0.025, (yy0 + yy1) / 2, 12, B, zs=0.35, rs=0.6, zo=0.475)        # brass knob on the scroll end
CW_, CD_, CH_ = SX1 - SX0 - 0.10, SY1 - SY0 - 0.04, 0.13
CC = ((SX0 + SX1 - 0.05) / 2, (SY0 + SY1) / 2, ZD + CH_ / 2)
COL.append(("seat", (SX0, SX1 + 0.01, SY0 - 0.06, SY1 + 0.06, 0.0, ZD + CH_)))
COL.append(("seatarm", (SX0, SX1, SY0 - 0.06, SY0, 0.14, 0.80)))
COL.append(("seatarm", (SX0, SX1, SY1, SY1 + 0.06, 0.14, 0.80)))

# ---------------------------------------------------------------- tester: architrave, spindle frieze in oxblood bays, dentils, crown
X0, X1, Y0, Y1 = -1.18, 1.18, -0.03, 2.50
frame4(bm, X0, X1, Y0, Y1, Z_TEST, 3.44, 0.10, E, 0.006)
frame4(bm, X0 - 0.02, X1 + 0.02, Y0 - 0.02, Y1 + 0.02, 3.40, 3.44, 0.12, E, 0.006)      # architrave lip
box(bm, -1.07, 1.07, Y1, Y1 + 0.006, 3.33, 3.39, I, 0.002)
for sx in (-1, 1):
    xo = X1 if sx > 0 else X0 - 0.006
    box(bm, xo, xo + 0.006, 0.08, 2.39, 3.33, 3.39, I, 0.002)
# oxblood back boards behind the spindles, dies splitting the runs into bays
box(bm, -1.07, 1.07, 2.395, 2.405, 3.44, 3.62, I)
box(bm, -1.07, 1.07, 0.065, 0.075, 3.44, 3.62, I)
for sx in (-1, 1):
    box(bm, sx * 1.08 - 0.005, sx * 1.08 + 0.005, 0.08, 2.39, 3.44, 3.62, I)
for p0, p1 in (((-1.07, 2.45), (1.07, 2.45)), ((-1.07, 0.02), (1.07, 0.02)), ((-1.13, 0.10), (-1.13, 2.37)), ((1.13, 0.10), (1.13, 2.37))):
    balusters(p0, p1, 3.44, 0.18, 0.075, 0.016, seg=8)
for x in (-0.54, 0.0, 0.54):
    box(bm, x - 0.035, x + 0.035, 2.40, 2.50, 3.44, 3.62, E, 0.004)
    box(bm, x - 0.035, x + 0.035, -0.03, 0.075, 3.44, 3.62, E, 0.004)
    sphere(bm, (x, 2.505, 3.53), 0.013, B, 10, 8)
for y in (0.66, 1.235, 1.81):
    for sx in (-1, 1):
        box(bm, sx * 1.13 - 0.05, sx * 1.13 + 0.05, y - 0.035, y + 0.035, 3.44, 3.62, E, 0.004)
        sphere(bm, (sx * 1.185, y, 3.53), 0.013, B, 10, 8)
frame4(bm, -1.17, 1.17, -0.02, 2.49, 3.62, 3.66, 0.08, E, 0.006)
for sx in (-1, 1):
    for py in (0.035, 2.435):
        box(bm, sx * 1.12 - 0.065, sx * 1.12 + 0.065, py - 0.065, py + 0.065, 3.44, 3.66, E, 0.006)
        sphere(bm, (sx * 1.188, py, 3.53), 0.016, B, 10, 8)
# dentil course under the crown on the three visible sides
for x in linspace(-1.16, 1.16, 47):
    box(bm, x - 0.011, x + 0.011, 2.49, 2.515, 3.635, 3.66, E, 0.002)
for y in linspace(0.0, 2.47, 50):
    for sx in (-1, 1):
        box(bm, sx * 1.17 - 0.0125 + sx * 0.0125, sx * 1.17 + 0.0125 + sx * 0.0125, y - 0.011, y + 0.011, 3.635, 3.66, E, 0.002)
frame4(bm, -1.19, 1.19, -0.04, 2.51, 3.66, 3.69, 0.12, E, 0.008)
frame4(bm, -1.21, 1.21, -0.06, 2.53, 3.69, 3.72, 0.14, E, 0.01)
frame4(bm, -1.235, 1.235, -0.085, 2.555, 3.72, 3.765, 0.17, E, 0.012)
frame4(bm, -1.215, 1.215, -0.065, 2.535, 3.765, 3.80, 0.15, E, 0.01)
box(bm, -1.08, 1.08, 0.07, 2.40, 3.31, 3.33, V)
frame_obj = finish("NB_Frame", bm, FRAME_MATS, "Frame")
frame_obj.data.set_sharp_from_angle(angle=math.radians(40))
flush_tubes("NB_EbonyRoll", "ebony_roll", "Ebony", "Frame", res=2)
flush_tubes("NB_BrassFine", "brass_fine", "Brass", "Frame", res=1)
flush_tubes("NB_BrassBead", "brass_bead", "Brass", "Frame", res=2)
flush_tubes("NB_BrassTree", "brass_tree", "Brass", "Frame", res=1)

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
for k, b in COL:
    make_collider(proxy(k, b))
make_collider(mattress, 20.0)

def grid(name, rows, cols, pos_fn, uv_fn, mats, group, pins=None, mat_fn=None):
    bmg = bmesh.new()
    uvl = bmg.loops.layers.uv.verify()
    vs = [[bmg.verts.new(pos_fn(i, j)) for j in range(cols)] for i in range(rows)]
    for i in range(rows - 1):
        for j in range(cols - 1):
            f = bmg.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = uv_fn(ii, jj)
            if mat_fn: f.material_index = mat_fn(i, j)
    bmesh.ops.recalc_face_normals(bmg, faces=bmg.faces[:])
    o = finish(name, bmg, mats if isinstance(mats, list) else [mats], group)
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

# the seat cushion belongs to the frame mesh: black velvet, buttoned with brass
bms = bmesh.new()
pillow(bms, CW_, CD_, CH_, Matrix.Translation(CC), 0, cuts=12, puffpow=4.0)
for gx in (-0.12, 0.12):
    for gy in linspace(-CD_ / 2 + 0.16, CD_ / 2 - 0.16, 6):
        m_ = max(abs(gx) / (CW_ / 2), abs(gy) / (CD_ / 2))
        ztop = CC[2] + CH_ / 2 * max(1.0 - 0.88 * m_ ** 4.0, 0.10)
        sphere(bms, (CC[0] + gx, CC[1] + gy, ztop - 0.006), 0.010, 1, 8, 6)
cush = finish("NB_SeatCushion", bms, ["Velvet", "Brass"], "Frame")

# ---------------------------------------------------------------- curtains hung from the top, tied back to every post
def lerp2(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def panel(name, top, ztop, tie, ztie, flo, pool_dir, pool_len, fabric_w, npl, cols,
          row=0.04, cap_top=0.03, cap=0.08, slack=1.05, seed=0, border=5):
    rnd_ = random.Random(seed)
    L1 = (ztop - ztie) * slack
    L2 = ztie * slack
    S = L1 + L2 + pool_len
    rows = int(S / row) + 1
    pd = Vector((pool_dir[0], pool_dir[1], 0)).normalized()
    amps = [0.7 + 0.3 * rnd_.random() for _ in range(npl + 2)]
    def line(s):
        if s <= L1:
            t = s / L1; e = t ** 1.5
            return lerp2(top[0], tie[0], e), lerp2(top[1], tie[1], e), ztop + (ztie - ztop) * t
        if s <= L1 + L2:
            t = (s - L1) / L2; e = t ** 0.8
            return lerp2(tie[0], flo[0], e), lerp2(tie[1], flo[1], e), ztie * (1 - t)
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
        uw = u + 0.03 * math.sin(2 * math.pi * 2.3 * u + seed) + 0.015 * math.sin(2 * math.pi * 5.1 * u + 2.0 * seed)
        k = min(max(uw * npl, 0.0), npl)
        a = amps[int(k)] * (1 - (k % 1)) + amps[min(int(k) + 1, npl + 1)] * (k % 1)
        off = d * a * math.sin(2 * math.pi * k + 0.45 * math.sin(s * 1.7 + seed))
        dp = max(0.0, s - L1 - L2)
        fade = math.exp(-dp / 0.05)
        spread = 0.6 * dp * (2 * u - 1)
        zz = z + (abs(off) * 0.6 * (1 - fade) if dp > 0 else 0.0)
        return (p0[0] + dx * u + tx * spread + nx * off * fade, p0[1] + dy * u + ty * spread + ny * off * fade, zz)
    tr = L1 / row
    tie_rows = {int(round(tr)) - 1, int(round(tr)), int(round(tr)) + 1}
    hem = int((L1 + L2) / row) - 2
    return grid(name, rows, cols, pos, lambda i, j: (fabric_w * j / (cols - 1), min(i * row, S)), ["Tulle", "Lace"], "Drapes",
                pins=lambda i, j: i == 0 or i in tie_rows,
                mat_fn=lambda i, j: 1 if (j >= cols - 1 - border or i >= hem) else 0)

hang, ties = [], []
ZTOP = 3.28
for sx in (-1, 1):
    hang.append(panel("NB_CurtSideHead%+d" % sx, ((sx * 1.15, 0.14), (sx * 1.15, 1.235)), ZTOP,
                      ((sx * 1.205, 0.13), (sx * 1.225, 0.27)), ZTIE, ((sx * 1.20, 0.06), (sx * 1.36, 0.28)),
                      (sx * 1.0, -0.25), 0.22, 1.9, 8, 52, seed=11 + sx))
    ties.append((sx * 1.215, 0.20))
    hang.append(panel("NB_CurtSideFoot%+d" % sx, ((sx * 1.15, 2.33), (sx * 1.15, 1.235)), ZTOP,
                      ((sx * 1.205, 2.34), (sx * 1.225, 2.20)), ZTIE, ((sx * 1.20, 2.42), (sx * 1.36, 2.20)),
                      (sx * 1.0, 0.25), 0.22, 1.9, 8, 52, seed=21 + sx))
    ties.append((sx * 1.215, 2.27))
    hang.append(panel("NB_CurtFoot%+d" % sx, ((sx * 1.02, 2.46), (sx * 0.01, 2.46)), ZTOP,
                      ((sx * 1.17, 2.53), (sx * 1.04, 2.57)), ZTIE, ((sx * 1.24, 2.58), (sx * 0.92, 2.70)),
                      (sx * 0.2, 1.0), 0.25, 1.7, 8, 50, seed=31 + sx))
    ties.append((sx * 1.105, 2.55))
for o in hang:
    cloth(o, 0.07, 6, 0.06, 2.0, 6, pinned=True)

# tulle throw: dropped over the footboard gallery, spilling to the floor
TL, TW = 2.6, 0.94
S0, D = Vector((0.10, 1.05)), Vector((0.10, 1.0)).normalized()
Nrm = Vector((-D.y, D.x))
rows, cols = int(TL / 0.04) + 1, int(TW / 0.035) + 1
throw = grid("NB_Throw", rows, cols,
             lambda i, j: (*(S0 + D * (TL * i / (rows - 1)) + Nrm * (-TW / 2 + TW * j / (cols - 1))), 1.25 + 0.02 * math.sin(i * 0.5) * math.sin(j * 0.9)),
             lambda i, j: (TW * j / (cols - 1), TL * i / (rows - 1)), ["Tulle", "Lace"], "Drapes",
             mat_fn=lambda i, j: 1 if (j < 2 or j >= cols - 3 or i >= rows - 4) else 0)
cloth(throw, 0.05, 5, 0.03, 2.0, 7)
simulate(hang + [throw])

# lace valance (scalloped swags) around the top, in front of the curtain heads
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
ribbon("NB_Valance_Foot", (-1.18, 2.507), (1.18, 2.507), 3.315, (0, 1), 4, 0.18, 0.34, "Lace")
ribbon("NB_Valance_L", (-1.187, -0.03), (-1.187, 2.50), 3.315, (1, 0), 4, 0.18, 0.34, "Lace")
ribbon("NB_Valance_R", (1.187, -0.03), (1.187, 2.50), 3.315, (1, 0), 4, 0.18, 0.34, "Lace")

# oxblood satin tie-backs around each gathered curtain
bmt = bmesh.new()
for x, y in ties:
    bmesh.ops.create_cone(bmt, cap_ends=False, cap_tris=False, segments=24, radius1=0.09, radius2=0.09, depth=0.045,
                          matrix=Matrix.Translation((x, y, ZTIE)), calc_uvs=True)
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
    log(act.name, "verts", len(act.data.vertices), "tris", sum(len(p.vertices) - 2 for p in act.data.polygons), "mats", [m.name for m in act.data.materials])

for o in scene.objects: o.select_set(o in final)
fbx = os.path.join(OUT, "NoirBed.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_mesh_modifiers=True,
                         add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
log("exported", fbx, os.path.getsize(fbx))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "noir_bed.blend"))

# workbench previews: overall (materials), back panel (clay + cavity), seat side (materials)
def shot(fname, loc, target, lens, clay=False, res=(1200, 1500)):
    cam = bpy.data.objects.get("PreviewCam")
    if cam is None:
        cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")); coll.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'; sh.show_cavity = True; sh.show_shadows = True
    sh.cavity_type = 'BOTH'
    if clay:
        sh.color_type = 'SINGLE'; sh.single_color = (0.80, 0.77, 0.72)
    else:
        sh.color_type = 'MATERIAL'
    scene.render.resolution_x, scene.render.resolution_y = res
    if scene.world is None:
        w = bpy.data.worlds.new("W"); scene.world = w
    scene.world.color = (0.55, 0.55, 0.58)
    scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    log("preview", fname)
try:
    shot("noir_bed_preview.png", (3.6, 5.6, 2.5), (0.25, 1.2, 1.55), 32)
    shot("noir_bed_preview_back.png", (0.0, 2.25, 2.05), (0.0, 0.0, 2.02), 26, clay=True, res=(1400, 1500))
    shot("noir_bed_preview_seat.png", (3.4, 1.0, 1.35), (1.2, 1.25, 0.75), 30, res=(1500, 1100))
except Exception as e:
    log("preview failed:", e)
log("DONE")
