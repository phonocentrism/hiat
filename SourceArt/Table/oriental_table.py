# Hiat: low oriental sitting table for the chamber centre, its lace runner and a floor cushion.
# Board (Miro, FURNITURE F5): oval floor table for seven, 2.6 x 1.5 m, top at 0.35 m, black-red lacquer with a
# mother-of-pearl rim, floor cushions around it, head seat facing the fireplace. Nikita's refs (17 Dec): inlaid oval
# table with bronze mounts and ball-and-claw legs, ivory lace cloth.
# Kang-table build: lacquered oval top with a bullnose-and-cove edge, gilt lines and a mother-of-pearl lozenge border,
# a cusped (polylobed) apron with a gilt bead and pendant drops, six short cabriole legs with gilt knee mounts and gilt
# claws gripping mother-of-pearl balls.
# Outputs in <out_dir> (Blender metres, Z up, long axis X; origin on the floor at the centre):
#   OrientalTable.fbx  slots Lacquer, LacquerBlack, Pearl, Gilt
#   TableRunner.fbx    slot Lace: lies on the top along X and drapes over both ends
#   FloorCushion.fbx   slots Velvet, Cord, Tassel: one cushion, origin on the floor at its centre
#   OrientalTable.json top height, size and the seven seats (in Unreal axes: y and yaw flipped)
# Run: blender -b --factory-startup --python oriental_table.py -- <out_dir> [preview_prefix]
import bpy, bmesh, math, sys, json, os
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/otable/out"
PREVIEW = args[1] if len(args) > 1 else ""
os.makedirs(OUT, exist_ok=True)

A, B = 1.30, 0.75            # top half-axes at the outer edge (m)
TOP = 0.35                   # top surface
TH = 0.035                   # top thickness
ZU = TOP - TH                # underside
INLAY = TOP + 0.0006         # inlay strips sit just above the lacquer
Z = Vector((0.0, 0.0, 1.0))


class Mesh:
    def __init__(self, mats):
        self.mats = mats
        self.V, self.F, self.M, self.UV = [], [], [], []

    def add(self, verts, faces, mat, uvs=None):
        o = len(self.V)
        self.V.extend(tuple(v) for v in verts)
        mi = self.mats.index(mat)
        for i, f in enumerate(faces):
            self.F.append(tuple(j + o for j in f)); self.M.append(mi)
            self.UV.append(uvs[i] if uvs else None)


# ------------------------------------------------------------------ ellipse helpers
def P(t):
    return Vector((A * math.cos(t), B * math.sin(t), 0.0))


def N(t):
    return Vector((B * math.cos(t), A * math.sin(t), 0.0)).normalized()


def off(t, d, z):
    return P(t) + N(t) * d + Vector((0.0, 0.0, z))


_NT = 6000
TS = [2 * math.pi * i / _NT for i in range(_NT + 1)]
LS = [0.0]
for _i in range(_NT):
    LS.append(LS[-1] + (P(TS[_i + 1]) - P(TS[_i])).length)
PERIM = LS[-1]


def t_at(s):
    s = s % PERIM
    lo, hi = 0, len(LS) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if LS[mid] <= s:
            lo = mid
        else:
            hi = mid
    f = (s - LS[lo]) / max(1e-12, LS[hi] - LS[lo])
    return TS[lo] + f * (TS[hi] - TS[lo])


def ring_ts(n):
    return [t_at(PERIM * i / n) for i in range(n)]


# ------------------------------------------------------------------ generic builders
def sweep(mesh, profile, ts, mat):
    """profile: [(d, z)] swept around the oval; ordered top-inner -> out -> down -> bottom-inner (normals outward)."""
    n, m = len(ts), len(profile)
    vs = [off(t, d, z) for (d, z) in profile for t in ts]
    fs = []
    for j in range(m - 1):
        for i in range(n):
            i2 = (i + 1) % n
            fs.append((j * n + i, (j + 1) * n + i, (j + 1) * n + i2, j * n + i2))
    mesh.add(vs, fs, mat)


def disk(mesh, d_edge, z, ts, mat, scales, down=False):
    """Fill the oval inside the offset ring d_edge at height z with concentric rings (scales from 0 to 1)."""
    c = Vector((0.0, 0.0, z))
    edge = [off(t, d_edge, z) for t in ts]
    n = len(ts)
    vs = [c]
    for s in scales[1:]:
        vs.extend(c + (e - c) * s for e in edge)
    fs = []
    for i in range(n):
        i2 = (i + 1) % n
        fs.append((0, 1 + i2, 1 + i) if down else (0, 1 + i, 1 + i2))
    for r in range(len(scales) - 2):
        a, b = 1 + r * n, 1 + (r + 1) * n
        for i in range(n):
            i2 = (i + 1) % n
            fs.append((b + i, a + i, a + i2, b + i2) if down else (a + i, b + i, b + i2, a + i2))
    mesh.add(vs, fs, mat)


def band(mesh, d0, d1, z, ts, mat):
    n = len(ts)
    vs = []
    for t in ts:
        vs.append(off(t, d0, z)); vs.append(off(t, d1, z))
    fs = [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)]
    mesh.add(vs, fs, mat)


def lathe(mesh, origin, axis, profile, seg, mat):
    """profile [(r, t)] along axis (t increasing); r == 0 makes a pole. Normals outward."""
    origin, axis = Vector(origin), Vector(axis).normalized()
    u = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))).normalized()
    w = axis.cross(u)
    vs, rings = [], []
    for (r, t) in profile:
        if r <= 1e-7:
            rings.append([len(vs)]); vs.append(origin + axis * t)
        else:
            ring = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                ring.append(len(vs)); vs.append(origin + axis * t + (u * math.cos(a) + w * math.sin(a)) * r)
            rings.append(ring)
    fs = []
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for j in range(seg):
            j2 = (j + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                fs.append((a[0], b[j2], b[j]))
            elif len(b) == 1:
                fs.append((a[j], a[j2], b[0]))
            else:
                fs.append((a[j], a[j2], b[j2], b[j]))
    mesh.add(vs, fs, mat)


def ellipsoid(mesh, c, ax, ay, az, rx, ry, rz, mat, seg=16, rings=10):
    """Unit sphere mapped into the right-handed frame (ax, ay, az) with radii (rx, ry, rz)."""
    c = Vector(c)
    vs, fs = [], []
    vs.append(c - az * rz)
    for i in range(1, rings):
        ph = math.pi * i / rings
        for k in range(seg):
            a = 2 * math.pi * k / seg
            x, y, z = math.sin(ph) * math.cos(a), math.sin(ph) * math.sin(a), -math.cos(ph)
            vs.append(c + ax * (x * rx) + ay * (y * ry) + az * (z * rz))
    vs.append(c + az * rz)
    top = len(vs) - 1
    for k in range(seg):
        k2 = (k + 1) % seg
        fs.append((0, 1 + k2, 1 + k))
    for i in range(rings - 2):
        a, b = 1 + i * seg, 1 + (i + 1) * seg
        for k in range(seg):
            k2 = (k + 1) % seg
            fs.append((a + k, a + k2, b + k2, b + k))
    last = 1 + (rings - 2) * seg
    for k in range(seg):
        k2 = (k + 1) % seg
        fs.append((last + k, last + k2, top))
    mesh.add(vs, fs, mat)


def tube(mesh, pts, radii, sides, mat, closed=False, tip=False, up_frame=False):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rad = radii if isinstance(radii, (list, tuple)) else [radii] * n
    tans = []
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[i - 1]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        tans.append(t.normalized())
    frames = []
    if up_frame:
        for t in tans:
            nr = t.cross(Z).normalized(); frames.append((nr, t.cross(nr).normalized()))
    else:
        ref = Z if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
        nr = tans[0].cross(ref).normalized()
        for i in range(n):
            if i:
                ax = tans[i - 1].cross(tans[i])
                if ax.length > 1e-9:
                    nr = Matrix.Rotation(tans[i - 1].angle(tans[i]), 3, ax.normalized()) @ nr
            bi = tans[i].cross(nr).normalized(); nr = bi.cross(tans[i]).normalized()
            frames.append((nr, bi))
    vs = []
    for i in range(n):
        nr, bi = frames[i]
        for k in range(sides):
            a = 2 * math.pi * k / sides
            vs.append(pts[i] + (nr * math.cos(a) + bi * math.sin(a)) * rad[i])
    fs = []
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((i * sides + k, i * sides + k2, i2 * sides + k2, i2 * sides + k))
    if tip and not closed:
        vs.append(pts[-1] + tans[-1] * rad[-1] * 1.6)
        tp = len(vs) - 1; o = (n - 1) * sides
        for k in range(sides):
            fs.append((o + k, o + (k + 1) % sides, tp))
    mesh.add(vs, fs, mat)


# ------------------------------------------------------------------ the table
T = Mesh(["Lacquer", "LacquerBlack", "Pearl", "Gilt"])
TS256 = ring_ts(256)

# top: flat field, bullnose-and-cove edge, underside
disk(T, -0.070, TOP, TS256, "Lacquer", [0.0, 0.25, 0.5, 0.72, 0.88, 1.0])
EDGE = [(-0.070, 0.0), (-0.012, 0.0), (-0.0045, -0.0012), (-0.0010, -0.0045), (0.0, -0.0085), (-0.0012, -0.0125),
        (-0.0045, -0.0155), (-0.0070, -0.0185), (-0.0058, -0.0222), (-0.0034, -0.0258), (-0.0048, -0.0298),
        (-0.0100, -0.0333), (-0.0180, -0.0350), (-0.0450, -0.0350)]
sweep(T, [(d, TOP + z) for (d, z) in EDGE], TS256, "Lacquer")
disk(T, -0.045, ZU, TS256, "LacquerBlack", [0.0, 0.4, 0.75, 1.0], down=True)

# inlay: gilt lines either side of a mother-of-pearl border of lozenges and dots
band(T, -0.0660, -0.0625, INLAY, TS256, "Gilt")
band(T, -0.0545, -0.0518, INLAY, TS256, "Pearl")
band(T, -0.0282, -0.0255, INLAY, TS256, "Pearl")
band(T, -0.0200, -0.0172, INLAY, TS256, "Gilt")
NLOZ = int(round(PERIM / 0.046))
for k in range(NLOZ):
    s = PERIM * k / NLOZ
    tl, tr, tm = t_at(s - 0.0155), t_at(s + 0.0155), t_at(s)
    L, R = off(tl, -0.0400, INLAY), off(tr, -0.0400, INLAY)
    I, O = off(tm, -0.0490, INLAY), off(tm, -0.0310, INLAY)
    T.add([L, O, R, I], [(0, 1, 2, 3)], "Pearl")
    td = t_at(s + PERIM / NLOZ / 2)
    c = off(td, -0.0400, INLAY)
    t8 = [c + (N(td) * math.cos(2 * math.pi * j / 8) + Vector((-N(td).y, N(td).x, 0)) * math.sin(2 * math.pi * j / 8)) * 0.0042
          for j in range(8)]
    T.add([c] + t8, [(0, 1 + j, 1 + (j + 1) % 8) for j in range(8)], "Pearl")

# legs: six, by equal arc length, two on the long-side middles
LEG_S = [PERIM * (2 * k + 1) / 12 for k in range(6)]
LEG_T = [t_at(s) for s in LEG_S]

# apron: cusped, four lobes per span, pendant drops from the centre cusps
NAP = 720


def apron_bottom(u):
    e = 0.13
    if u < e or u > 1 - e:
        w = (u / e) if u < e else ((1 - u) / e)
        return 0.205 + 0.050 * (3 * w * w - 2 * w * w * w)
    uu = (u - e) / (1 - 2 * e)
    return 0.255 + 0.025 * abs(math.sin(4 * math.pi * uu)) ** 0.75


def span_u(s):
    s = s % PERIM
    for k in range(6):
        s0 = LEG_S[k]; s1 = LEG_S[(k + 1) % 6] + (PERIM if k == 5 else 0.0)
        ss = s if s >= s0 else s + PERIM
        if s0 <= ss < s1:
            return (ss - s0) / (s1 - s0)
    return 0.0


ap_s = [PERIM * i / NAP for i in range(NAP)]
ap_t = [t_at(s) for s in ap_s]
ap_z = [apron_bottom(span_u(s)) for s in ap_s]
vs, fs = [], []
for t, zb in zip(ap_t, ap_z):
    vs += [off(t, -0.055, zb), off(t, -0.055, ZU + 0.001), off(t, -0.073, ZU + 0.001), off(t, -0.073, zb)]
for i in range(NAP):
    a, b = 4 * i, 4 * ((i + 1) % NAP)
    fs.append((a + 0, b + 0, b + 1, a + 1))          # outer face
    fs.append((b + 3, a + 3, a + 2, b + 2))          # inner face
    fs.append((a + 0, a + 3, b + 3, b + 0))          # cusped bottom edge
T.add(vs, fs, "LacquerBlack")
tube(T, [off(t, -0.0548, zb + 0.0015) for t, zb in zip(ap_t, ap_z)], 0.0026, 6, "Gilt", closed=True, up_frame=True)
for k in range(6):
    s = (LEG_S[k] + (LEG_S[(k + 1) % 6] + (PERIM if k == 5 else 0.0))) / 2
    t = t_at(s)
    top = off(t, -0.064, 0.256)
    lathe(T, top, (0, 0, -1), [(0.0, -0.002), (0.0045, 0.0), (0.0068, 0.004), (0.0085, 0.011), (0.0062, 0.018),
                                (0.0036, 0.022), (0.0058, 0.027), (0.0064, 0.032), (0.0032, 0.038), (0.0, 0.041)],
          14, "Gilt")

# cabriole legs: (height, outward offset, half width); rounded-square section with a corner to the outside
LEG = [(0.040, 0.000, 0.011), (0.055, -0.002, 0.018), (0.066, -0.006, 0.0145), (0.082, -0.008, 0.0135),
       (0.105, -0.004, 0.016), (0.130, 0.006, 0.0205), (0.155, 0.015, 0.025), (0.178, 0.018, 0.0275),
       (0.198, 0.010, 0.0265), (0.215, 0.003, 0.0255), (0.262, 0.000, 0.025), (0.316, 0.000, 0.025)]
SEG = 16
RB = 0.028                   # ball radius
for t in LEG_T:
    n = N(t); sd = Vector((-n.y, n.x, 0.0))
    base = P(t) + n * (-0.088)
    vs, fs = [], []
    for (h, o, w) in LEG:
        for j in range(SEG):
            ph = 2 * math.pi * j / SEG
            al = ph - math.pi / 4
            r = w / (abs(math.cos(al)) ** 2.3 + abs(math.sin(al)) ** 2.3) ** (1 / 2.3)
            vs.append(base + n * (o + r * math.cos(ph)) + sd * (r * math.sin(ph)) + Z * h)
    for k in range(len(LEG) - 1):
        for j in range(SEG):
            j2 = (j + 1) % SEG
            fs.append((k * SEG + j, k * SEG + j2, (k + 1) * SEG + j2, (k + 1) * SEG + j))
    T.add(vs, fs, "LacquerBlack")
    # knee mount: a gilt shell on the outer corner, and a bud above it
    kc = base + n * (0.018 + 0.0275 * 1.05 - 0.0015) + Z * 0.180
    ellipsoid(T, kc, n, sd, Z, 0.0045, 0.012, 0.021, "Gilt", 14, 9)
    ellipsoid(T, kc + Z * 0.024 - n * 0.004, n, sd, Z, 0.0045, 0.0045, 0.0045, "Gilt", 10, 6)
    # ball and claw: four gilt claws over a mother-of-pearl ball
    bc = base + n * 0.004 + Z * RB
    ellipsoid(T, bc, n, sd, Z, RB, RB, RB, "Pearl", 20, 12)
    for psi in (-55.0, 0.0, 55.0, 180.0):
        pr = math.radians(psi)
        dirh = n * math.cos(pr) + sd * math.sin(pr)
        pts = [base + n * (-0.004) + dirh * 0.006 + Z * 0.072, base + dirh * 0.013 + Z * 0.060]
        R = RB + 0.0035
        for el in (55, 40, 24, 8, -8, -24, -38, -50):
            e = math.radians(el)
            pts.append(bc + dirh * (R * math.cos(e)) + Z * (R * math.sin(e)))
        e = math.radians(-62)
        p = bc + dirh * ((R - 0.004) * math.cos(e)) + Z * ((R - 0.004) * math.sin(e))
        p.z = max(p.z, 0.003); pts.append(p)
        nn = len(pts)
        rad = []
        for i in range(nn):
            f = i / (nn - 1)
            r = 0.0080 - 0.0036 * f
            for kn in (0.38, 0.66):
                r += 0.0016 * math.exp(-((f - kn) / 0.05) ** 2)
            rad.append(r)
        tube(T, pts, rad, 8, "Gilt", tip=True)

# ------------------------------------------------------------------ lace runner
RUN = Mesh(["Lace"])
RW, RS, RR = 0.26, 1.43, 0.014          # half width, half length (cloth), wrap radius
ZR = TOP + 0.0016
NA, NB = 52, 300
grid = []
uvs_pt = []
for ia in range(NA + 1):
    a = -1 + 2 * ia / NA
    row, urow = [], []
    for ib in range(NB + 1):
        b = -1 + 2 * ib / NB
        v0 = a * RW
        s_end = RS + 0.018 * abs(math.sin(math.pi * v0 / 0.065)) ** 0.6
        s = b * s_end
        v = a * (RW + 0.010 * abs(math.sin(math.pi * s / 0.07)) ** 0.6)
        xe = A * math.sqrt(max(0.0, 1 - (v / B) ** 2))
        xf = xe - 0.010
        sa = abs(s)
        if sa <= xf:
            x, z = sa, ZR
        elif sa <= xf + RR * math.pi / 2:
            ang = (sa - xf) / RR
            x, z = xf + RR * math.sin(ang), ZR - RR * (1 - math.cos(ang))
        else:
            h = sa - (xf + RR * math.pi / 2)
            fold = 0.006 * math.sin(2 * math.pi * v / 0.11) * min(1.0, h / 0.08)
            x, z = xf + RR + 0.004 * min(1.0, h / 0.15) + fold, ZR - RR - h
        row.append(Vector((math.copysign(x, s), v, z)))
        urow.append((v * 10.0, s * 10.0))          # decimetres: MotifFreq 25 gives a 2.5 cm lace cell
    grid.append(row); uvs_pt.append(urow)
vs = [p for row in grid for p in row]
fs, fuv = [], []
W1 = NB + 1
for ia in range(NA):
    for ib in range(NB):
        q = (ia * W1 + ib, ia * W1 + ib + 1, (ia + 1) * W1 + ib + 1, (ia + 1) * W1 + ib)
        fs.append(q)
        fuv.append([uvs_pt[ia][ib], uvs_pt[ia][ib + 1], uvs_pt[ia + 1][ib + 1], uvs_pt[ia + 1][ib]])
RUN.add(vs, fs, "Lace", fuv)

# ------------------------------------------------------------------ floor cushion (Ottoman minder, tufted, piped, tasselled)
CU = Mesh(["Velvet", "Cord", "Tassel"])
CW, CH = 0.32, 0.065                    # half size, half height before flattening
E1, E2 = 0.35, 0.18


def spow(c, e):
    return math.copysign(abs(c) ** e, c)


def cushion_pt(eta, om):
    x = CW * spow(math.cos(eta), E1) * spow(math.cos(om), E2)
    y = CW * spow(math.cos(eta), E1) * spow(math.sin(om), E2)
    z = CH * spow(math.sin(eta), E1)
    if z > 0:
        rho = max(abs(x), abs(y)) / CW
        z += 0.016 * (1 - rho * rho) - 0.016 * math.exp(-(x * x + y * y) / 0.0012)
    else:
        z = max(z, -0.85 * CH)
    return Vector((x, y, z + 0.85 * CH))


NU, NV = 64, 24
vs = [cushion_pt(-math.pi / 2, 0.0)]
for iv in range(1, NV):
    eta = -math.pi / 2 + math.pi * iv / NV
    for iu in range(NU):
        vs.append(cushion_pt(eta, -math.pi + 2 * math.pi * iu / NU))
vs.append(cushion_pt(math.pi / 2, 0.0))
fs = []
topi = len(vs) - 1
for iu in range(NU):
    fs.append((0, 1 + (iu + 1) % NU, 1 + iu))
for iv in range(NV - 2):
    a, b = 1 + iv * NU, 1 + (iv + 1) * NU
    for iu in range(NU):
        u2 = (iu + 1) % NU
        fs.append((a + iu, a + u2, b + u2, b + iu))
last = 1 + (NV - 2) * NU
for iu in range(NU):
    fs.append((last + iu, last + (iu + 1) % NU, topi))
CU.add(vs, fs, "Velvet")
seam = [cushion_pt(0.0, -math.pi + 2 * math.pi * i / 128) for i in range(128)]
seam = [p + Vector((p.x, p.y, 0)).normalized() * 0.002 for p in seam]
tube(CU, seam, 0.0055, 8, "Cord", closed=True, up_frame=True)
btn = cushion_pt(math.pi / 2, 0.0)
ellipsoid(CU, btn + Vector((0, 0, 0.004)), Vector((1, 0, 0)), Vector((0, 1, 0)), Z, 0.011, 0.011, 0.006, "Cord", 12, 7)
for om in (45.0, 135.0, -135.0, -45.0):
    o = math.radians(om)
    cp = cushion_pt(0.0, o)
    dxy = Vector((cp.x, cp.y, 0.0)).normalized()
    cap = cp + dxy * 0.010
    ellipsoid(CU, cap, Vector((1, 0, 0)), Vector((0, 1, 0)), Z, 0.0095, 0.0095, 0.0095, "Cord", 10, 6)
    ax = (dxy * 0.8 - Z * 0.6).normalized()
    lathe(CU, cap, ax, [(0.0, 0.006), (0.0045, 0.008), (0.0058, 0.016)], 10, "Cord")
    lathe(CU, cap, ax, [(0.0045, 0.016), (0.0075, 0.026), (0.0105, 0.042), (0.0125, 0.058), (0.0, 0.0605)], 12, "Tassel")

# ------------------------------------------------------------------ build, preview, export
bpy.ops.wm.read_factory_settings(use_empty=True)


def build(mesh, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.V, [], mesh.F)
    me.update(calc_edges=True)
    for nm in mesh.mats:
        me.materials.append(bpy.data.materials.get(nm) or bpy.data.materials.new(nm))
    me.polygons.foreach_set("material_index", mesh.M)
    uvl = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        given = mesh.UV[p.index]
        if given is not None:
            for li, uv in zip(p.loop_indices, given):
                uvl.data[li].uv = uv
        else:
            nr = p.normal; ax = max(range(3), key=lambda k: abs(nr[k]))
            for li, vi in zip(p.loop_indices, p.vertices):
                co = me.vertices[vi].co
                uvl.data[li].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
    bm = bmesh.new(); bm.from_mesh(me)
    lim = math.radians(38)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        lf = e.link_faces
        e.smooth = not (len(lf) != 2 or lf[0].normal.angle(lf[1].normal, 0.0) > lim or lf[0].material_index != lf[1].material_index)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


ot = build(T, "SM_OrientalTable")
rn = build(RUN, "SM_OrientalTable_Runner")
cu = build(CU, "SM_FloorCushion")

# seven seats: head seat at the west end facing the fireplace (east), three down each long side; east end open
SEATS = []
AO, BO = A + 0.38, B + 0.38
SEATS.append(dict(x=-AO, y=0.0, yaw=0.0, head=True))
for sy in (1, -1):
    for x in (-0.72, 0.0, 0.72):
        y = sy * BO * math.sqrt(max(0.0, 1 - (x / AO) ** 2))
        nrm = Vector((x / AO ** 2, y / BO ** 2, 0)).normalized()
        SEATS.append(dict(x=x, y=y, yaw=math.degrees(math.atan2(nrm.y, nrm.x)), head=False))

if PREVIEW:
    scn = bpy.context.scene
    col = {"Lacquer": ((0.11, 0.012, 0.012, 1), 0.0, 0.18), "LacquerBlack": ((0.012, 0.008, 0.008, 1), 0.0, 0.3),
           "Pearl": ((0.75, 0.74, 0.70, 1), 0.0, 0.2), "Gilt": ((0.62, 0.45, 0.18, 1), 1.0, 0.35),
           "Lace": ((0.62, 0.58, 0.50, 1), 0.0, 0.7), "Velvet": ((0.09, 0.006, 0.012, 1), 0.0, 0.9),
           "Cord": ((0.62, 0.45, 0.18, 1), 1.0, 0.4), "Tassel": ((0.45, 0.30, 0.10, 1), 0.0, 0.5)}
    for m in bpy.data.materials:
        if m.name in col:
            m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF")
            c, met, rough = col[m.name]
            b.inputs["Base Color"].default_value = c; b.inputs["Metallic"].default_value = met
            b.inputs["Roughness"].default_value = rough
    for st in SEATS:
        o = bpy.data.objects.new("Seat", cu.data); scn.collection.objects.link(o)
        o.location = (st["x"], st["y"], 0.0); o.rotation_euler = (0, 0, math.radians(st["yaw"]))
    fl = bpy.data.objects.new("Floor", bpy.data.meshes.new("Floor")); scn.collection.objects.link(fl)
    fl.data.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new("FloorM"); fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.035, 0.025, 1)
    fl.data.materials.append(fm)
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.03, 0.035, 1); scn.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scn.collection.objects.link(sun)
    sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    ar = bpy.data.objects.new("Area", bpy.data.lights.new("Area", "AREA")); scn.collection.objects.link(ar)
    ar.data.energy = 300; ar.data.size = 2.0; ar.location = (-1.0, -2.5, 2.5)
    ar.rotation_euler = (Vector((0, 0, 0.3)) - ar.location).to_track_quat("-Z", "Y").to_euler()
    scn.render.engine = "CYCLES"; scn.cycles.samples = 24; scn.cycles.device = "CPU"
    scn.render.resolution_x = 1100; scn.render.resolution_y = 620
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam); scn.camera = cam
    for nm, loc, aim, lens in (("wide", (2.9, -2.6, 1.25), (0.0, 0.0, 0.25), 30),
                               ("leg", (0.55, -1.25, 0.22), (0.0, -0.66, 0.16), 50)):
        cam.data.lens = lens; cam.location = loc
        cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scn.render.filepath = PREVIEW + "_" + nm + ".png"
        bpy.ops.render.render(write_still=True)

for ob, fn in ((ot, "OrientalTable.fbx"), (rn, "TableRunner.fbx"), (cu, "FloorCushion.fbx")):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, fn), use_selection=True, object_types={"MESH"},
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE",
                             use_mesh_modifiers=True)
info = {"top_m": TOP, "size_m": [2 * A, 2 * B], "perimeter_m": round(PERIM, 3),
        "seats_ue": [dict(x_cm=round(s["x"] * 100, 1), y_cm=round(-s["y"] * 100, 1), yaw=round(-s["yaw"], 2), head=s["head"])
                     for s in SEATS],
        "faces": {"table": len(T.F), "runner": len(RUN.F), "cushion": len(CU.F)}}
json.dump(info, open(os.path.join(OUT, "OrientalTable.json"), "w"), indent=1)
print("ORIENTAL_TABLE_OK", json.dumps(info["faces"]), "dims", [round(d, 3) for d in ot.dimensions],
      [round(d, 3) for d in rn.dimensions], [round(d, 3) for d in cu.dimensions])
