# Hiat: noir bed v4, after William Burges's Golden Bed (1879, V&A) as Nikita picked it (17 Dec). Square panelled posts
# with Gothic niches, tongue-and-groove headboard with a marquetry night (brass tree, crows, mother-of-pearl moon and
# stars) between two pointed black mirrors, a frieze of small mirrors, quarter-round griffin brackets, broken baluster
# galleries, the seat built into the window-side gap, a crescent-and-crows footboard, and a half-tester crown on the
# head posts from which black lace and tulle veils fall, tied back at the foot posts and the head posts.
# Design brief: claude.ai/artifact/Gi2DagNECQgJUXJrJxpioc. v3 (noir_bed.py) stays untouched.
# Run: blender -b --factory-startup --python noir_bed_v4.py -- <out_dir> [frames]   (set NOIRBED_EEVEE=1 for noir renders)
# Units: metres. Bed head at y=0 (against the wall), foot toward +y, x = width, z up. Pivot = floor, head-centre.
import bpy, bmesh, math, random, sys, os, time
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.dirname(os.path.abspath(__file__))
FRAMES = int(argv[1]) if len(argv) > 1 else 70
T0 = time.time()
def log(*a):
    print("[NOIRBED4 %6.1fs]" % (time.time() - T0), *a, flush=True)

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


# ================================================================ v4 additions
for n, c, r, mt in (("Mirror", (0.02, 0.02, 0.025), 0.04, 1), ("Nacre", (0.78, 0.76, 0.74), 0.15, 0),
                    ("Obsidian", (0.01, 0.01, 0.012), 0.03, 0)):
    material(n, c, r, mt)
def shade_extras():
    """Viewport/Eevee-only looks (alpha, thin film, lace holes). Material slot names are what Unreal keys on."""
    for name, alpha in (("Tulle", 0.28), ("Lace", 0.9)):
        m = MAT[name]
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
        try:
            nt = m.node_tree; b = nt.nodes["Principled BSDF"]
            if name == "Lace":
                uv = nt.nodes.new("ShaderNodeTexCoord")
                vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = 'DISTANCE_TO_EDGE'
                vor.inputs["Scale"].default_value = 70.0
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.05; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
                ramp.color_ramp.elements[1].position = 0.10; ramp.color_ramp.elements[1].color = (0.12, 0.12, 0.12, 1)
                nt.links.new(uv.outputs["UV"], vor.inputs["Vector"])
                nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
                nt.links.new(ramp.outputs["Color"], b.inputs["Alpha"])
            else:
                b.inputs["Alpha"].default_value = alpha
            b.inputs["Specular IOR Level"].default_value = 0.6
        except Exception as e:
            log("shade", name, e)
    try:
        b = MAT["Nacre"].node_tree.nodes["Principled BSDF"]
        b.inputs["Thin Film Thickness"].default_value = 420.0
        b.inputs["Coat Weight"].default_value = 0.6
    except Exception as e:
        log("nacre", e)
    try:
        for n in ("Ebony", "Obsidian"):
            MAT[n].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.5
    except Exception:
        pass
shade_extras()

# ---------------------------------------------------------------- dimensions (same footprint and pivot as v3)
PX, PYH, PYF = 1.08, 0.06, 2.40          # post centres
HW, FWD = 0.075, 0.065                   # half widths: head posts, foot posts
Z_HEAD, Z_FOOT, Z_CROWN = 2.50, 1.30, 3.15
ZTIE_FOOT, ZTIE_HEAD = 1.10, 1.25
SX0, SX1, SY0, SY1, ZD = 1.06, 1.68, 0.56, 1.76, 0.42   # built-in seat on +x (window side)
COL = []
E, B, I, V, M, N, O = range(7)
FRAME_MATS = ["Ebony", "Brass", "Inlay", "Velvet", "Mirror", "Nacre", "Obsidian"]
bm = bmesh.new()

BUN = [(0.03, 0.0), (0.058, 0.012), (0.07, 0.04), (0.062, 0.085), (0.05, 0.10)]
COLN = [(0.016, 0.0), (0.016, 0.05), (0.011, 0.09), (0.009, 0.14), (0.009, 0.86), (0.011, 0.90), (0.017, 0.95), (0.017, 1.0)]
URN = [(0.02, 0.0), (0.05, 0.02), (0.034, 0.05), (0.058, 0.10), (0.064, 0.13), (0.04, 0.17), (0.014, 0.20),
       (0.026, 0.215), (0.012, 0.235), (0.003, 0.29)]
COLLAR = [(0.0, 0.0), (0.05, 0.0), (0.058, 0.02), (0.04, 0.035), (0.03, 0.05), (0.045, 0.065), (0.0, 0.066)]
SHAFT = [(0.04, 0.0), (0.06, 0.02), (0.06, 0.05), (0.04, 0.08), (0.034, 0.12), (0.034, 0.30), (0.046, 0.33), (0.046, 0.36),
         (0.034, 0.39), (0.034, 0.58), (0.05, 0.61), (0.066, 0.64), (0.066, 0.65)]

def plate(pts, axis, c, t, mi):
    """Thin plate on a face: pts are (u, z); axis 'y' -> u = x, plate spans y in [c, c+t]; axis 'x' -> u = y."""
    a, b = (c, c + t) if t > 0 else (c + t, c)
    if axis == 'y':
        flat(bm, pts, a, b, mi)
    else:
        outline_x(bm, dedupe(pts), a, b, mi)
def tube(key, pts, axis, c, r, cyclic=False):
    (xz_tube if axis == 'y' else yz_tube)(key, pts, c, r, cyclic)

def niche(axis, face, d, u, z0, z1, w=0.085):
    """Gothic niche on a post face: oxblood ground, mother-of-pearl lancet, brass bead above (Burges' glazed recesses)."""
    h = w * 0.9
    ground = [(u - w / 2, z0)] + pointed_arch(u - w / 2, u + w / 2, z1 - h, h, 12) + [(u + w / 2, z0)]
    plate(ground, axis, face, d * 0.004, I)
    lw = w * 0.42
    lan = [(u - lw / 2, z0 + 0.03)] + pointed_arch(u - lw / 2, u + lw / 2, z1 - h - 0.02, h * 0.7, 10) + [(u + lw / 2, z0 + 0.03)]
    plate(lan, axis, face + d * 0.004, d * 0.003, N)
    tube("brass_fine", [(u - w / 2, z0)] + pointed_arch(u - w / 2, u + w / 2, z1 - h, h, 12) + [(u + w / 2, z0)], axis, face + d * 0.005, 0.0035, cyclic=True)
    c = (u, face + d * 0.010, z1 + 0.03) if axis == 'y' else (face + d * 0.010, u, z1 + 0.03)
    sphere(bm, (c[0], c[1], c[2]) if axis == 'y' else c, 0.010, B, 8, 6)

def post(x, py, hw, ztop, niches):
    lathe(bm, BUN, x, py, 16, E)
    box(bm, x - hw, x + hw, py - hw, py + hw, 0.10, ztop, E, 0.008)
    for z0, z1 in ((0.10, 0.15), (0.40, 0.45), (ztop - 0.08, ztop)):
        box(bm, x - hw - .01, x + hw + .01, py - hw - .01, py + hw + .01, z0, z1, E, 0.006)
    for z0, z1 in niches:
        for axis, face, d, u in (('y', py - hw, -1, x), ('y', py + hw, 1, x), ('x', x - hw, -1, py), ('x', x + hw, 1, py)):
            niche(axis, face, d, u, z0, z1)
    for z in (0.425, ztop - 0.04):                       # brass studs on the mouldings
        for axis, face, d, u in (('y', py - hw - .01, -1, x), ('y', py + hw + .01, 1, x), ('x', x - hw - .01, -1, py), ('x', x + hw + .01, 1, py)):
            sphere(bm, (u, face + d * 0.006, z) if axis == 'y' else (face + d * 0.006, u, z), 0.011, B, 8, 6)
    COL.append(("post", (x - hw, x + hw, py - hw, py + hw, 0.0, ztop)))

def finial(x, y, z, s=1.0):
    lathe(bm, COLLAR, x, y, 16, B, zs=s, rs=s, zo=z)
    sphere(bm, (x, y, z + 0.066 * s + 0.045 * s), 0.05 * s, O, 18, 12)
    lathe(bm, [(0.008, 0.0), (0.012, 0.01), (0.002, 0.06)], x, y, 8, B, zs=s, rs=s, zo=z + 0.066 * s + 0.09 * s)

# ---------------------------------------------------------------- posts
for sx in (-1, 1):
    post(sx * PX, PYH, HW, Z_HEAD, ((0.55, 0.95), (1.45, 1.95)))
    post(sx * PX, PYF, FWD, Z_FOOT, ((0.55, 0.95),))
    finial(sx * PX, PYF, Z_FOOT, 0.9)
    lathe(bm, SHAFT, sx * PX, PYH, 18, E, zo=Z_HEAD)    # turned shaft carrying the half-tester crown
    COL.append(("shaft", (sx * PX - .06, sx * PX + .06, PYH - .06, PYH + .06, Z_HEAD, Z_CROWN)))

# ---------------------------------------------------------------- headboard
XB, YB0, YB1 = PX - HW, 0.02, 0.08
yf = YB1
box(bm, -XB, XB, YB0, YB1, 0.30, 2.50, E, 0.004)
COL.append(("headboard", (-XB, XB, 0.0, 0.12, 0.30, 2.54)))
# lower register: tongue-and-groove boarding (Burges' pine boards, here ebony), brass bead at each joint top
nb = 22
for k in range(nb):
    x0 = -0.99 + 1.98 * k / nb; x1 = -0.99 + 1.98 * (k + 1) / nb
    box(bm, x0 + 0.002, x1 - 0.002, yf, yf + 0.012, 0.46, 1.30, E, 0.004)
    if k:
        sphere(bm, (x0, yf + 0.012, 1.27), 0.006, B, 8, 6)
box(bm, -1.0, 1.0, yf, yf + 0.03, 0.42, 0.46, E, 0.006)
box(bm, -1.0, 1.0, yf, yf + 0.035, 1.30, 1.38, E, 0.008)
for x in linspace(-0.97, 0.97, 49):
    sphere(bm, (x, yf + 0.037, 1.34), 0.0075, B, 8, 6)

# picture register: marquetry night (tree, crows, moon) between two pointed black mirrors
PZ0, PZ1, PXH = 1.42, 2.22, 0.50
box(bm, -PXH - 0.03, PXH + 0.03, yf, yf + 0.03, PZ0 - 0.03, PZ0, E, 0.005)
tube("ebony_roll", [(-PXH, PZ0), (-PXH, PZ1), (PXH, PZ1), (PXH, PZ0)], 'y', yf + 0.018, 0.016, cyclic=True)
tube("brass_bead", [(-PXH - 0.034, PZ0 - 0.02), (-PXH - 0.034, PZ1 + 0.034), (PXH + 0.034, PZ1 + 0.034), (PXH + 0.034, PZ0 - 0.02)], 'y', yf + 0.010, 0.006, cyclic=True)
flat(bm, [(-PXH + 0.01, PZ0 + 0.005), (PXH - 0.01, PZ0 + 0.005), (PXH - 0.01, PZ1 - 0.01), (-PXH + 0.01, PZ1 - 0.01)], yf, yf + 0.006, I)
YT = yf + 0.006
MOON = (0.27, 2.02)
def ins(x, z):
    return -PXH + 0.07 < x < PXH - 0.07 and PZ0 + 0.03 < z < PZ1 - 0.06
def tree_ok(x, z):
    return ins(x, z) and math.hypot(x - MOON[0], z - MOON[1]) > 0.15
rnd = random.Random(2412)
branches, perches = [], []
def grow(x, z, ang, length, r, d, curl):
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
    if d > 0 and len(branches) < 300:
        nb_ = 3 if d >= 7 else (2 if rnd.random() < 0.55 else 3)
        for bi in range(nb_):
            na = a + (bi - (nb_ - 1) / 2) * rnd.uniform(0.45, 0.95) + rnd.uniform(-0.15, 0.15)
            if d >= 5:
                na = min(max(na, math.radians(12)), math.radians(168))
            grow(x, z, na, length * rnd.uniform(0.70, 0.86), rr[-1] * 0.72, d - 1, rnd.uniform(-0.09, 0.09))
        if 2 <= d <= 6 and len(pts) >= 4 and rnd.random() < 0.6:
            m_ = len(pts) // 2
            grow(pts[m_][0], pts[m_][1], a + rnd.choice((-1, 1)) * rnd.uniform(0.7, 1.2), length * 0.55, rr[m_] * 0.6, d - 2, rnd.uniform(-0.1, 0.1))
grow(-0.06, PZ0 + 0.07, math.radians(86), 0.30, 0.038, 7, 0.0)
for ang, L in ((196, 0.15), (214, 0.09), (-16, 0.16), (-34, 0.09)):
    grow(-0.08, PZ0 + 0.075, math.radians(ang), L, 0.016, 0, 0.0)
for pts, rr in branches:
    strand("brass_tree", [(x, YT + r * 0.55, z) for (x, z), r in zip(pts, rr)], rr)
hill = [(x, PZ0 + 0.05 + 0.02 * math.sin(3.1 * x + 0.4) + 0.01 * math.sin(7.3 * x)) for x in linspace(-PXH + 0.03, PXH - 0.03, 40)]
xz_tube("brass_tree", hill, YT + 0.004, 0.006)
cx, cz = MOON                                         # mother-of-pearl crescent
moon = [(cx + 0.095 * math.cos(math.radians(t)), cz + 0.095 * math.sin(math.radians(t))) for t in linspace(62, 298, 30)]
tx, tz = moon[-1]
d0 = 0.045; ri = math.hypot(tx - (cx + d0), tz - cz)
moon += [(cx + d0 + ri * math.cos(math.radians(t)), cz + ri * math.sin(math.radians(t))) for t in linspace(math.degrees(math.atan2(tz - cz, tx - cx - d0)) % 360, math.degrees(math.atan2(moon[0][1] - cz, moon[0][0] - cx - d0)), 24)]
flat(bm, moon, YT, YT + 0.006, N)
pts_all = [p for pts, rr in branches for p in pts]
def clear(x, z, dmin):
    return min(math.hypot(x - px, z - pz) for px, pz in pts_all) > dmin
nstar = ndot = 0
for _ in range(800):
    if nstar >= 11 and ndot >= 14: break
    x, z = rnd.uniform(-PXH + 0.05, PXH - 0.05), rnd.uniform(1.70, PZ1 - 0.05)
    if not ins(x, z) or math.hypot(x - cx, z - cz) < 0.15: continue
    if nstar < 11 and clear(x, z, 0.035):
        R = rnd.uniform(0.012, 0.02)
        star = [(x + (R if k % 2 == 0 else R * 0.32) * math.cos(math.pi * k / 4 + math.pi / 2), z + (R if k % 2 == 0 else R * 0.32) * math.sin(math.pi * k / 4 + math.pi / 2)) for k in range(8)]
        flat(bm, star, YT, YT + 0.004, N); nstar += 1
    elif ndot < 14 and clear(x, z, 0.02):
        sphere(bm, (x, YT + 0.003, z), rnd.uniform(0.004, 0.006), N, 8, 6); ndot += 1
CROW = [(1.00, 0.40), (0.87, 0.45), (0.80, 0.52), (0.70, 0.55), (0.62, 0.51), (0.45, 0.47), (0.28, 0.42), (0.10, 0.34),
        (-0.10, 0.25), (-0.16, 0.20), (0.02, 0.21), (0.20, 0.21), (0.33, 0.18), (0.39, 0.09), (0.40, 0.0), (0.45, 0.0),
        (0.46, 0.10), (0.52, 0.18), (0.64, 0.23), (0.75, 0.30), (0.85, 0.36), (0.90, 0.385)]
def crow(px, pz, s, facing, y0, depth, eye=True):
    body = [(px + facing * (u - 0.43) * s, pz + v * s) for u, v in CROW]
    if facing < 0: body.reverse()
    flat(bm, body, y0, y0 + depth, E)
    if eye:
        sphere(bm, (px + facing * (0.80 - 0.43) * s, y0 + depth + 0.001, pz + 0.47 * s), 0.004, N, 8, 6)
    return body
rnd.shuffle(perches)
perches.sort(key=lambda p: -p[1])
crows = []
for (px, pz), pr, pa in perches:
    if len(crows) >= 4: break
    s = rnd.uniform(0.12, 0.15); facing = rnd.choice((-1, 1))
    body = [(px + facing * (u - 0.43) * s, pz + pr * 0.8 + v * s) for u, v in CROW]
    if all(math.hypot(px - qx, pz - qz) > 0.17 for qx, qz in crows) and all(ins(bx, bz) for bx, bz in body) \
            and math.hypot(px - cx, pz - cz) > 0.18 and pz > PZ0 + 0.18:
        crow(px, pz + pr * 0.8, s, facing, YT, 0.014)
        crows.append((px, pz))
log("tree branches", len(branches), "crows", len(crows), "stars", nstar, "studs", ndot)

# engaged colonnettes and the pointed black mirrors either side
for sx in (-1, 1):
    lathe(bm, COLN, sx * (PXH + 0.065), yf + 0.012, 12, E, zs=PZ1 - PZ0 + 0.06, zo=PZ0 - 0.03)
    x0, x1 = (0.60, 0.94) if sx > 0 else (-0.94, -0.60)
    zs_, h = 2.02, 0.20
    box(bm, x0 - 0.015, x1 + 0.015, yf, yf + 0.02, PZ0 - 0.03, PZ0, E, 0.004)
    shape = [(x0, PZ0)] + pointed_arch(x0, x1, zs_, h, 20) + [(x1, PZ0)]
    flat(bm, [(x0 + 0.012, PZ0 + 0.004)] + pointed_arch(x0 + 0.012, x1 - 0.012, zs_, h - 0.01, 20) + [(x1 - 0.012, PZ0 + 0.004)], yf, yf + 0.004, M)
    xz_tube("ebony_roll", shape, yf + 0.014, 0.013, cyclic=True)
    xz_tube("brass_fine", [(x0 - 0.022, PZ0 - 0.01)] + pointed_arch(x0 - 0.022, x1 + 0.022, zs_, h + 0.022, 20) + [(x1 + 0.022, PZ0 - 0.01)], yf + 0.008, 0.0035)
    sphere(bm, ((x0 + x1) / 2, yf + 0.012, zs_ + h + 0.05), 0.014, B, 10, 8)        # boss over each mirror
box(bm, -1.0, 1.0, yf, yf + 0.03, 2.26, 2.30, E, 0.006)
# frieze of small black mirrors (Burges' ten small mirrors), brass-rimmed
box(bm, -1.0, 1.0, yf, yf + 0.012, 2.30, 2.42, I, 0.002)
for x in linspace(-0.90, 0.90, 10):
    flat(bm, circle(x, 2.36, 0.035, 28), yf + 0.012, yf + 0.016, M)
    xz_tube("brass_fine", circle(x, 2.36, 0.038, 28), yf + 0.016, 0.004, cyclic=True)
for x in linspace(-0.80, 0.80, 9):
    xz_tube("brass_fine", quatrefoil(x, 2.36, 0.022, 36), yf + 0.014, 0.003, cyclic=True)
box(bm, -1.01, 1.01, yf - 0.01, yf + 0.04, 2.42, 2.50, E, 0.01)
for x in linspace(-0.98, 0.98, 33):                    # tiled cap, like Burges' red tile rail, in oxblood
    box(bm, x - 0.026, x + 0.026, yf - 0.012, yf + 0.045, 2.50, 2.535, I, 0.006)

# ---------------------------------------------------------------- side brackets at the head (quarter-round, griffin)
GRIFFIN = [(0.00, 0.78), (0.06, 0.74), (0.10, 0.76), (0.14, 0.70), (0.20, 0.62), (0.10, 0.58), (0.04, 0.60), (0.03, 0.55),
           (0.12, 0.52), (0.22, 0.52), (0.30, 0.42), (0.22, 0.38), (0.14, 0.40), (0.14, 0.35), (0.26, 0.32), (0.40, 0.30),
           (0.42, 0.12), (0.36, 0.02), (0.48, 0.0), (0.52, 0.10), (0.56, 0.22), (0.66, 0.12), (0.62, 0.0), (0.74, 0.0),
           (0.76, 0.14), (0.78, 0.30), (0.88, 0.28), (0.98, 0.36), (1.0, 0.48), (0.94, 0.56), (0.92, 0.46), (0.86, 0.38),
           (0.78, 0.40), (0.68, 0.48), (0.56, 0.56), (0.70, 0.66), (0.62, 0.70), (0.80, 0.84), (0.66, 0.82), (0.76, 1.0),
           (0.58, 0.90), (0.52, 1.0), (0.44, 0.80), (0.34, 0.78), (0.30, 0.86), (0.32, 0.96), (0.24, 0.90), (0.16, 0.90),
           (0.08, 0.86), (0.03, 0.83)]                   # rampant griffin, beak at u=0; eye at (0.10, 0.82)
def bracket(sx, y0):
    """Quarter-round board in the side plane, high against the head post, falling to the rail (Burges' side brackets)."""
    R, zb = 0.42, 0.62
    ts = linspace(0, 90, 20)
    arc = [(y0 + R * math.cos(math.radians(t)), zb + R * math.sin(math.radians(t))) for t in ts]
    x0, x1 = (1.005, 1.055) if sx > 0 else (-1.055, -1.005)
    outline_x(bm, dedupe([(y0, 0.50), (y0 + R, 0.50)] + arc), x0, x1, E)
    yz_tube("ebony_roll", arc, sx * 1.03, 0.022)
    xo = x1 if sx > 0 else x0
    d = 1 if sx > 0 else -1
    # oxblood field and the griffin in relief, beak toward the head post
    fld = [(y0 + (R - 0.05) * math.cos(math.radians(t)), zb + (R - 0.05) * math.sin(math.radians(t))) for t in ts]
    plate(dedupe([(y0, 0.53), (y0 + R - 0.05, 0.53)] + fld), 'x', xo, d * 0.004, I)
    s = 0.27
    gp = [(y0 + 0.05 + u * s, 0.55 + v * s) for u, v in GRIFFIN]
    sphere(bm, (xo + d * 0.017, y0 + 0.05 + 0.10 * s, 0.55 + 0.82 * s), 0.005, N, 8, 6)
    by = y0 + 0.12
    plate(circle(by, 0.93, 0.028, 24), 'x', xo + d * 0.004, d * 0.004, M)
    yz_tube("brass_fine", circle(by, 0.93, 0.032, 24), xo + d * 0.009, 0.004, cyclic=True)
    COL.append(("bracket", (min(x0, x1) - .005, max(x0, x1) + .005, y0, y0 + R, 0.50, zb + R)))
for sx in (-1, 1):
    bracket(sx, PYH + HW)

# ---------------------------------------------------------------- side rails and broken baluster galleries
BAL = [(0.55, 0.0), (0.8, 0.04), (0.8, 0.10), (0.45, 0.18), (0.7, 0.36), (0.88, 0.5), (0.7, 0.64), (0.45, 0.82),
       (0.8, 0.90), (0.8, 0.96), (0.55, 1.0)]
def balusters(p0, p1, z0, h, spacing, rmax, seg=10):
    L = (Vector(p1) - Vector(p0)).length
    n = max(2, int(L / spacing))
    for i in range(n):
        t = (i + 0.5) / n
        lathe(bm, [(r * rmax, z) for r, z in BAL], p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, seg, E, zs=h, zo=z0)
def gallery(sx, ya, yb):
    balusters((sx * 1.03, ya), (sx * 1.03, yb), 0.50, 0.16, 0.065, 0.016)
    box(bm, sx * 1.03 - 0.035, sx * 1.03 + 0.035, ya, yb, 0.66, 0.70, E, 0.008)
    box(bm, sx * 1.03 - 0.025, sx * 1.03 + 0.025, ya + 0.01, yb - 0.01, 0.70, 0.715, I, 0.005)
    COL.append(("gallery", (sx * 1.03 - .04, sx * 1.03 + .04, ya, yb, 0.5, 0.72)))
for sx in (-1, 1):
    x0, x1 = (1.0, 1.06) if sx > 0 else (-1.06, -1.0)
    box(bm, x0, x1, PYH + HW, PYF - FWD, 0.30, 0.50, E, 0.008)
    xo = 1.06 if sx > 0 else -1.066
    box(bm, xo, xo + 0.006, 0.20, 2.25, 0.34, 0.46, I, 0.0015)
    COL.append(("rail", (min(x0, x1) - .005, max(x0, x1) + .005, 0.11, 2.36, 0.30, 0.50)))
gallery(-1, PYH + HW + 0.42, 1.06)          # wall side: gap left open as the step-in
gallery(-1, 1.62, PYF - FWD)
gallery(1, SY1 + 0.045, PYF - FWD)           # window side: seat in the gap, short gallery to the foot
box(bm, -0.995, 0.995, 0.10, 2.38, 0.42, 0.46, E)    # slatted base, closed here (hidden by the mattress)

# ---------------------------------------------------------------- built-in seat on +x (part of the frame, not a bench)
box(bm, SX0, SX1 - 0.045, SY0, SY1, ZD - 0.05, ZD, E, 0.005)
box(bm, SX1 - 0.05, SX1, SY0 - 0.04, SY1 + 0.04, 0.14, ZD + 0.03, E, 0.012)
box(bm, SX1, SX1 + 0.005, SY0 + 0.06, SY1 - 0.06, 0.20, 0.36, I, 0.0015)
for k, y in enumerate(linspace(SY0 + 0.12, SY1 - 0.12, 7)):
    if k % 2:
        plate(circle(y, 0.28, 0.022, 20), 'x', SX1 + 0.005, 0.003, M)
        yz_tube("brass_fine", circle(y, 0.28, 0.025, 20), SX1 + 0.009, 0.0035, cyclic=True)
    else:
        sphere(bm, (SX1 + 0.009, y, 0.28), 0.011, B, 8, 6)
box(bm, SX0 + 0.02, SX1 - 0.05, SY0 - 0.04, SY1 + 0.04, 0.14, 0.18, E, 0.006)
# one carcass with the bed: a closed plinth from the side rail to the seat apron, inlay band carried across
box(bm, 1.0, SX1 - 0.04, SY0 - 0.04, SY1 + 0.04, 0.10, 0.37, E, 0.006)
box(bm, 1.0, SX1, SY0 - 0.045, SY0 - 0.04, 0.34, 0.37, I, 0.001)
box(bm, 1.0, SX1, SY1 + 0.04, SY1 + 0.045, 0.34, 0.37, I, 0.001)
LEG_S = [(0.03, 0.0), (0.044, 0.015), (0.038, 0.05), (0.029, 0.08), (0.035, 0.11), (0.042, 0.13), (0.042, 0.14)]
for y in linspace(SY0 - 0.01, SY1 + 0.01, 3):
    lathe(bm, LEG_S, SX1 - 0.03, y, 14, E)
# seat arms: quarter-round boards rising toward the sleeper, like the head brackets turned sideways
sarm = [(SX0, 0.14)] + [(SX0 + (SX1 - SX0) * t, 0.55 + 0.42 * math.cos(t * math.pi / 2)) for t in linspace(0, 1, 28)] + [(SX1, 0.14)]
for yy0, yy1, face, ym in ((SY0 - 0.04, SY0, SY0 - 0.04, -1), (SY1, SY1 + 0.04, SY1 + 0.04, 1)):
    outline(bm, sarm, yy0, yy1, E)
    xz_tube("ebony_roll", [(SX0 + (SX1 - SX0) * t, 0.55 + 0.42 * math.cos(t * math.pi / 2)) for t in linspace(0, 1, 28)], (yy0 + yy1) / 2, 0.022)
    plate([(x, z) for x, z in [(SX0 + 0.06, 0.24)] + [(SX0 + 0.06 + (SX1 - SX0 - 0.12) * t, 0.50 + 0.34 * math.cos(t * math.pi / 2)) for t in linspace(0, 1, 20)] + [(SX1 - 0.06, 0.24)]], 'y', face, ym * 0.004, I)
    gx0 = SX0 + 0.10
    g = [(gx0 + u * 0.26, 0.30 + v * 0.26) for u, v in GRIFFIN]
    plate(g, 'y', face + ym * 0.004, ym * 0.012, E)
    sphere(bm, (gx0 + 0.10 * 0.26, face + ym * 0.017, 0.30 + 0.82 * 0.26), 0.005, N, 8, 6)
    plate(circle(SX1 - 0.16, 0.42, 0.03, 24), 'y', face + ym * 0.004, ym * 0.004, M)
    xz_tube("brass_fine", circle(SX1 - 0.16, 0.42, 0.034, 24), face + ym * 0.009, 0.004, cyclic=True)
    finial(SX1 - 0.025, (yy0 + yy1) / 2, 0.55, 0.55)
CW_, CD_, CH_ = SX1 - SX0 - 0.10, SY1 - SY0 - 0.04, 0.13
CC = ((SX0 + SX1 - 0.05) / 2, (SY0 + SY1) / 2, ZD + CH_ / 2)
COL.append(("seat", (SX0, SX1 + 0.01, SY0 - 0.05, SY1 + 0.05, 0.0, ZD + CH_)))
COL.append(("seatarm", (SX0, SX1, SY0 - 0.05, SY0, 0.14, 0.97)))
COL.append(("seatarm", (SX0, SX1, SY1, SY1 + 0.05, 0.14, 0.97)))

# ---------------------------------------------------------------- footboard: quatrefoils, crescent held by two crows, baluster gallery
FY0, FY1 = PYF - 0.035, PYF + 0.035
box(bm, -(PX - FWD), PX - FWD, FY0, FY1, 0.28, 0.70, E, 0.006)
COL.append(("footboard", (-(PX - FWD), PX - FWD, FY0 - .005, FY1 + .005, 0.28, 1.05)))
for yface, d in ((FY1, 1), (FY0, -1)):
    for x in (-0.86, -0.64, -0.42, 0.42, 0.64, 0.86):
        plate(circle(x, 0.49, 0.085, 32), 'y', yface, d * 0.004, I)
        xz_tube("brass_fine", quatrefoil(x, 0.49, 0.075), yface + d * 0.006, 0.005, cyclic=True)
        xz_tube("ebony_roll", circle(x, 0.49, 0.092, 32), yface + d * 0.006, 0.008, cyclic=True)
        sphere(bm, (x, yface + d * 0.01, 0.49), 0.012, B, 8, 6)
shield = [(-0.24, 0.66), (0.24, 0.66), (0.24, 0.46)] + [(0.24 * math.cos(math.radians(t)), 0.46 - 0.14 * math.sin(math.radians(t))) for t in linspace(0, 180, 24)][1:-1] + [(-0.24, 0.46)]
yface = FY1
plate(shield, 'y', yface, 0.005, I)
xz_tube("ebony_roll", shield, yface + 0.006, 0.010, cyclic=True)
mc = (0.0, 0.53)
fm = [(mc[0] + 0.075 * math.cos(math.radians(t)), mc[1] + 0.075 * math.sin(math.radians(t))) for t in linspace(120, 420, 30)]
ic = (mc[0], mc[1] + 0.035)
a1 = math.degrees(math.atan2(fm[-1][1] - ic[1], fm[-1][0] - ic[0]))
a0 = math.degrees(math.atan2(fm[0][1] - ic[1], fm[0][0] - ic[0]))
rin = math.hypot(fm[-1][0] - ic[0], fm[-1][1] - ic[1])
fm += [(ic[0] + rin * math.cos(math.radians(t)), ic[1] + rin * math.sin(math.radians(t))) for t in linspace(a1, a0 - 360, 24)][1:-1]
plate(fm, 'y', yface + 0.005, 0.006, N)                  # crescent, horns up, cradled
for f in (-1, 1):
    crow(f * -0.14, 0.40, 0.21, f, yface + 0.005, 0.012)
box(bm, -(PX - FWD), PX - FWD, FY0 - 0.01, FY1 + 0.01, 0.70, 0.75, E, 0.008)
balusters((-(PX - FWD) + 0.02, PYF), (PX - FWD - 0.02, PYF), 0.75, 0.23, 0.07, 0.018)
box(bm, -(PX - FWD) - 0.01, PX - FWD + 0.01, FY0 - 0.015, FY1 + 0.015, 0.98, 1.05, E, 0.012)
for x in linspace(-0.98, 0.98, 33):
    box(bm, x - 0.026, x + 0.026, FY0 - 0.012, FY1 + 0.012, 1.05, 1.08, I, 0.006)

# ---------------------------------------------------------------- half-tester crown on the head posts
CX, CY0, CY1 = 1.25, -0.05, 0.95
frame4(bm, -CX, CX, CY0, CY1, Z_CROWN, 3.22, 0.10, E, 0.006)
box(bm, -CX + 0.08, CX - 0.08, CY0 + 0.08, CY1 - 0.08, Z_CROWN + 0.02, Z_CROWN + 0.03, M)   # mirrored soffit (after Castell Coch)
box(bm, -CX, CX, CY1 - 0.03, CY1 + 0.01, Z_CROWN, 3.42, E, 0.006)                          # front fascia
for sx in (-1, 1):
    box(bm, sx * CX - 0.02, sx * CX + 0.02, CY0, CY1, Z_CROWN, 3.42, E, 0.006)              # side fascias
COL.append(("crown", (-CX - .03, CX + .03, CY0, CY1 + .02, Z_CROWN, 3.46)))
# blind arcade of pointed arches on the fascias, oxblood grounds, brass studs at the springing
xs = linspace(-CX + 0.06, CX - 0.06, 15)
for k in range(14):
    a, b = xs[k], xs[k + 1]
    ar = [(a, 3.19)] + pointed_arch(a, b, 3.30, 0.08, 10) + [(b, 3.19)]
    flat(bm, [(a + 0.012, 3.195)] + pointed_arch(a + 0.012, b - 0.012, 3.30, 0.068, 10) + [(b - 0.012, 3.195)], CY1 + 0.01, CY1 + 0.014, V)
    xz_tube("ebony_roll", ar, CY1 + 0.016, 0.008)
    sphere(bm, (a, CY1 + 0.02, 3.30), 0.008, B, 8, 6)
ys = linspace(CY0 + 0.04, CY1 - 0.04, 7)
for sx in (-1, 1):
    xo = sx * (CX + 0.02)
    for k in range(6):
        a, b = ys[k], ys[k + 1]
        outline_x(bm, [(a + 0.012, 3.195)] + pointed_arch(a + 0.012, b - 0.012, 3.30, 0.068, 10) + [(b - 0.012, 3.195)], min(xo, xo + sx * 0.004), max(xo, xo + sx * 0.004), V)
        yz_tube("ebony_roll", [(a, 3.19)] + pointed_arch(a, b, 3.30, 0.08, 10) + [(b, 3.19)], xo + sx * 0.006, 0.008)
        sphere(bm, (xo + sx * 0.01, a, 3.30), 0.008, B, 8, 6)
frame4(bm, -CX - 0.03, CX + 0.03, CY0, CY1 + 0.03, 3.42, 3.46, 0.08, E, 0.008)
frame4(bm, -CX - 0.015, CX + 0.015, CY0, CY1 + 0.015, 3.46, 3.48, 0.06, E, 0.006)
# cresting: turned black spikes with brass balls; obsidian orbs on the corners
for x in linspace(-CX + 0.10, CX - 0.10, 16):
    lathe(bm, URN, x, CY1 + 0.005, 10, E, zs=0.42, rs=0.55, zo=3.48)
    sphere(bm, (x, CY1 + 0.005, 3.48 + 0.42 * 0.30), 0.010, B, 8, 6)
for sx in (-1, 1):
    for y in linspace(CY0 + 0.15, CY1 - 0.12, 5):
        lathe(bm, URN, sx * CX, y, 10, E, zs=0.42, rs=0.55, zo=3.48)
        sphere(bm, (sx * CX, y, 3.48 + 0.42 * 0.30), 0.010, B, 8, 6)
    for y in (CY0 + 0.03, CY1):
        finial(sx * CX, y, 3.48, 1.0)
    # curved brackets carrying the crown's front corners
    arc = [(PYH + 0.04 + 0.80 * (1 - math.cos(math.radians(t))), 2.80 + 0.33 * math.sin(math.radians(t))) for t in linspace(0, 90, 16)]
    yz_tube("ebony_roll", arc, sx * PX, 0.022)
    yz_tube("brass_fine", [(y, z - 0.03) for y, z in arc[2:]], sx * PX, 0.006)
    sphere(bm, (sx * PX, PYH + 0.04, 2.80), 0.028, B, 10, 8)

frame_obj = finish("NB_Frame", bm, FRAME_MATS, "Frame")
frame_obj.data.set_sharp_from_angle(angle=math.radians(40))
flush_tubes("NB_EbonyRoll", "ebony_roll", "Ebony", "Frame", res=2)
flush_tubes("NB_BrassFine", "brass_fine", "Brass", "Frame", res=1)
flush_tubes("NB_BrassBead", "brass_bead", "Brass", "Frame", res=2)
flush_tubes("NB_BrassTree", "brass_tree", "Brass", "Frame", res=1)

# ---------------------------------------------------------------- bedding (as v3)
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

CW, C0, C1 = 1.20, 0.80, 2.33
rows, cols = int((C1 - C0) / 0.03) + 1, int(2 * CW / 0.03) + 1
cover = grid("NB_Coverlet", rows, cols,
             lambda i, j: (-CW + 2 * CW * j / (cols - 1), C0 + (C1 - C0) * i / (rows - 1), 0.80 + 0.004 * math.sin(j * 0.7 + i * 0.3)),
             lambda i, j: (2 * CW * j / (cols - 1), (C1 - C0) * i / (rows - 1)), "SatinOxblood", "Bedding")
cloth(cover, 0.3, 15, 0.4, 1.0, 6)
simulate([cover])
make_collider(cover, 20.0)

def pillow(bmp, w, d, h, Mx, mi=0, cuts=9, puffpow=3.0):
    t = bmesh.new()
    t.loops.layers.uv.verify()
    bmesh.ops.create_cube(t, size=2.0, calc_uvs=True)
    bmesh.ops.subdivide_edges(t, edges=t.edges[:], cuts=cuts, use_grid_fill=True)
    for v in t.verts:
        x, y, z = v.co
        m = max(abs(x), abs(y))
        puff = max(1.0 - 0.88 * m ** puffpow, 0.10)
        v.co = Mx @ Vector((x * w / 2 * (1 - 0.05 * y * y), y * d / 2 * (1 - 0.05 * x * x), z * h / 2 * puff))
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

bms = bmesh.new()
pillow(bms, CW_, CD_, CH_, Matrix.Translation(CC), 0, cuts=12, puffpow=4.0)
for gx in (-0.12, 0.12):
    for gy in linspace(-CD_ / 2 + 0.16, CD_ / 2 - 0.16, 5):
        m_ = max(abs(gx) / (CW_ / 2), abs(gy) / (CD_ / 2))
        ztop = CC[2] + CH_ / 2 * max(1.0 - 0.88 * m_ ** 4.0, 0.10)
        sphere(bms, (CC[0] + gx, CC[1] + gy, ztop - 0.006), 0.010, 1, 8, 6)
cush = finish("NB_SeatCushion", bms, ["Velvet", "Brass"], "Frame")
make_collider(cush, 20.0)

# ---------------------------------------------------------------- veils from the crown
def lerp2(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def panel(name, top, ztop, tie, ztie, flo, pool_dir, pool_len, fabric_w, npl, cols, mats, edge_mat,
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
    return grid(name, rows, cols, pos, lambda i, j: (fabric_w * j / (cols - 1), min(i * row, S)), mats, "Drapes",
                pins=lambda i, j: i == 0 or i in tie_rows,
                mat_fn=lambda i, j: edge_mat if (j >= cols - 1 - border or j <= border or i >= hem) else 0)

ZTOP = Z_CROWN - 0.02
hang, ties = [], []
for sx in (-1, 1):
    # black lace: from the crown's side edge, swept down the length of the bed, loosely tied at the foot post
    hang.append(panel("NB_VeilLace%+d" % sx, ((sx * 1.235, CY0 + 0.05), (sx * 1.235, CY1 - 0.05)), ZTOP,
                      ((sx * 1.165, PYF - 0.07), (sx * 1.215, PYF + 0.07)), ZTIE_FOOT,
                      ((sx * 1.20, PYF + 0.10), (sx * 1.40, PYF - 0.12)), (sx * 0.5, 1.0), 0.35, 1.7, 8, 50,
                      ["Lace"], 0, seed=41 + sx, border=0))
    ties.append((sx * 1.19, PYF, ZTIE_FOOT))
    # sheer tulle: from the crown front, parted at the centre, drawn back to the head post, Chantilly-style lace hem
    hang.append(panel("NB_VeilTulle%+d" % sx, ((sx * 0.03, CY1 - 0.02), (sx * 1.17, CY1 - 0.02)), ZTOP,
                      ((sx * 1.17, PYH - 0.06), (sx * 1.19, PYH + 0.10)), ZTIE_HEAD,
                      ((sx * 1.21, 0.02), (sx * 1.40, 0.26)), (sx * 1.0, 0.3), 0.25, 2.0, 9, 54,
                      ["Tulle", "Lace"], 1, seed=51 + sx))
    ties.append((sx * 1.18, PYH + 0.02, ZTIE_HEAD))
for o in hang:
    cloth(o, 0.06, 5, 0.05, 2.0, 6, pinned=True)

TL, TW = 2.6, 0.94                                       # tulle throw over the footboard gallery (as v3)
S0, D = Vector((0.10, 1.05)), Vector((0.10, 1.0)).normalized()
Nrm = Vector((-D.y, D.x))
rows, cols = int(TL / 0.04) + 1, int(TW / 0.035) + 1
throw = grid("NB_Throw", rows, cols,
             lambda i, j: (*(S0 + D * (TL * i / (rows - 1)) + Nrm * (-TW / 2 + TW * j / (cols - 1))), 1.25 + 0.02 * math.sin(i * 0.5) * math.sin(j * 0.9)),
             lambda i, j: (TW * j / (cols - 1), TL * i / (rows - 1)), ["Tulle", "Lace"], "Drapes",
             mat_fn=lambda i, j: 1 if (j < 2 or j >= cols - 3 or i >= rows - 4) else 0)
cloth(throw, 0.05, 5, 0.03, 2.0, 7)
simulate(hang + [throw])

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
ribbon("NB_Valance_Front", (-CX - 0.035, CY1 + 0.04), (CX + 0.035, CY1 + 0.04), Z_CROWN + 0.03, (0, 1), 5, 0.10, 0.22, "Lace")
ribbon("NB_Valance_L", (-CX - 0.035, CY0), (-CX - 0.035, CY1 + 0.04), Z_CROWN + 0.03, (1, 0), 2, 0.10, 0.22, "Lace")
ribbon("NB_Valance_R", (CX + 0.035, CY0), (CX + 0.035, CY1 + 0.04), Z_CROWN + 0.03, (1, 0), 2, 0.10, 0.22, "Lace")

bmt = bmesh.new()                                         # oxblood satin ribbons where the veils are gathered
for x, y, z in ties:
    bmesh.ops.create_cone(bmt, cap_ends=False, cap_tris=False, segments=24, radius1=0.085, radius2=0.085, depth=0.04,
                          matrix=Matrix.Translation((x, y, z)), calc_uvs=True)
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

# ---------------------------------------------------------------- previews: workbench (form) + Eevee (noir mood)
def cam_to(loc, target, lens):
    cam = bpy.data.objects.get("PreviewCam")
    if cam is None:
        cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")); coll.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.camera = cam
def shot(fname, loc, target, lens, clay=False, res=(1200, 1500)):
    cam_to(loc, target, lens)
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
        scene.world = bpy.data.worlds.new("W")
    scene.world.color = (0.55, 0.55, 0.58)
    scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    log("preview", fname)
def noir_setup():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng; break
        except TypeError:
            continue
    w = scene.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg: bg.inputs["Color"].default_value = (0.004, 0.004, 0.006, 1); bg.inputs["Strength"].default_value = 1.0
    bmf = bmesh.new(); box(bmf, -6, 6, -0.3, 8, -0.01, 0.0)
    fl = finish("PV_Floor", bmf, ["Ebony"], None, smooth=False)
    bmw = bmesh.new(); box(bmw, -6, 6, -0.32, -0.06, 0.0, 4.25)
    wl = finish("PV_Wall", bmw, ["Velvet"], None, smooth=False)
    def light(name, kind, loc, target, energy, color, size=1.0):
        ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
        if kind == 'AREA': ld.size = size
        if kind == 'SPOT': ld.spot_size = math.radians(40); ld.spot_blend = 0.6
        lo = bpy.data.objects.new(name, ld); coll.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    light("Moon", 'AREA', (4.5, 3.5, 3.2), (0, 1.0, 1.4), 380, (0.55, 0.65, 1.0), 2.0)     # cold window light
    light("Candle", 'POINT', (1.9, 1.2, 0.9), (0, 0, 0), 25, (1.0, 0.55, 0.25))            # warm, low, by the seat
    light("Rim", 'SPOT', (-2.5, 4.5, 3.6), (0, 1.0, 1.6), 700, (0.9, 0.85, 1.0))
    light("Fill", 'AREA', (0.0, 4.5, 2.0), (0, 0.5, 1.6), 35, (0.8, 0.75, 0.9), 3.0)
    try:
        scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = -0.4
def darken_for_noir():
    for n, c, r in (("Inlay", (0.055, 0.006, 0.009), None), ("SatinOxblood", (0.11, 0.008, 0.014), None),
                    ("Velvet", (0.012, 0.008, 0.014), 0.95), ("Ebony", (0.012, 0.010, 0.009), None), ("SilkBlack", (0.015, 0.015, 0.018), 0.45)):
        b = MAT[n].node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1.0)
        if r is not None: b.inputs["Roughness"].default_value = r
def noir(fname, loc, target, lens, res=(1400, 1750)):
    cam_to(loc, target, lens)
    scene.render.resolution_x, scene.render.resolution_y = res
    try:
        scene.eevee.taa_render_samples = 64
    except Exception:
        pass
    scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    log("noir", fname)
try:
    shot("bed_v4_wb_overall.png", (3.9, 5.4, 2.4), (0.25, 1.1, 1.55), 30)
    shot("bed_v4_wb_headboard.png", (0.0, 2.6, 1.85), (0.0, 0.0, 1.85), 30, clay=True, res=(1500, 1500))
    shot("bed_v4_wb_seat.png", (3.6, 1.6, 1.3), (1.1, 1.0, 0.7), 30, res=(1500, 1100))
    shot("bed_v4_wb_foot.png", (0.6, 4.6, 1.0), (0.0, 2.4, 0.75), 35, clay=True, res=(1500, 1100))
except Exception as e:
    log("workbench preview failed:", e)
if "--noir" in sys.argv or os.environ.get("NOIRBED_EEVEE"):
    try:
        noir_setup(); darken_for_noir()
        noir("bed_v4_noir_overall.png", (3.9, 5.4, 2.4), (0.25, 1.1, 1.55), 30)
        noir("bed_v4_noir_seat.png", (3.6, 1.6, 1.3), (1.1, 1.0, 0.7), 30, res=(1600, 1150))
        noir("bed_v4_noir_headboard.png", (0.25, 2.3, 1.6), (0.0, 0.0, 1.85), 32, res=(1500, 1500))
    except Exception as e:
        log("noir preview failed:", e)
log("DONE")

