# Hiat: noir bed v7. Nikita (17 Dec, late): "more baroque and also constructive and utilitarian. Everything must have its
# one purpose in design. The player must freely use this bed, sleep on it, move when in bed. Find its place in the room."
# v6 (Victorian Arts and Crafts opium bed in rosewood, satinwood, teak) reworked so every element earns its place:
#   barley-twist posts carry the canopy; S-scroll consoles brace it; the round gate becomes a walk-in keyhole sized for the
#   player capsule; drawers in the platform apron and the step; brass curtain rods with rings carry the veils, brass hooks
#   hold the tie-backs; a canopy-top gallery rail retains stored boxes; the crest is the maker's cartouche and carries the
#   lantern bracket that lights the step; corner orbs cap the post tenons.
# Exports simple collision (UCX_) and sockets (SOCKET_) for Unreal. v6..v3 stay untouched.
# Run: blender -b --factory-startup --python noir_bed_v7.py -- <out_dir> [frames]   (set NOIRBED_EEVEE=1 for noir renders)
# Units: metres. Back against the wall at y = 0, gate toward +y, x along the wall, z up. Pivot = floor, back-centre.
import bpy, bmesh, math, random, sys, os, time
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.dirname(os.path.abspath(__file__))
FRAMES = int(argv[1]) if len(argv) > 1 else 70
T0 = time.time()
def log(*a):
    print("[NOIRBED7 %6.1fs]" % (time.time() - T0), *a, flush=True)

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
    for name, alpha in (("Tulle", 0.16), ("Lace", 0.9)):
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
                vor.inputs["Scale"].default_value = 120.0
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.03; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
                ramp.color_ramp.elements[1].position = 0.06; ramp.color_ramp.elements[1].color = (0.07, 0.07, 0.07, 1)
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
        for n in ("Ebony", "Obsidian", "Rosewood"):
            MAT[n].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.5
    except Exception:
        pass
for n, c, r in (("Rosewood", (0.095, 0.032, 0.016), 0.26), ("Satinwood", (0.60, 0.40, 0.16), 0.30), ("Teak", (0.19, 0.10, 0.045), 0.42)):
    material(n, c, r, 0)
def wood_grain(name, dark, light, scale, coat):
    """Preview-only figure: banded wave texture in object space between two tones, French-polish coat."""
    try:
        nt = MAT[name].node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.18)
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = scale
        wv.inputs["Distortion"].default_value = 9.0; wv.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[1].color = (*light, 1)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Coat Weight"].default_value = coat
    except Exception as e:
        log("grain", name, e)
shade_extras()
wood_grain("Rosewood", (0.06, 0.018, 0.009), (0.13, 0.045, 0.02), 5.0, 0.6)
wood_grain("Satinwood", (0.48, 0.31, 0.11), (0.68, 0.48, 0.21), 9.0, 0.5)
wood_grain("Teak", (0.11, 0.055, 0.022), (0.26, 0.14, 0.06), 7.0, 0.2)


# ================================================================ v5: the opium bed
# Layout: back (closed) against the wall at y = 0, moon gate facing +y into the room; the sleeper lies along x,
# head at -x. Platform at seat height, step deck in front (one carcass), kang table with lamp and pipe on the platform.
W2 = 1.42                      # corner post centres at x = +-W2
YB, YF = 0.06, 1.90            # back / front post centres
XI = 1.10                      # inset front posts (moon-gate bay)
ZP = 0.53                      # platform top (seat height)
ZR = 0.98                      # railing top
ZC = 2.75                      # canopy underside
ZCB = 2.36                     # side cornice bottom
GC, GR0, GR1 = (0.0, 1.62), 0.92, 1.01
DW = 0.40                      # half width of the walk-in passage under the round gate (player capsule 0.34 + clearance)     # moon gate: centre (x, z), opening radius, outer radius of the ring
PS = 0.045                     # post half size
COL = []
E, B, I, V, M, N, O, EB, TK = range(9)        # E = rosewood carcass, I = satinwood panels, EB = ebony, TK = carved teak
FRAME_MATS = ["Rosewood", "Brass", "Satinwood", "Velvet", "Mirror", "Nacre", "Obsidian", "Ebony", "Teak"]
bm = bmesh.new()

def plate(pts, axis, c, t, mi):
    a, b = (c, c + t) if t > 0 else (c + t, c)
    if axis == 'y':
        flat(bm, pts, a, b, mi)
    else:
        outline_x(bm, dedupe(pts), a, b, mi)
def pbox(axis, c, d, u0, u1, z0, z1, mi=E, bev=0.0):
    """Box on a vertical plane: axis 'y' -> spans x in [u0,u1], y in [c, c+d]; axis 'x' -> y in [u0,u1], x in [c, c+d]."""
    a, b = (c, c + d) if d > 0 else (c + d, c)
    if axis == 'y':
        box(bm, u0, u1, a, b, z0, z1, mi, bev)
    else:
        box(bm, a, b, u0, u1, z0, z1, mi, bev)

def fret(axis, c, d, u0, u1, z0, z1, cell=0.065, bar=0.009, skip=None, frame=0.024, mi=TK):
    """Chinese lattice: a framed panel of linked square rings (each cell a ring joined to its neighbours at mid-sides)."""
    for zz0, zz1 in ((z0, z0 + frame), (z1 - frame, z1)):
        pbox(axis, c, d, u0, u1, zz0, zz1, mi, 0.003)
    pbox(axis, c, d, u0, u0 + frame, z0, z1, mi, 0.003); pbox(axis, c, d, u1 - frame, u1, z0, z1, mi, 0.003)
    a0, a1, b0, b1 = u0 + frame, u1 - frame, z0 + frame, z1 - frame
    nu = max(1, round((a1 - a0) / cell)); nz = max(1, round((b1 - b0) / cell))
    cu, cz = (a1 - a0) / nu, (b1 - b0) / nz
    dd = d * 0.8
    h = bar / 2
    for i in range(nu):
        for j in range(nz):
            x0, x1 = a0 + i * cu, a0 + (i + 1) * cu
            y0, y1 = b0 + j * cz, b0 + (j + 1) * cz
            mx, mz = (x0 + x1) / 2, (y0 + y1) / 2
            if skip and skip(mx, mz):
                continue
            rx, rz = cu * 0.27, cz * 0.27
            pbox(axis, c, dd, mx - rx - h, mx + rx + h, mz + rz - h, mz + rz + h, mi)      # ring
            pbox(axis, c, dd, mx - rx - h, mx + rx + h, mz - rz - h, mz - rz + h, mi)
            pbox(axis, c, dd, mx - rx - h, mx - rx + h, mz - rz, mz + rz, mi)
            pbox(axis, c, dd, mx + rx - h, mx + rx + h, mz - rz, mz + rz, mi)
            pbox(axis, c, dd, x0, mx - rx, mz - h, mz + h, mi)                            # links to the cell edges
            pbox(axis, c, dd, mx + rx, x1, mz - h, mz + h, mi)
            pbox(axis, c, dd, mx - h, mx + h, y0, mz - rz, mi)
            pbox(axis, c, dd, mx - h, mx + h, mz + rz, y1, mi)

def ring_y(cx, cz, r0, r1, y0, y1, mi, n=96):
    """Annulus in the x-z plane, extruded from y0 to y1."""
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    def ringv(r, y):
        return [bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), y, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    i0, o0, i1, o1 = ringv(r0, y0), ringv(r1, y0), ringv(r0, y1), ringv(r1, y1)
    for k in range(n):
        k2 = (k + 1) % n
        for a, b in ((o0, i0), (i1, o1), (i0, i1), (o1, o0)):
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    nf = new_faces(bm, before)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    for f in nf:
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.z)

def mount(x, y, z, sx, sy, s=0.06):
    """Gilt L-shaped corner mount (baojiao) wrapping the corner (x, y) at height z; sx, sy point outward."""
    t = 0.004
    box(bm, x - s if sx > 0 else x, x if sx > 0 else x + s, y if sy > 0 else y - t, y + t if sy > 0 else y, z - s / 2, z + s / 2, B, 0.002)
    box(bm, x if sx > 0 else x - t, x + t if sx > 0 else x, y - s if sy > 0 else y, y if sy > 0 else y + s, z - s / 2, z + s / 2, B, 0.002)
STR_LEGS = "legs"
def hoof_leg(x, y, dx, dy, z0=0.0, z1=0.40, r=0.05, key=STR_LEGS):
    """Cabriole leg ending in an inward-turned horse-hoof foot (Ming/Qing high-waisted form)."""
    pts = [(x, y, z1), (x + dx * 0.035, y + dy * 0.035, z0 + 0.62 * (z1 - z0)), (x + dx * 0.015, y + dy * 0.015, z0 + 0.32 * (z1 - z0)),
           (x - dx * 0.012, y - dy * 0.012, z0 + 0.12 * (z1 - z0)), (x - dx * 0.035, y - dy * 0.035, z0 + 0.03 * (z1 - z0)), (x - dx * 0.04, y - dy * 0.04, z0 + 0.005)]
    strand(key, pts, [r, r * 0.92, r * 0.62, r * 0.66, r * 0.95, r * 0.85])
    fx, fy = x - dx * 0.04, y - dy * 0.04
    lathe(bm, [(0.0, 0.0), (r * 1.05, 0.0), (r * 1.12, 0.012), (r * 1.0, 0.03), (0.0, 0.031)], fx, fy, 16, B, zo=z0)

# ---------------------------------------------------------------- high-waisted platform
XL, XR, Y0, Y1 = -W2 - 0.06, W2 + 0.06, 0.0, YF + 0.06
box(bm, XL, XR, Y0, Y1, ZP - 0.06, ZP, E, 0.012)                                  # seat frame, moulded edge
box(bm, XL + 0.04, XR - 0.04, Y0 + 0.04, Y1 - 0.04, ZP - 0.13, ZP - 0.06, E, 0.004) # recessed waist
for face_y, d in ((Y1 - 0.04, 1), (Y0 + 0.04, -1)):                                   # waist panels between struts
    xs_ = linspace(XL + 0.08, XR - 0.08, 9)
    for k in range(8):
        a, b = xs_[k] + 0.02, xs_[k + 1] - 0.02
        pbox('y', face_y, d * 0.004, a, b, ZP - 0.12, ZP - 0.07, I, 0.002)
        plate(quatrefoil((a + b) / 2, ZP - 0.095, 0.016, 24), 'y', face_y + d * 0.004, d * 0.002, N)
    for x in xs_:
        pbox('y', face_y, d * 0.012, x - 0.012, x + 0.012, ZP - 0.13, ZP - 0.06, E, 0.003)
for face_x, d in ((XR - 0.04, 1), (XL + 0.04, -1)):
    ys_ = linspace(Y0 + 0.08, Y1 - 0.08, 7)
    for k in range(6):
        a, b = ys_[k] + 0.02, ys_[k + 1] - 0.02
        pbox('x', face_x, d * 0.004, a, b, ZP - 0.12, ZP - 0.07, I, 0.002)
        plate(quatrefoil((a + b) / 2, ZP - 0.095, 0.016, 24), 'x', face_x + d * 0.004, d * 0.002, N)
    for y in ys_:
        pbox('x', face_x, d * 0.012, y - 0.012, y + 0.012, ZP - 0.13, ZP - 0.06, E, 0.003)
box(bm, XL + 0.01, XR - 0.01, Y0 + 0.01, Y1 - 0.01, ZP - 0.15, ZP - 0.13, E, 0.004)  # tuosai moulding
box(bm, XL + 0.015, XR - 0.015, Y0 + 0.015, Y1 - 0.015, 0.25, ZP - 0.15, E, 0.03)   # bulging apron
for pts, y in (([(XL + 0.06, 0.262), (XR - 0.06, 0.262)], Y1 - 0.012),):
    xz_tube("ebony_roll", pts, y, 0.009)                                               # beaded edge (front)
def drawer(x0, x1, z0, z1, yface, knobs=False):
    """Drawer front: satinwood field in a rosewood frame, ebony cockbead, brass bail handle (or two knobs), keyhole."""
    pbox('y', yface, 0.008, x0, x1, z0, z1, E, 0.004)
    pbox('y', yface + 0.008, 0.003, x0 + 0.02, x1 - 0.02, z0 + 0.015, z1 - 0.015, I, 0.002)
    xz_tube("ebony_roll", [(x0 + 0.012, z0 + 0.01), (x0 + 0.012, z1 - 0.01), (x1 - 0.012, z1 - 0.01), (x1 - 0.012, z0 + 0.01)], yface + 0.011, 0.003, cyclic=True)
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
    if knobs:
        for xk in (x0 + (x1 - x0) * 0.25, x0 + (x1 - x0) * 0.75):
            lathe(bm, [(0.0, 0.0), (0.012, 0.0), (0.008, 0.012), (0.016, 0.022), (0.0, 0.03)], 0, 0, 12, B,
                  matrix=Matrix.Translation((xk, yface + 0.011, zm)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    else:
        for xb in (xm - 0.07, xm + 0.07):
            sphere(bm, (xb, yface + 0.016, zm + 0.012), 0.008, B, 8, 6)
        strand("brass_bail", [(xm - 0.07, yface + 0.02, zm + 0.012), (xm - 0.05, yface + 0.03, zm - 0.02), (xm, yface + 0.032, zm - 0.03),
                              (xm + 0.05, yface + 0.03, zm - 0.02), (xm + 0.07, yface + 0.02, zm + 0.012)], [0.004] * 5)
    plate([(xm - 0.006, zm + 0.025), (xm + 0.006, zm + 0.025), (xm + 0.006, zm + 0.04), (xm - 0.006, zm + 0.04)], 'y', yface + 0.011, 0.002, B)
for x0_, x1_ in ((XL + 0.14, -0.06), (0.06, XR - 0.14)):
    drawer(x0_, x1_, 0.265, ZP - 0.16, Y1 - 0.016)
for sx in (-1, 1):
    for sy, yy in ((-1, Y0 + 0.05), (1, Y1 - 0.05)):
        hoof_leg(sx * (W2 + 0.01), yy, sx, sy)
        mount(sx * (W2 + 0.06) * 0.999, Y1 if sy > 0 else Y0, ZP - 0.03, sx, sy, 0.07)
    hoof_leg(0.0 + sx * 0.0, Y1 - 0.05, 0, 1, r=0.045) if sx > 0 else hoof_leg(0.0, Y0 + 0.05, 0, -1, r=0.045)
COL.append(("platform", (XL, XR, Y0, Y1, 0.0, ZP)))

# ---------------------------------------------------------------- step deck in front (taban): the seat beside the sleeper, same carcass
SY0, SY1, SZ = Y1, Y1 + 0.46, 0.24
box(bm, XL, XR, SY0, SY1, SZ - 0.05, SZ, E, 0.010)
box(bm, XL + 0.02, XR - 0.02, SY0 + 0.0, SY1 - 0.02, 0.06, SZ - 0.05, E, 0.02)
for k in range(3):
    a_ = XL + 0.10 + (XR - XL - 0.20) * k / 3; b_ = XL + 0.10 + (XR - XL - 0.20) * (k + 1) / 3
    drawer(a_ + 0.015, b_ - 0.015, 0.075, SZ - 0.055, SY1 - 0.022, knobs=True)
for sx in (-1, 1):
    hoof_leg(sx * (W2 + 0.02), SY1 - 0.06, sx, 1, z1=0.08, r=0.04)
    mount(sx * (W2 + 0.06) * 0.999, SY1, SZ - 0.025, sx, 1, 0.05)
COL.append(("step", (XL, XR, SY0, SY1, 0.0, SZ)))

# ---------------------------------------------------------------- posts: four corners, two inset at the gate
COLUMN = [(0.050, 0.0), (0.056, 0.012), (0.056, 0.03), (0.044, 0.045), (0.040, 0.07), (0.035, 0.46), (0.040, 0.49),
          (0.047, 0.51), (0.040, 0.53), (0.034, 0.56), (0.034, 0.90), (0.040, 0.925), (0.050, 0.955), (0.060, 0.98), (0.062, 1.0)]
RINGB = [(0.0, 0.0), (0.043, 0.0), (0.047, 0.008), (0.043, 0.016), (0.0, 0.017)]
def niche(axis, face, d, u, z0, z1, w=0.07):
    """Gothic niche on a plinth face: satinwood ground, mother-of-pearl lancet, ebony bead above."""
    h = w * 0.9
    ground = [(u - w / 2, z0)] + pointed_arch(u - w / 2, u + w / 2, z1 - h, h, 12) + [(u + w / 2, z0)]
    plate(ground, axis, face, d * 0.004, I)
    lw = w * 0.42
    lan = [(u - lw / 2, z0 + 0.025)] + pointed_arch(u - lw / 2, u + lw / 2, z1 - h - 0.02, h * 0.7, 10) + [(u + lw / 2, z0 + 0.025)]
    plate(lan, axis, face + d * 0.004, d * 0.003, N)
    (xz_tube if axis == 'y' else yz_tube)("brass_fine", ground, face + d * 0.005, 0.003, True)
def post(x, y, z0, z1, faces):
    hw = PS + 0.012
    zp = z0 + 0.40
    box(bm, x - hw, x + hw, y - hw, y + hw, z0, zp, E, 0.008)                                # panelled plinth
    for zz in (z0 + 0.02, zp - 0.02):
        box(bm, x - hw - 0.008, x + hw + 0.008, y - hw - 0.008, y + hw + 0.008, zz - 0.018, zz + 0.018, EB, 0.004)
    for axis, face, d, u in faces:
        niche(axis, face + d * 0.0, d, u, z0 + 0.08, zp - 0.07)
    lathe(bm, COLUMN, x, y, 20, E, zs=z1 - zp - 0.05, zo=zp, rs=0.75)                       # core, base and bell capital
    zt0, zt1 = zp + 0.07, z1 - 0.16                                                          # double barley twist on the core
    turns = (zt1 - zt0) / 0.17
    for ph in (0.0, math.pi):
        n_ = int(turns * 28)
        pts = [(x + 0.024 * math.cos(ph + 2 * math.pi * turns * k / n_), y + 0.024 * math.sin(ph + 2 * math.pi * turns * k / n_), zt0 + (zt1 - zt0) * k / n_) for k in range(n_ + 1)]
        strand("twist", pts, [0.019] * len(pts))
    for zz in (zp + 0.01, zp + 0.5 * (z1 - zp - 0.05), z1 - 0.10):
        lathe(bm, RINGB, x, y, 20, B, zo=zz)
    box(bm, x - hw - 0.01, x + hw + 0.01, y - hw - 0.01, y + hw + 0.01, z1 - 0.05, z1, E, 0.006)   # abacus
    box(bm, x - hw - 0.012, x + hw + 0.012, y - hw - 0.012, y + hw + 0.012, z1 - 0.058, z1 - 0.05, B, 0.002)
    COL.append(("post", (x - hw, x + hw, y - hw, y + hw, z0, z1)))
for sx in (-1, 1):
    x = sx * W2
    hw_ = PS + 0.012
    post(x, YB, ZP, ZC, (('x', x + sx * hw_, sx, YB),))
    post(x, YF, ZP, ZC, (('x', x + sx * hw_, sx, YF), ('y', YF + hw_, 1, x)))
    post(sx * XI, YF, ZP, ZC, (('y', YF + hw_, 1, sx * XI),))

# ---------------------------------------------------------------- railings (low lattice) on the back and both sides
BAL = [(0.55, 0.0), (0.8, 0.04), (0.8, 0.10), (0.45, 0.18), (0.7, 0.36), (0.88, 0.5), (0.7, 0.64), (0.45, 0.82),
       (0.8, 0.90), (0.8, 0.96), (0.55, 1.0)]
def balusters(p0, p1, z0, h, spacing, rmax, seg=10, mi=E):
    L = (Vector(p1) - Vector(p0)).length
    n = max(2, int(L / spacing))
    for i in range(n):
        tt = (i + 0.5) / n
        lathe(bm, [(r * rmax, z) for r, z in BAL], p0[0] + (p1[0] - p0[0]) * tt, p0[1] + (p1[1] - p0[1]) * tt, seg, mi, zs=h, zo=z0)
def gallery(axis, c, u0, u1):
    """Low satinwood frieze with ebony quatrefoils, a run of turned spindles, rosewood cap with satinwood stringing."""
    pbox(axis, c - 0.02, 0.04, u0, u1, ZP, ZP + 0.13, E, 0.006)
    for face, d in ((c + 0.02, 1), (c - 0.02, -1)):
        pbox(axis, face, d * 0.003, u0 + 0.03, u1 - 0.03, ZP + 0.025, ZP + 0.105, I, 0.002)
        for u in linspace(u0 + 0.09, u1 - 0.09, max(2, int((u1 - u0) / 0.16))):
            (xz_tube if axis == 'y' else yz_tube)("ebony_roll", quatrefoil(u, ZP + 0.065, 0.028, 32), face + d * 0.005, 0.004, True)
            sphere(bm, (u, face + d * 0.006, ZP + 0.065) if axis == 'y' else (face + d * 0.006, u, ZP + 0.065), 0.006, N, 8, 6)
    pbox(axis, c - 0.022, 0.044, u0, u1, ZP + 0.13, ZP + 0.15, EB, 0.004)
    p0, p1 = ((u0 + 0.02, c), (u1 - 0.02, c)) if axis == 'y' else ((c, u0 + 0.02), (c, u1 - 0.02))
    balusters(p0, p1, ZP + 0.15, ZR - ZP - 0.15, 0.06, 0.014)
gallery('y', YB, -W2 + PS + 0.012, W2 - PS - 0.012)
for sx in (-1, 1):
    gallery('x', sx * W2, YB + PS + 0.012, YF - PS - 0.012)
    box(bm, sx * W2 - 0.026, sx * W2 + 0.026, YB + PS, YF - PS, ZR, ZR + 0.035, E, 0.008)     # rail cap
    box(bm, sx * W2 - 0.012, sx * W2 + 0.012, YB + PS + 0.01, YF - PS - 0.01, ZR + 0.035, ZR + 0.04, I, 0.002)
    for y in linspace(YB + 0.15, YF - 0.15, 9):
        sphere(bm, (sx * (W2 + 0.027), y, ZR + 0.018), 0.007, EB, 8, 6)
    COL.append(("rail", (sx * W2 - 0.03, sx * W2 + 0.03, YB, YF, ZP, ZR + 0.04)))
box(bm, -W2 + PS, W2 - PS, YB - 0.022, YB + 0.022, ZR, ZR + 0.03, E, 0.006)

# ---------------------------------------------------------------- back panel: the Hiat night in lacquer, gold and mother-of-pearl
BY = YB + 0.012
box(bm, -W2 + PS, W2 - PS, YB - 0.012, BY, ZR + 0.03, ZC, E, 0.004)
COL.append(("back", (-W2, W2, 0.0, BY + 0.02, ZP, ZC)))
PX0, PX1, PZ0, PZ1 = -1.24, 1.24, ZR + 0.10, ZC - 0.10
xz_tube("ebony_roll", [(PX0, PZ0), (PX0, PZ1), (PX1, PZ1), (PX1, PZ0)], BY + 0.012, 0.014, cyclic=True)
xz_tube("brass_bead", [(PX0 - 0.03, PZ0 - 0.03), (PX0 - 0.03, PZ1 + 0.03), (PX1 + 0.03, PZ1 + 0.03), (PX1 + 0.03, PZ0 - 0.03)], BY + 0.006, 0.005, cyclic=True)
for x, z in ((PX0 - 0.03, PZ0 - 0.03), (PX0 - 0.03, PZ1 + 0.03), (PX1 + 0.03, PZ1 + 0.03), (PX1 + 0.03, PZ0 - 0.03)):
    sphere(bm, (x, BY + 0.008, z), 0.014, B, 10, 8)
flat(bm, [(PX0 + 0.01, PZ0 + 0.01), (PX1 - 0.01, PZ0 + 0.01), (PX1 - 0.01, PZ1 - 0.01), (PX0 + 0.01, PZ1 - 0.01)], BY, BY + 0.004, I)
for k in range(28):                                       # ebony-and-satinwood chequer border (Burges / Bute)
    for edge in ((PX0 - 0.07, PX1 + 0.07, PZ0 - 0.06), (PX0 - 0.07, PX1 + 0.07, PZ1 + 0.045)):
        a = edge[0] + (edge[1] - edge[0]) * k / 28; b2 = edge[0] + (edge[1] - edge[0]) * (k + 1) / 28
        box(bm, a, b2, BY, BY + 0.004, edge[2], edge[2] + 0.015, EB if k % 2 else I, 0.0)
YT = BY + 0.004
MOON = (0.52, 1.98)
def ins(x, z):
    return PX0 + 0.08 < x < PX1 - 0.08 and PZ0 + 0.05 < z < PZ1 - 0.07
def tree_ok(x, z):
    return ins(x, z) and math.hypot(x - MOON[0], z - MOON[1]) > 0.19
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
        pts.append((x, z)); rr.append(max(r * (1 - 0.22 * (k + 1) / 5), 0.003))
    if len(pts) < 2:
        return
    branches.append((pts, rr))
    if 0.007 < rr[-1] < 0.026 and abs(math.sin(a)) < 0.5:
        perches.append((pts[len(pts) // 2], rr[len(rr) // 2], a))
    if d > 0 and len(branches) < 420:
        nb_ = 3 if d >= 7 else (2 if rnd.random() < 0.55 else 3)
        for bi in range(nb_):
            na = a + (bi - (nb_ - 1) / 2) * rnd.uniform(0.45, 0.95) + rnd.uniform(-0.15, 0.15)
            if d >= 5:
                na = min(max(na, math.radians(12)), math.radians(168))
            grow(x, z, na, length * rnd.uniform(0.70, 0.86), rr[-1] * 0.72, d - 1, rnd.uniform(-0.09, 0.09))
        if 2 <= d <= 6 and len(pts) >= 4 and rnd.random() < 0.6:
            m_ = len(pts) // 2
            grow(pts[m_][0], pts[m_][1], a + rnd.choice((-1, 1)) * rnd.uniform(0.7, 1.2), length * 0.55, rr[m_] * 0.6, d - 2, rnd.uniform(-0.1, 0.1))
grow(-0.30, PZ0 + 0.08, math.radians(84), 0.42, 0.05, 8, 0.02)
for ang, L in ((196, 0.20), (214, 0.12), (-16, 0.22), (-34, 0.12)):
    grow(-0.30, PZ0 + 0.085, math.radians(ang), L, 0.02, 0, 0.0)
for pts, rr in branches:
    strand("ebony_tree", [(x, YT + r * 0.55, z) for (x, z), r in zip(pts, rr)], rr)
hill = [(x, PZ0 + 0.06 + 0.025 * math.sin(2.3 * x + 0.4) + 0.012 * math.sin(6.1 * x)) for x in linspace(PX0 + 0.04, PX1 - 0.04, 60)]
xz_tube("ebony_tree", hill, YT + 0.004, 0.007)
cx, cz = MOON
moon = [(cx + 0.13 * math.cos(math.radians(t)), cz + 0.13 * math.sin(math.radians(t))) for t in linspace(62, 298, 34)]
tx, tz = moon[-1]
d0 = 0.06; ri = math.hypot(tx - (cx + d0), tz - cz)
moon += [(cx + d0 + ri * math.cos(math.radians(t)), cz + ri * math.sin(math.radians(t))) for t in linspace(math.degrees(math.atan2(tz - cz, tx - cx - d0)) % 360, math.degrees(math.atan2(moon[0][1] - cz, moon[0][0] - cx - d0)), 26)]
flat(bm, moon, YT, YT + 0.006, N)
pts_all = [p for pts, rr in branches for p in pts]
def clear(x, z, dmin):
    return min(math.hypot(x - px, z - pz) for px, pz in pts_all) > dmin
nstar = ndot = 0
for _ in range(1500):
    if nstar >= 16 and ndot >= 22: break
    x, z = rnd.uniform(PX0 + 0.06, PX1 - 0.06), rnd.uniform(1.55, PZ1 - 0.06)
    if not ins(x, z) or math.hypot(x - cx, z - cz) < 0.19: continue
    if nstar < 16 and clear(x, z, 0.04):
        R = rnd.uniform(0.013, 0.024)
        star = [(x + (R if k % 2 == 0 else R * 0.32) * math.cos(math.pi * k / 4 + math.pi / 2), z + (R if k % 2 == 0 else R * 0.32) * math.sin(math.pi * k / 4 + math.pi / 2)) for k in range(8)]
        flat(bm, star, YT, YT + 0.004, N); nstar += 1
    elif ndot < 22 and clear(x, z, 0.025):
        sphere(bm, (x, YT + 0.003, z), rnd.uniform(0.004, 0.007), N, 8, 6); ndot += 1
CROW = [(1.00, 0.40), (0.87, 0.45), (0.80, 0.52), (0.70, 0.55), (0.62, 0.51), (0.45, 0.47), (0.28, 0.42), (0.10, 0.34),
        (-0.10, 0.25), (-0.16, 0.20), (0.02, 0.21), (0.20, 0.21), (0.33, 0.18), (0.39, 0.09), (0.40, 0.0), (0.45, 0.0),
        (0.46, 0.10), (0.52, 0.18), (0.64, 0.23), (0.75, 0.30), (0.85, 0.36), (0.90, 0.385)]
def crow(px, pz, s, facing, y0, depth):
    body = [(px + facing * (u - 0.43) * s, pz + v * s) for u, v in CROW]
    if facing < 0: body.reverse()
    flat(bm, body, y0, y0 + depth, EB)
    sphere(bm, (px + facing * (0.80 - 0.43) * s, y0 + depth + 0.001, pz + 0.47 * s), 0.0045, N, 8, 6)
rnd.shuffle(perches)
perches.sort(key=lambda p: -p[1])
crows = []
for (px, pz), pr, pa in perches:
    if len(crows) >= 3: break
    s = rnd.uniform(0.16, 0.20); facing = rnd.choice((-1, 1))
    body = [(px + facing * (u - 0.43) * s, pz + pr * 0.8 + v * s) for u, v in CROW]
    if all(math.hypot(px - qx, pz - qz) > 0.25 for qx, qz in crows) and all(ins(bx, bz) for bx, bz in body) \
            and math.hypot(px - cx, pz - cz) > 0.25 and pz > PZ0 + 0.25:
        crow(px, pz + pr * 0.8, s, facing, YT, 0.014)
        crows.append((px, pz))
log("tree branches", len(branches), "crows", len(crows), "stars", nstar, "studs", ndot)

# ---------------------------------------------------------------- the moon gate: lattice screen with a round opening
GY = YF - 0.012
def gate_skip(x, z):
    return math.hypot(x - GC[0], z - GC[1]) < GR1 - 0.02 or (abs(x - GC[0]) < DW + 0.11 and z < GC[1])
fret('y', GY, 0.024, -XI + PS, XI - PS, ZP, ZC, cell=0.08, skip=gate_skip)
ALPHA = math.asin(DW / GR0)                    # half-angle of the bottom sector opened into the passage
TH0, TH1 = -math.pi / 2 + ALPHA, 1.5 * math.pi - ALPHA
def arc_band(r0, r1, y0, y1, mi, n=110):
    """Annular band from TH0 to TH1 (the ring minus its bottom sector), extruded in y."""
    uvl = bm.loops.layers.uv.verify()
    before = set(bm.faces)
    def rv(r, y):
        return [bm.verts.new((GC[0] + r * math.cos(TH0 + (TH1 - TH0) * k / n), y, GC[1] + r * math.sin(TH0 + (TH1 - TH0) * k / n))) for k in range(n + 1)]
    i0, o0, i1, o1 = rv(r0, y0), rv(r1, y0), rv(r0, y1), rv(r1, y1)
    for k in range(n):
        for a, b in ((o0, i0), (i1, o1), (i0, i1), (o1, o0)):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    for a, b, c, d in ((i0[0], o0[0], o1[0], i1[0]), (i0[n], i1[n], o1[n], o0[n])):
        bm.faces.new((a, b, c, d))
    nf = new_faces(bm, before)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    for f in nf:
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.z)
arc_band(GR0, GR1, GY - 0.012, GY + 0.04, E)
arc_band(GR0 + 0.022, GR1 - 0.022, GY + 0.04, GY + 0.044, I)
for r in (GR0 + 0.006, GR1 - 0.006):
    xz_tube("brass_fine", [(GC[0] + r * math.cos(a), GC[1] + r * math.sin(a)) for a in linspace(TH0, TH1, 110)], GY + 0.043, 0.0045)
ZJ = GC[1] - math.sqrt(GR0 ** 2 - DW ** 2)     # where the jambs meet the ring
for sx in (-1, 1):                              # jambs: rosewood posts of the passage, satinwood face, brass edge
    box(bm, min(sx * DW, sx * (DW + 0.09)), max(sx * DW, sx * (DW + 0.09)), GY - 0.012, GY + 0.04, ZP, ZJ + 0.04, E, 0.006)
    box(bm, min(sx * (DW + 0.022), sx * (DW + 0.068)), max(sx * (DW + 0.022), sx * (DW + 0.068)), GY + 0.04, GY + 0.044, ZP + 0.05, ZJ, I, 0.002)
    xz_tube("brass_fine", [(sx * (DW + 0.006), ZP + 0.03), (sx * (DW + 0.006), ZJ + 0.02)], GY + 0.043, 0.0045)
NC = 12                                         # Gothic foils round the arch only; they stiffen the ring where it is thinnest
for k in range(NC):
    a0, a1 = TH0 + (TH1 - TH0) * k / NC, TH0 + (TH1 - TH0) * (k + 1) / NC
    foil = [(GC[0] + (GR0 - 0.085 + 0.08 * math.sin(math.pi * u)) * math.cos(a0 + (a1 - a0) * u),
             GC[1] + (GR0 - 0.085 + 0.08 * math.sin(math.pi * u)) * math.sin(a0 + (a1 - a0) * u)) for u in linspace(0, 1, 16)]
    rim = [(GC[0] + (GR0 + 0.004) * math.cos(a), GC[1] + (GR0 + 0.004) * math.sin(a)) for a in linspace(a1, a0, 10)]
    flat(bm, foil + rim, GY - 0.008, GY + 0.032, E)
    xz_tube("brass_fine", foil, GY + 0.034, 0.0035)
    if k: sphere(bm, (foil[0][0], GY + 0.034, foil[0][1]), 0.010, N, 10, 8)
box(bm, -DW, DW, GY - 0.03, GY + 0.05, ZP, ZP + 0.025, B, 0.004)                     # brass threshold plate
for sx in (-1, 1):
    fret('y', GY, 0.024, min(sx * XI, sx * W2) + PS, max(sx * XI, sx * W2) - PS, ZP, ZC, cell=0.075)
    COL.append(("gatejamb", (min(sx * DW, sx * W2), max(sx * DW, sx * W2), GY - 0.02, GY + 0.05, ZP, ZC)))
# no lintel collision: a capsule stepping up from the step onto the platform (right under the gate) needs ~2.74 m;
# the canopy box at ZC caps it, and the visible arch apex (2.54 m) only grazes the top of the capsule during the step
COL.append(("gatelintel", (-DW, DW, GY - 0.02, GY + 0.05, ZC - 0.03, ZC)))

# ---------------------------------------------------------------- side cornices, canopy, hanging spandrels
for sx in (-1, 1):
    fret('x', sx * W2 - 0.012, 0.024, YB + PS, YF - PS, ZCB, ZC, cell=0.08)
CX0, CX1, CY0, CY1 = -W2 - 0.09, W2 + 0.09, YB - 0.09, YF + 0.09
frame4(bm, CX0, CX1, CY0, CY1, ZC, ZC + 0.07, 0.11, E, 0.008)
box(bm, CX0 + 0.08, CX1 - 0.08, CY0 + 0.08, CY1 - 0.08, ZC + 0.05, ZC + 0.07, E)               # canopy board
box(bm, CX0 + 0.12, CX1 - 0.12, CY0 + 0.12, CY1 - 0.12, ZC + 0.045, ZC + 0.05, M)              # black mirror ceiling
COL.append(("canopy", (CX0, CX1, CY0, CY1, ZC, ZC + 0.24)))
# frieze of lacquer panels with struts, gilt ruyi heads, crown moulding
ZF0, ZF1 = ZC + 0.07, ZC + 0.20
for face_y, d, a, b in ((CY1, 1, CX0, CX1), (CY0, -1, CX0, CX1)):
    pbox('y', face_y, -d * 0.04, a, b, ZF0, ZF1, E, 0.004)
    xs_ = linspace(a + 0.05, b - 0.05, 12)
    for k in range(11):
        u0, u1 = xs_[k] + 0.018, xs_[k + 1] - 0.018
        pbox('y', face_y, d * 0.004, u0, u1, ZF0 + 0.02, ZF1 - 0.02, TK, 0.002)
        um = (u0 + u1) / 2
        arch = [(u0 + 0.012, ZF0 + 0.025)] + pointed_arch(u0 + 0.012, u1 - 0.012, ZF1 - 0.075, 0.05, 10) + [(u1 - 0.012, ZF0 + 0.025)]
        plate(arch, 'y', face_y + d * 0.004, d * 0.003, I)
        xz_tube("brass_fine", arch, face_y + d * 0.008, 0.0035, cyclic=True)
        plate(quatrefoil(um, ZF0 + 0.065, 0.022, 24), 'y', face_y + d * 0.007, d * 0.003, N)
    for x in xs_:
        pbox('y', face_y, d * 0.012, x - 0.014, x + 0.014, ZF0, ZF1, E, 0.003)
for face_x, d in ((CX1, 1), (CX0, -1)):
    pbox('x', face_x, -d * 0.04, CY0, CY1, ZF0, ZF1, E, 0.004)
    ys_ = linspace(CY0 + 0.05, CY1 - 0.05, 10)
    for k in range(9):
        u0, u1 = ys_[k] + 0.018, ys_[k + 1] - 0.018
        pbox('x', face_x, d * 0.004, u0, u1, ZF0 + 0.02, ZF1 - 0.02, TK, 0.002)
        arch = [(u0 + 0.012, ZF0 + 0.025)] + pointed_arch(u0 + 0.012, u1 - 0.012, ZF1 - 0.075, 0.05, 10) + [(u1 - 0.012, ZF0 + 0.025)]
        plate(arch, 'x', face_x + d * 0.004, d * 0.003, I)
        yz_tube("brass_fine", arch, face_x + d * 0.008, 0.0035, cyclic=True)
        plate(quatrefoil((u0 + u1) / 2, ZF0 + 0.065, 0.022, 24), 'x', face_x + d * 0.007, d * 0.003, N)
    for y in ys_:
        pbox('x', face_x, d * 0.012, y - 0.014, y + 0.014, ZF0, ZF1, E, 0.003)
frame4(bm, CX0 - 0.03, CX1 + 0.03, CY0 - 0.03, CY1 + 0.03, ZF1, ZF1 + 0.04, 0.13, E, 0.01)
frame4(bm, CX0 - 0.05, CX1 + 0.05, CY0 - 0.05, CY1 + 0.05, ZF1 + 0.04, ZF1 + 0.07, 0.14, E, 0.012)
URN = [(0.02, 0.0), (0.05, 0.02), (0.034, 0.05), (0.058, 0.10), (0.064, 0.13), (0.04, 0.17), (0.014, 0.20),
       (0.026, 0.215), (0.012, 0.235), (0.003, 0.29)]
COLLAR = [(0.0, 0.0), (0.05, 0.0), (0.058, 0.02), (0.04, 0.035), (0.03, 0.05), (0.045, 0.065), (0.0, 0.066)]
def finial(x, y, z, s=1.0):
    lathe(bm, COLLAR, x, y, 16, B, zs=s, rs=s, zo=z)
    sphere(bm, (x, y, z + 0.066 * s + 0.045 * s), 0.05 * s, O, 18, 12)
    lathe(bm, [(0.008, 0.0), (0.012, 0.01), (0.002, 0.06)], x, y, 8, B, zs=s, rs=s, zo=z + 0.066 * s + 0.09 * s)
ZK = ZF1 + 0.07                                 # canopy-top gallery: retains boxes stored on the canopy board
BAL2 = [(r * 0.012, z) for r, z in BAL]
def top_gallery(p0, p1):
    L = (Vector(p1) - Vector(p0)).length
    n = max(2, int(L / 0.07))
    for i in range(n):
        tt = (i + 0.5) / n
        lathe(bm, BAL2, p0[0] + (p1[0] - p0[0]) * tt, p0[1] + (p1[1] - p0[1]) * tt, 8, E, zs=0.11, zo=ZK)
top_gallery((CX0 + 0.08, CY1 + 0.01), (-0.42, CY1 + 0.01)); top_gallery((0.42, CY1 + 0.01), (CX1 - 0.08, CY1 + 0.01))
for sx in (-1, 1):
    top_gallery((sx * (CX1 + 0.01), CY0 + 0.08), (sx * (CX1 + 0.01), CY1 - 0.08))
frame4(bm, CX0 - 0.01, CX1 + 0.01, CY0 - 0.01, CY1 + 0.03, ZK + 0.11, ZK + 0.135, 0.045, E, 0.006)
for sx in (-1, 1):
    for y in (CY0 - 0.02, CY1 + 0.02):
        finial(sx * (CX1 + 0.02), y, ZK + 0.135, 1.1)     # caps over the corner tenons
# maker's cartouche: oval satinwood plate in a rosewood rim, C-scroll ears, broken-scroll pediment; carries the lantern bracket
EC = (0.0, ZK + 0.22); ERX, ERZ = 0.28, 0.19
oval = [(EC[0] + ERX * math.cos(a), EC[1] + ERZ * math.sin(a)) for a in linspace(0, 2 * math.pi, 64)][:-1]
flat(bm, oval, CY1, CY1 + 0.04, E)
flat(bm, [(EC[0] + (ERX - 0.035) * math.cos(a), EC[1] + (ERZ - 0.035) * math.sin(a)) for a in linspace(0, 2 * math.pi, 64)][:-1], CY1 + 0.04, CY1 + 0.044, I)
xz_tube("ebony_roll", oval, CY1 + 0.044, 0.012, cyclic=True)
for sx in (-1, 1):
    ear = [(sx * (ERX - 0.02 + 0.16 * u), EC[1] - 0.05 - 0.12 * math.sin(math.pi * u * 0.8)) for u in linspace(0, 1, 20)]
    xz_tube("ebony_roll", ear, CY1 + 0.03, 0.016)
    xz_tube("brass_fine", [(sx * (ERX + 0.14 + 0.05 * (1 - 0.8 * k / 50) * math.cos(2 * math.pi * 1.5 * k / 50)), EC[1] - 0.12 + 0.05 * (1 - 0.8 * k / 50) * math.sin(2 * math.pi * 1.5 * k / 50)) for k in range(51)], CY1 + 0.046, 0.005)
cm = [(EC[0] + 0.07 * math.cos(math.radians(a)), EC[1] + 0.04 + 0.07 * math.sin(math.radians(a))) for a in linspace(120, 420, 30)]
icc = (EC[0], EC[1] + 0.073)
a1 = math.degrees(math.atan2(cm[-1][1] - icc[1], cm[-1][0] - icc[0])); a0 = math.degrees(math.atan2(cm[0][1] - icc[1], cm[0][0] - icc[0]))
rin = math.hypot(cm[-1][0] - icc[0], cm[-1][1] - icc[1])
cm += [(icc[0] + rin * math.cos(math.radians(a)), icc[1] + rin * math.sin(math.radians(a))) for a in linspace(a1, a0 - 360, 24)][1:-1]
flat(bm, cm, CY1 + 0.044, CY1 + 0.05, N)
for f in (-1, 1):
    crow(f * -0.13, EC[1] - 0.13, 0.15, f, CY1 + 0.044, 0.012)
# lantern bracket from the cartouche: lights the step and the threshold (player walks under it: bottom at 2.33 m)
LB = (0.0, CY1 + 0.34, ZC - 0.12)
strand("brass_rod", [(0.0, CY1 + 0.045, EC[1] - 0.08), (0.0, CY1 + 0.20, EC[1] - 0.10), (0.0, CY1 + 0.32, ZC + 0.02), (0.0, LB[1], ZC - 0.02)], [0.01, 0.009, 0.008, 0.008])
lathe(bm, [(0.0, 0.0), (0.06, 0.0), (0.075, 0.03), (0.05, 0.05), (0.012, 0.08), (0.0, 0.09)], LB[0], LB[1], 16, B, zo=LB[2])            # roof
lathe(bm, [(0.0, 0.0), (0.045, 0.0), (0.055, 0.05), (0.055, 0.17), (0.045, 0.21), (0.0, 0.212)], LB[0], LB[1], 16, O, zo=LB[2] - 0.21)   # glass
lathe(bm, [(0.0, 0.0), (0.05, 0.0), (0.06, 0.015), (0.0, 0.025)], LB[0], LB[1], 16, B, zo=LB[2] - 0.235)                           # base
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    strand("brass_rod", [(LB[0] + 0.06 * math.cos(a), LB[1] + 0.06 * math.sin(a), LB[2] - 0.225), (LB[0] + 0.06 * math.cos(a), LB[1] + 0.06 * math.sin(a), LB[2] + 0.02)], [0.004, 0.004])
for sx in (-1, 1):
    for sy in (-1, 1):
        mount(sx * (CX1 + 0.05) * 0.999, (CY1 + 0.05) if sy > 0 else (CY0 - 0.05), ZF1 + 0.055, sx, sy, 0.06)
# inverted spandrels (daogua yazi) under the canopy at every front and side opening
def spandrel_xz(x, y, sx, size=0.16):
    pts = [(x, ZC), (x + sx * size, ZC)] + [(x + sx * size * (1 - math.sin(t)), ZC - size * (1 - math.cos(t))) for t in linspace(0, math.pi / 2, 12)]
    pts = dedupe(pts)
    flat(bm, pts if sx > 0 else list(reversed(pts)), y - 0.012, y + 0.012, E)
    xz_tube("brass_fine", [(x + sx * size * (1 - math.sin(t)), ZC - size * (1 - math.cos(t))) for t in linspace(0, math.pi / 2, 12)], y + 0.014, 0.004)
def volute(axis_x, cy, cz, r0, turns=1.6, sy=1, key="brass_fine", rad=0.004):
    pts = [(cy + sy * r0 * (1 - 0.8 * k / 60) * math.cos(2 * math.pi * turns * k / 60), cz + r0 * (1 - 0.8 * k / 60) * math.sin(2 * math.pi * turns * k / 60)) for k in range(61)]
    yz_tube(key, pts, axis_x, rad)
def console(y0, x, sy, L=0.32, H=0.42):
    """Baroque S-scroll knee brace from post to cornice: stiffens the canopy over the open side bays."""
    prof = [(y0 + sy * (L * (1 - u) ** 1.3 + 0.035 * math.sin(2 * math.pi * u)), ZCB - H * u) for u in linspace(0, 1, 30)]
    poly = dedupe([(y0, ZCB)] + prof + [(y0, ZCB - H)])
    outline_x(bm, poly, x - 0.016, x + 0.016, E)
    for xs_ in (x - 0.018, x + 0.018):
        yz_tube("brass_fine", prof, xs_, 0.0035)
        volute(xs_, y0 + sy * 0.055, ZCB - H + 0.07, 0.05, sy=sy)
        volute(xs_, y0 + sy * (L - 0.05), ZCB - 0.045, 0.035, sy=-sy)
    plate(quatrefoil(y0 + sy * 0.13, ZCB - 0.12, 0.03, 32), 'x', x + 0.016, 0.003, I)
    plate(quatrefoil(y0 + sy * 0.13, ZCB - 0.12, 0.03, 32), 'x', x - 0.016, -0.003, I)
for sx in (-1, 1):
    console(YB + PS + 0.012, sx * W2, 1)
    console(YF - PS - 0.012, sx * W2, -1)

RZ = ZC - 0.03
strand("brass_rod", [(CX0 - 0.05, CY1 + 0.04, RZ), (CX1 + 0.05, CY1 + 0.04, RZ)], [0.011, 0.011])
for sx in (-1, 1):
    strand("brass_rod", [(sx * (W2 + 0.12), CY0 + 0.02, RZ + 0.06), (sx * (W2 + 0.12), CY1 + 0.04, RZ + 0.06)], [0.011, 0.011])
    for p in ((sx * (CX1 + 0.05), CY1 + 0.04, RZ), (sx * (W2 + 0.12), CY0 + 0.02, RZ + 0.06)):
        sphere(bm, p, 0.022, B, 12, 8)                                                      # rod ends
for x in linspace(CX0 + 0.02, CX1 - 0.02, 34):
    yz_tube("brass_fine", circle(CY1 + 0.04, RZ, 0.018, 16), x, 0.003, cyclic=True)        # curtain rings
for sx in (-1, 1):
    for y in linspace(CY0 + 0.05, CY1, 24):
        xz_tube("brass_fine", circle(sx * (W2 + 0.12), RZ + 0.06, 0.018, 16), y, 0.003, cyclic=True)
for p, d in (((-(XI + 0.07), YF + 0.07, 1.30), (0, 1)), (((XI + 0.07), YF + 0.07, 1.30), (0, 1)),
             ((-(W2 + 0.07), YF + 0.0, 1.20), (-1, 0)), (((W2 + 0.07), YF + 0.0, 1.20), (1, 0))):
    hx, hy, hz = p                                                                            # tie-back hooks
    strand("brass_rod", [(hx - d[0] * 0.05, hy - d[1] * 0.05, hz), (hx, hy, hz), (hx + d[0] * 0.03, hy + d[1] * 0.03, hz + 0.05)], [0.007, 0.007, 0.006])
    sphere(bm, (hx + d[0] * 0.03, hy + d[1] * 0.03, hz + 0.05), 0.012, B, 8, 6)

# ---------------------------------------------------------------- on the platform: kang table, lamp, pipe, hard pillow
TX, TY, TW, TD, TH = 0.98, 0.44, 0.78, 0.46, 0.28
ZM = ZP + 0.12                                            # top of the mattress
box(bm, TX - TW / 2, TX + TW / 2, TY - TD / 2, TY + TD / 2, ZM + TH - 0.03, ZM + TH, E, 0.008)
box(bm, TX - TW / 2 + 0.02, TX + TW / 2 - 0.02, TY - TD / 2 + 0.02, TY + TD / 2 - 0.02, ZM + TH - 0.06, ZM + TH - 0.03, I, 0.003)
box(bm, TX - TW / 2 + 0.01, TX + TW / 2 - 0.01, TY - TD / 2 + 0.01, TY + TD / 2 - 0.01, ZM + TH - 0.11, ZM + TH - 0.06, E, 0.015)
for sx in (-1, 1):
    for sy in (-1, 1):
        hoof_leg(TX + sx * (TW / 2 - 0.04), TY + sy * (TD / 2 - 0.04), sx, sy, z0=ZM, z1=ZM + TH - 0.10, r=0.022)
ZT = ZM + TH
box(bm, TX - 0.20, TX + 0.20, TY - 0.13, TY + 0.13, ZT, ZT + 0.012, B, 0.004)          # brass tray
box(bm, TX - 0.19, TX + 0.19, TY - 0.12, TY + 0.12, ZT + 0.012, ZT + 0.016, E, 0.002)
LAMP = [(0.0, 0.0), (0.055, 0.0), (0.06, 0.012), (0.03, 0.03), (0.022, 0.06), (0.05, 0.075), (0.05, 0.085), (0.0, 0.086)]
lathe(bm, LAMP, TX + 0.09, TY, 18, B, zo=ZT + 0.016)
CHIM = [(0.0, 0.0), (0.035, 0.0), (0.05, 0.04), (0.052, 0.07), (0.03, 0.12), (0.016, 0.15), (0.0, 0.151)]
lathe(bm, CHIM, TX + 0.09, TY, 18, O, zo=ZT + 0.10)                                    # dark glass chimney
pipe = [(TX - 0.30, TY - 0.06, ZT + 0.03), (TX + 0.02, TY + 0.03, ZT + 0.03)]
strand("legs", pipe, [0.011, 0.011])
for p in pipe:
    sphere(bm, p, 0.014, B, 10, 8)
sphere(bm, (TX - 0.16, TY - 0.02, ZT + 0.05), 0.026, I, 14, 10)                       # ceramic bowl
lathe(bm, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.025), (0.0, 0.026)], TX - 0.08, TY + 0.08, 14, N, zo=ZT + 0.016)   # opium box
COL.append(("kang", (TX - TW / 2, TX + TW / 2, TY - TD / 2, TY + TD / 2, ZM, ZT + 0.2)))
# hard lacquered pillow with mother-of-pearl ends (the opium-den pillow)
box(bm, -1.36, -1.16, 0.85, 1.01, ZM, ZM + 0.12, I, 0.012)
for xe in (-1.36, -1.16):
    pbox('x', xe, 0.004 if xe > -1.2 else -0.004, 0.88, 0.98, ZM + 0.02, ZM + 0.10, N, 0.002)
COL.append(("hardpillow", (-1.36, -1.16, 0.85, 1.01, ZM, ZM + 0.12)))

frame_obj = finish("NB_Frame", bm, FRAME_MATS, "Frame")
frame_obj.data.set_sharp_from_angle(angle=math.radians(40))
flush_tubes("NB_EbonyRoll", "ebony_roll", "Ebony", "Frame", res=2)
flush_tubes("NB_Legs", "legs", "Rosewood", "Frame", res=3)
flush_tubes("NB_Twist", "twist", "Rosewood", "Frame", res=2)
flush_tubes("NB_BrassFine", "brass_fine", "Brass", "Frame", res=1)
flush_tubes("NB_BrassBail", "brass_bail", "Brass", "Frame", res=2)
flush_tubes("NB_BrassRod", "brass_rod", "Brass", "Frame", res=2)
flush_tubes("NB_BrassBead", "brass_bead", "Brass", "Frame", res=2)
flush_tubes("NB_EbonyTree", "ebony_tree", "Ebony", "Frame", res=1)

# ---------------------------------------------------------------- bedding (as v3)
bm = bmesh.new()
box(bm, -1.36, 1.36, 0.10, YF - 0.06, ZP, ZM, 0, 0.03, 3)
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

# black satin coverlet thrown over the sleeper's half, spilling over the platform edge toward the gate
CXa, CXb, C0, C1 = -1.32, -0.12, 0.30, 1.80
rows, cols = int((C1 - C0) / 0.03) + 1, int((CXb - CXa) / 0.03) + 1
cover = grid("NB_Coverlet", rows, cols,
             lambda i, j: (CXa + (CXb - CXa) * j / (cols - 1), C0 + (C1 - C0) * i / (rows - 1), ZM + 0.06 + 0.004 * math.sin(j * 0.7 + i * 0.3)),
             lambda i, j: ((CXb - CXa) * j / (cols - 1), (C1 - C0) * i / (rows - 1)), "SatinOxblood", "Bedding")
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
BOL = [(0.02, 0.0), (0.07, 0.015), (0.09, 0.06), (0.09, 0.62), (0.07, 0.665), (0.02, 0.68)]
lathe(bmp, BOL, seg=20, mi=1, matrix=Matrix.Translation((-1.28, 0.18, ZM + 0.09)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))   # bolster along the back rail
lathe(bmp, BOL, seg=20, mi=1, matrix=Matrix.Translation((1.30, 0.92, ZM + 0.09)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
pillow(bmp, 0.55, 0.40, 0.14, Matrix.Translation((-0.92, 0.30, ZM + 0.16)) @ Matrix.Rotation(math.radians(70), 4, 'X'), 0)
pillow(bmp, 0.50, 0.40, 0.13, Matrix.Translation((0.20, 0.30, ZM + 0.14)) @ Matrix.Rotation(math.radians(72), 4, 'X') @ Matrix.Rotation(math.radians(-8), 4, 'Z'), 0)
pillow(bmp, 0.52, 0.52, 0.10, Matrix.Translation((0.95, 1.50, ZM + 0.05)), 1)             # sitting cushion by the gate
pillows = finish("NB_Pillows", bmp, ["SilkBlack", "SatinOxblood"], "Bedding")
make_collider(pillows, 20.0)

# ---------------------------------------------------------------- veils
ZTOP = ZC - 0.02
hang, ties = [], []
for sx in (-1, 1):
    # gauze inside the moon gate, parted and tied to the inset posts; lace hem pools on the step deck
    hang.append(panel("NB_VeilGate%+d" % sx, ((sx * 0.02, CY1 + 0.04), (sx * (XI + 0.02), CY1 + 0.04)), ZTOP - 0.03,
                      ((sx * (XI - 0.03), YF + 0.10), (sx * (XI + 0.06), YF + 0.16)), 1.30,
                      ((sx * (XI - 0.14), SY1 + 0.08), (sx * (XI + 0.14), SY1 + 0.20)), (sx * 0.3, 1.0), 0.20, 1.45, 11, 54,
                      ["Tulle", "Lace"], 1, seed=61 + sx))
    ties.append((sx * (XI + 0.015), YF + 0.13, 1.30))
    # black lace over each open side, falling from the canopy, gathered at the front corner post
    hang.append(panel("NB_VeilSide%+d" % sx, ((sx * (W2 + 0.12), YB + 0.02), (sx * (W2 + 0.12), YF - 0.10)), ZTOP + 0.03,
                      ((sx * (W2 + 0.11), YF - 0.06), (sx * (W2 + 0.15), YF + 0.08)), 1.20,
                      ((sx * (W2 + 0.18), YF + 0.20), (sx * (W2 + 0.38), YF + 0.02)), (sx * 0.6, 1.0), 0.35, 1.55, 11, 54,
                      ["Lace"], 0, seed=71 + sx, border=0))
    ties.append((sx * (W2 + 0.13), YF + 0.01, 1.20))
for o in hang:
    cloth(o, 0.06, 5, 0.05, 2.0, 6, pinned=True)
simulate(hang)

ribbon("NB_Valance_Front", (CX0 - 0.055, CY1 + 0.065), (CX1 + 0.055, CY1 + 0.065), ZC + 0.12, (0, 1), 6, 0.08, 0.18, "Lace")
ribbon("NB_Valance_L", (CX0 - 0.065, CY0), (CX0 - 0.065, CY1 + 0.065), ZC + 0.12, (1, 0), 4, 0.08, 0.18, "Lace")
ribbon("NB_Valance_R", (CX1 + 0.065, CY0), (CX1 + 0.065, CY1 + 0.065), ZC + 0.12, (1, 0), 4, 0.08, 0.18, "Lace")

bmt = bmesh.new()
for x, y, z in ties:
    bmesh.ops.create_cone(bmt, cap_ends=False, cap_tris=False, segments=24, radius1=0.075, radius2=0.075, depth=0.04,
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

# simple collision for Unreal (UCX_<mesh>_NN): one box per structural proxy, plus the mattress top for the bedding
extra = []
def ucx(mesh_name, k, b):
    bmc = bmesh.new(); box(bmc, *b)
    me = bpy.data.meshes.new("UCX_%s_%02d" % (mesh_name, k)); bmc.to_mesh(me); bmc.free()
    o = bpy.data.objects.new(me.name, me); coll.objects.link(o); extra.append(o)
for k, (nm, b) in enumerate([c for c in COL if c[0] not in ("hardpillow",)]):
    ucx("SM_NoirBed_Frame", k, b)
ucx("SM_NoirBed_Bedding", 0, (-1.36, 1.36, 0.10, YF - 0.06, ZP, ZM))
# sockets: where the player sleeps, sits, enters; where lights sit (parented to the frame mesh -> Unreal sockets)
fr = bpy.data.objects.get("SM_NoirBed_Frame")
for nm, loc, yaw in (("SOCKET_Sleep", (-0.95, 0.95, ZM + 0.10), 90), ("SOCKET_LieCentre", (-0.30, 0.95, ZM + 0.02), 90),
                     ("SOCKET_SitEdge", (-0.20, YF - 0.25, ZM), 90), ("SOCKET_SitStep", (-0.60, SY0 + 0.22, SZ), 90),
                     ("SOCKET_Enter", (0.0, SY1 + 0.45, 0.0), -90), ("SOCKET_StandInside", (0.0, 1.30, ZM), 90),
                     ("SOCKET_Lamp", (TX + 0.09, TY, ZT + 0.17), 0), ("SOCKET_Lantern", (LB[0], LB[1], LB[2] - 0.10), 0)):
    e = bpy.data.objects.new(nm, None); coll.objects.link(e)
    e.empty_display_size = 0.1; e.location = loc; e.rotation_euler = (0, 0, math.radians(yaw))
    if fr: e.parent = fr
    extra.append(e)
for o in scene.objects: o.select_set(o in final or o in extra)
fbx = os.path.join(OUT, "NoirBed.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_mesh_modifiers=True,
                         add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
log("exported", fbx, os.path.getsize(fbx))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "noir_bed.blend"))

# ---------------------------------------------------------------- previews: workbench (form) + Eevee (noir mood)
for o in extra:
    o.hide_render = True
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
    bmw = bmesh.new(); box(bmw, -6, 6, -0.36, -0.10, 0.0, 4.25)
    wl = finish("PV_Wall", bmw, ["Velvet"], None, smooth=False)
    def light(name, kind, loc, target, energy, color, size=1.0):
        ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
        if kind == 'AREA': ld.size = size
        if kind == 'SPOT': ld.spot_size = math.radians(40); ld.spot_blend = 0.6
        lo = bpy.data.objects.new(name, ld); coll.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    light("Moon", 'AREA', (4.5, 3.5, 3.2), (0, 1.0, 1.4), 650, (0.55, 0.65, 1.0), 2.0)     # cold window light
    light("Candle", 'POINT', (TX + 0.09, TY, ZT + 0.17), (0, 0, 0), 70, (1.0, 0.55, 0.25))            # warm, low, by the seat
    light("Lantern", 'POINT', (LB[0], LB[1], LB[2] - 0.10), (0, 0, 0), 25, (1.0, 0.62, 0.3))
    light("Rim", 'SPOT', (-2.5, 4.5, 3.6), (0, 1.0, 1.6), 700, (0.9, 0.85, 1.0))
    light("Fill", 'AREA', (0.0, 4.5, 2.0), (0, 0.5, 1.6), 170, (1.0, 0.86, 0.72), 3.0)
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
    shot("bed_v7_wb_overall.png", (3.9, 6.4, 2.3), (0.0, 1.0, 1.5), 30)
    shot("bed_v7_wb_gate.png", (0.0, 6.0, 1.6), (0.0, 1.0, 1.6), 32, clay=True, res=(1500, 1500))
    shot("bed_v7_wb_kang.png", (1.5, 3.2, 1.35), (0.40, 0.95, 0.85), 35, res=(1500, 1100))
    shot("bed_v7_wb_side.png", (4.8, 1.2, 1.4), (0.0, 1.0, 1.25), 30, clay=True, res=(1500, 1100))
except Exception as e:
    log("workbench preview failed:", e)
if "--noir" in sys.argv or os.environ.get("NOIRBED_EEVEE"):
    try:
        noir_setup(); darken_for_noir()
        noir("bed_v7_noir_overall.png", (3.9, 6.4, 2.3), (0.0, 1.0, 1.5), 30)
        noir("bed_v7_noir_inside.png", (0.0, 2.9, 1.75), (-0.2, 0.6, 0.85), 30, res=(1600, 1150))
        noir("bed_v7_noir_gate.png", (0.3, 5.6, 1.6), (0.0, 1.0, 1.6), 30, res=(1500, 1500))
    except Exception as e:
        log("noir preview failed:", e)
log("DONE")

