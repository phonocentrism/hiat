# Hiat painting portal: paints the four depth layers of the chamber's painting, plus a canvas surface texture.
# The painting shows the world outside the chamber at night: a moon over misty hills, Hiat House far off on a ridge,
# and a lone bare tree with crows (the game's tree and crows). M_Hiat_PaintingPortal stacks the layers at different
# depths behind the canvas, so the picture opens up like a window as the player moves (parallax).
#
# Layers (texture space; each layer is shown zoomed in by ZOOM around its centre, so its margins hold extra content
# that parallax can reveal):
#   L0 sky      RGB   wrap X  (deepest)
#   L1 hills    RGBA  wrap X
#   L2 tree     RGBA  clamp
#   L3 fore     RGBA  clamp   (grass and the painted vignette, nearly on the canvas)
#   Surface     RGB   R = canvas weave + craquelure (tiled x6), G = varnish grime (untiled), B = unused
# Positions are given in canvas coordinates (0..1 over the visible canvas, y down) and mapped into each layer.
# Run: python3 make_painting_layers.py <out_dir>
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
W, H = 2400, 2048            # painted at the canvas aspect (300 x 256 cm), squashed to 2048 x 2048 on save
TEX = 2048
ZOOM = {"L0": 0.62, "L1": 0.75, "L2": 0.86, "L3": 0.97}
MOON_C = (0.70, 0.21)        # canvas position of the moon
MOON_R = 0.052               # radius as a fraction of canvas height


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


def sstep(a, b, x):
    return smooth(np.clip((x - a) / (b - a), 0.0, 1.0))


def value_noise(h, w, gy, gx, rng, periodic_x=False):
    grid = rng.random((gy + 2, gx + 2)).astype(np.float32)
    if periodic_x:
        grid[:, gx:] = grid[:, :2]
    ys = np.linspace(0, gy, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, gx, w, endpoint=False, dtype=np.float32)
    y0 = ys.astype(np.int32); x0 = xs.astype(np.int32)
    fy = smooth(ys - y0)[:, None]; fx = smooth(xs - x0)[None, :]
    g00 = grid[y0[:, None], x0[None, :]]; g01 = grid[y0[:, None], x0[None, :] + 1]
    g10 = grid[y0[:, None] + 1, x0[None, :]]; g11 = grid[y0[:, None] + 1, x0[None, :] + 1]
    return (g00 * (1 - fx) + g01 * fx) * (1 - fy) + (g10 * (1 - fx) + g11 * fx) * fy


def fbm(h, w, base_y, base_x, octaves, seed, periodic_x=False, gain=0.5):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        out += value_noise(h, w, base_y * 2 ** o, base_x * 2 ** o, rng, periodic_x) * amp
        tot += amp; amp *= gain
    return out / tot


def fbm1d(n, base, octaves, seed, periodic=True):
    return fbm(1, n, 1, base, octaves, seed, periodic)[0]


def canvas_grid(layer):
    """Canvas coordinates (cx, cy) of every texel of a layer (arrays of shape H x W)."""
    z = ZOOM[layer]
    tx = (np.arange(W, dtype=np.float32) + 0.5) / W
    ty = (np.arange(H, dtype=np.float32) + 0.5) / H
    cx = (tx - 0.5) / z + 0.5; cy = (ty - 0.5) / z + 0.5
    return np.broadcast_to(cx[None, :], (H, W)), np.broadcast_to(cy[:, None], (H, W))


def to_tex(layer, cx, cy, ss=1):
    z = ZOOM[layer]
    return ((cx - 0.5) * z + 0.5) * W * ss, ((cy - 0.5) * z + 0.5) * H * ss


def lerp_colors(t, stops):
    """t array, stops [(t, (r, g, b)), ...] ascending -> H x W x 3 float."""
    ts = np.array([s[0] for s in stops], np.float32)
    cs = np.array([s[1] for s in stops], np.float32)
    out = np.empty(t.shape + (3,), np.float32)
    for k in range(3):
        out[..., k] = np.interp(t, ts, cs[:, k])
    return out


def save(name, arr, mode):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(a, mode).resize((TEX, TEX), Image.LANCZOS)
    im.save(os.path.join(OUT, name))
    return im


# ------------------------------------------------------------------ L0 sky
def make_sky():
    cx, cy = canvas_grid("L0")
    col = lerp_colors(cy, [(-0.60, (8, 11, 14)), (-0.10, (14, 20, 24)), (0.20, (30, 42, 47)), (0.42, (62, 74, 76)),
                           (0.58, (112, 118, 110)), (0.70, (128, 130, 120)), (1.60, (104, 106, 98))])
    # moon
    mx, my = MOON_C
    dx = (cx - mx) * (W / H); dy = cy - my
    d = np.sqrt(dx * dx + dy * dy) / MOON_R          # 1 at the limb
    glow = np.exp(-np.maximum(d - 1.0, 0.0) / 2.2) * 0.55 + np.exp(-np.maximum(d - 1.0, 0.0) / 9.0) * 0.18
    col += glow[..., None] * np.array([96, 100, 94], np.float32)
    mare = fbm(H, W, 24, 28, 4, 11)
    disc = sstep(1.0, 0.985, d)
    limb = np.sqrt(np.clip(1.0 - d * d, 0.0, 1.0))
    moon = np.array([242, 238, 220], np.float32)[None, None, :] * (0.72 + 0.28 * limb)[..., None] \
        * (1.0 - 0.22 * sstep(0.5, 0.75, mare))[..., None]
    col = col * (1 - disc[..., None]) + moon * disc[..., None]
    # clouds, wrap X, lit at the rims nearest the moon
    n = fbm(H, W, 12, 3, 6, 21, periodic_x=True)                    # wide, flat cloud banks
    band = sstep(-0.10, 0.05, cy) * (1.0 - sstep(0.46, 0.60, cy))
    dens = sstep(0.56, 0.74, n) * band
    n2 = fbm(H, W, 26, 4, 5, 22, periodic_x=True)                   # thin wisps
    dens = np.clip(dens + 0.45 * sstep(0.60, 0.80, n2) * band, 0.0, 1.0)
    dens *= sstep(1.3, 2.6, d)                                       # keep the moon clear
    shift = np.roll(np.roll(n, -6, axis=0), 8, axis=1)      # toward upper right (the moon)
    rim = np.clip((n - shift) * 9.0, 0.0, 1.0) * np.exp(-np.maximum(d - 1.0, 0.0) / 6.0)
    ccol = np.array([20, 26, 30], np.float32)[None, None, :] * (1 - rim[..., None]) + \
        np.array([190, 190, 176], np.float32)[None, None, :] * rim[..., None]
    col = col * (1 - 0.92 * dens[..., None]) + ccol * 0.92 * dens[..., None]
    # painterly brush texture
    strokes = fbm(H, W, 90, 14, 3, 31, periodic_x=True)
    col *= (0.93 + 0.10 * strokes)[..., None]
    return save("T_Painting_L0_Sky.png", col, "RGB")


# ------------------------------------------------------------------ house silhouette for the far ridge
def draw_house(dr, x0, base, s, color, lit):
    """Hiat House in miniature: x0 = left edge px, base = ground y px, s = px per metre (rough massing)."""
    def r(x, y, w, h):
        dr.rectangle([x0 + x * s, base - (y + h) * s, x0 + (x + w) * s, base - y * s], fill=color)
    def gable(x, y, w, h):
        dr.polygon([(x0 + x * s, base - y * s), (x0 + (x + w) * s, base - y * s), (x0 + (x + w / 2) * s, base - (y + h) * s)], fill=color)
    r(0, 0, 70, 10); gable(0, 10, 70, 6)                  # main block and roof
    r(-14, 0, 15, 12); gable(-14, 12, 15, 7)             # west wing (the chamber, taller)
    r(62, 0, 16, 7); gable(62, 7, 16, 4)                 # service wing
    r(30, 0, 7, 22); dr.polygon([(x0 + 29.5 * s, base - 22 * s), (x0 + 37.5 * s, base - 22 * s), (x0 + 33.5 * s, base - 30 * s)], fill=color)
    for cxm in (8, 22, 48, 58):                          # chimneys
        r(cxm, 13, 1.6, 5)
    for (wx, wy) in lit:                                 # a few lit windows
        dr.rectangle([x0 + wx * s, base - (wy + 1.6) * s, x0 + (wx + 0.9) * s, base - wy * s], fill=(196, 150, 86, 255))


# ------------------------------------------------------------------ L1 hills
def make_hills():
    cx, cy = canvas_grid("L1")
    rgba = np.zeros((H, W, 4), np.float32)
    xs = np.arange(W)
    far = 0.585 + 0.040 * (fbm1d(W, 5, 5, 41) - 0.5) * 2 + 0.012 * np.sin(xs / W * 2 * math.pi * 2 + 1.3)
    near = 0.655 + 0.050 * (fbm1d(W, 4, 5, 42) - 0.5) * 2 + 0.015 * np.sin(xs / W * 2 * math.pi * 3 + 0.4)
    farf = ((far[None, :] - 0.5) * ZOOM["L1"] + 0.5) * H
    nearf = ((near[None, :] - 0.5) * ZOOM["L1"] + 0.5) * H
    yy = np.arange(H, dtype=np.float32)[:, None]
    a_far = np.clip(yy - farf + 0.5, 0, 1)
    a_near = np.clip(yy - nearf + 0.5, 0, 1)
    cfar = lerp_colors(cy, [(0.55, (58, 66, 67)), (0.70, (44, 52, 54)), (1.3, (36, 43, 45))])
    mist = np.exp(-np.maximum(yy - nearf, 0) / 26.0)                  # mist on the near ridge's crest
    cnear = lerp_colors(cy, [(0.60, (36, 43, 46)), (0.80, (22, 27, 30)), (1.3, (14, 18, 20))])
    cnear = cnear * (1 - 0.55 * mist[..., None]) + np.array([70, 78, 77], np.float32) * 0.55 * mist[..., None]
    rgba[..., :3] = cfar * a_far[..., None]
    rgba[..., 3] = a_far
    rgba[..., :3] = rgba[..., :3] * (1 - a_near[..., None]) + cnear * a_near[..., None]
    rgba[..., 3] = np.maximum(rgba[..., 3], a_near)
    tex = rgba.copy()
    # Hiat House on the far ridge, right of centre
    ss = 2
    over = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); dr = ImageDraw.Draw(over)
    hx, _ = to_tex("L1", 0.80, 0.0, ss)
    col_i = int(hx / ss)
    base = float(farf[0, min(max(col_i + 40, 0), W - 1)]) * ss + 6 * ss
    draw_house(dr, hx, base, 1.8 * ss, (34, 40, 42, 255), [(-10, 7.5), (2, 3), (34, 15), (52, 3)])
    # bare trees on the near ridge
    rng = np.random.default_rng(43)
    for tcx in (0.08, 0.15, 0.57, 0.63, 0.95, 1.12, -0.12):
        tx, _ = to_tex("L1", tcx, 0.0, ss)
        ci = int(np.clip(tx / ss, 0, W - 1))
        draw_tree(dr, tx, float(nearf[0, ci]) * ss + 3 * ss, 26 * ss * rng.uniform(0.7, 1.2), 2.2 * ss, int(rng.integers(1000)),
                  (24, 30, 33, 255), None, depth=6)
    over = over.resize((W, H), Image.LANCZOS)
    o = np.asarray(over).astype(np.float32)
    oa = o[..., 3:4] / 255.0
    tex[..., :3] = tex[..., :3] * (1 - oa) + o[..., :3] * oa
    tex[..., 3] = np.maximum(tex[..., 3], o[..., 3] / 255.0)
    tex[..., 3] *= 255.0
    return save("T_Painting_L1_Hills.png", tex, "RGBA")


# ------------------------------------------------------------------ trees
def draw_tree(dr, x, y, length, width, seed, color, rim, depth=10, lean=-0.10, perches=None):
    """Recursive gnarled bare tree drawn as tapered quads. Angles: 0 = straight up, + = to the right."""
    rng = np.random.default_rng(seed)
    rim_dx, rim_dy = (1.4, -0.8) if rim else (0, 0)

    rims, fills, joints = [], [], []

    def seg(x0, y0, x1, y1, w0, w1):
        ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang), math.cos(ang)
        poly = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
                (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
        if rim:
            k = max(w0 * 0.08, 0.6)
            rims.append([(px + rim_dx * k, py + rim_dy * k) for px, py in poly])
        fills.append(poly)
        joints.append((x0, y0, w0 / 2))

    def branch(x, y, ang, L, w, lvl):
        steps = max(3, int(L / max(w, 2.0) / 1.2)); steps = min(steps, 14)
        sl = L / steps
        for i in range(steps):
            ang += rng.normal(0, 0.07 + 0.022 * lvl) + lean * 0.05
            w1 = w * (1.0 - 0.22 / steps)
            x1 = x + math.sin(ang) * sl; y1 = y - math.cos(ang) * sl
            seg(x, y, x1, y1, w, w1)
            x, y, w = x1, y1, w1
        if perches is not None and 2.0 < w < 9.0 and 0.9 < abs(ang) < 2.2:
            perches.append((x, y, ang, w))
        if lvl >= depth or w < 0.7:
            return
        n = 3 if lvl == 0 else (2 if rng.random() < 0.65 else 3)
        spread = rng.uniform(0.75, 1.05) if lvl == 0 else rng.uniform(0.40, 0.80)
        for k in range(n):
            t = (k / (n - 1) - 0.5) * 2 if n > 1 else 0
            a2 = ang + t * spread + rng.normal(0, 0.12)
            a2 += (0.0 - a2) * 0.10 if lvl < 2 else 0.0          # the first forks keep reaching up
            branch(x, y, a2, L * rng.uniform(0.62, 0.80), w * rng.uniform(0.58, 0.72), lvl + 1)

    branch(x, y, lean, length, width, 0)
    for poly in rims:
        dr.polygon(poly, fill=rim)
    for poly in fills:
        dr.polygon(poly, fill=color)
    for (jx, jy, r0) in joints:
        dr.ellipse([jx - r0, jy - r0, jx + r0, jy + r0], fill=color)


def crow_perched(dr, x, y, s, color, facing):
    """A sitting crow, feet at (x, y), s = body length px."""
    f = facing
    dr.ellipse([x - 0.55 * s, y - 0.62 * s, x + 0.45 * s, y - 0.12 * s], fill=color)                     # body
    dr.ellipse([x + f * 0.28 * s - 0.2 * s, y - 0.86 * s, x + f * 0.28 * s + 0.2 * s, y - 0.46 * s], fill=color)  # head
    dr.polygon([(x + f * 0.44 * s, y - 0.72 * s), (x + f * 0.72 * s, y - 0.64 * s), (x + f * 0.44 * s, y - 0.58 * s)], fill=color)  # beak
    dr.polygon([(x - f * 0.40 * s, y - 0.40 * s), (x - f * 0.95 * s, y - 0.05 * s), (x - f * 0.80 * s, y + 0.05 * s), (x - f * 0.30 * s, y - 0.25 * s)], fill=color)  # tail
    dr.line([(x - 0.05 * s, y - 0.15 * s), (x - 0.08 * s, y + 0.02 * s)], fill=color, width=max(1, int(s * 0.05)))
    dr.line([(x + 0.10 * s, y - 0.15 * s), (x + 0.12 * s, y + 0.02 * s)], fill=color, width=max(1, int(s * 0.05)))


def crow_flying(dr, x, y, s, color, phase):
    """A crow in flight, seen from below as the classic flattened M; s = wingspan px, phase 0..1 = wing beat."""
    lift = (0.30 - 0.55 * phase) * s                     # elbow height: + = wings up
    for side in (-1, 1):
        elbow = (x + side * 0.24 * s, y - lift)
        tip = (x + side * 0.50 * s, y - lift * 0.35 + 0.10 * s)
        dr.polygon([(x - side * 0.02 * s, y - 0.05 * s), elbow, tip, (elbow[0] + side * 0.02 * s, elbow[1] + 0.07 * s),
                    (x + side * 0.04 * s, y + 0.06 * s)], fill=color)
        for f in range(3):                               # splayed primaries at the tip
            fx = tip[0] - side * (0.02 + 0.035 * f) * s; fy = tip[1] - 0.01 * s * f
            dr.line([(fx - side * 0.04 * s, fy - 0.03 * s), (fx + side * 0.03 * s, fy + 0.05 * s)], fill=color,
                    width=max(1, int(0.018 * s)))
    dr.ellipse([x - 0.06 * s, y - 0.07 * s, x + 0.06 * s, y + 0.09 * s], fill=color)          # body
    dr.ellipse([x - 0.035 * s, y - 0.13 * s, x + 0.035 * s, y - 0.05 * s], fill=color)       # head
    dr.polygon([(x - 0.05 * s, y + 0.07 * s), (x + 0.05 * s, y + 0.07 * s), (x + 0.07 * s, y + 0.19 * s),
                (x - 0.07 * s, y + 0.19 * s)], fill=color)                                   # fanned tail


# ------------------------------------------------------------------ L2 tree, mound and crows
def make_tree():
    ss = 2
    img = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    # ground: a mound under the tree, sloping off to both sides
    pts = []
    for i in range(0, W * ss + 1, 4):
        tx = i / (W * ss)
        cxv = (tx - 0.5) / ZOOM["L2"] + 0.5
        g = 0.845 - 0.075 * math.exp(-((cxv - 0.36) / 0.21) ** 2) + 0.006 * math.sin(cxv * 23.0)
        pts.append((i, ((g - 0.5) * ZOOM["L2"] + 0.5) * H * ss))
    dr.polygon(pts + [(W * ss, H * ss), (0, H * ss)], fill=(13, 16, 18, 255))
    dr.line(pts, fill=(36, 42, 43, 255), width=2 * ss)                       # moonlit crest
    # the tree
    bx, by = to_tex("L2", 0.36, 0.0, ss)
    gy = 0.845 - 0.075 + 0.006 * math.sin(0.36 * 23.0)
    by = ((gy - 0.5) * ZOOM["L2"] + 0.5) * H * ss + 10 * ss
    perches = []
    trunk_len = 0.21 * H * ZOOM["L2"] * ss
    draw_tree(dr, bx, by, trunk_len, 0.034 * H * ZOOM["L2"] * ss, 7, (7, 9, 11, 255), (52, 58, 58, 255),
              depth=9, lean=-0.05, perches=perches)
    # roots flaring into the mound
    tw = 0.034 * H * ZOOM["L2"] * ss                                  # the trunk flares into the mound
    dr.polygon([(bx - 2.6 * tw, by + 0.25 * tw), (bx - 1.1 * tw, by - 0.35 * tw), (bx - 0.5 * tw, by - 1.6 * tw),
                (bx + 0.5 * tw, by - 1.6 * tw), (bx + 1.0 * tw, by - 0.30 * tw), (bx + 2.9 * tw, by + 0.30 * tw)], fill=(7, 9, 11, 255))
    # perched crows on branches that run roughly sideways
    rng = np.random.default_rng(5)
    rng.shuffle(perches)
    chosen = []
    for (px, py, ang, w) in perches:
        if all((px - qx) ** 2 + (py - qy) ** 2 > (70 * ss) ** 2 for qx, qy in chosen):
            chosen.append((px, py))
        if len(chosen) >= 7:
            break
    for (px, py) in chosen:
        crow_perched(dr, px, py + 1 * ss, 26 * ss * rng.uniform(0.85, 1.15), (5, 6, 8, 255), 1 if rng.random() < 0.5 else -1)
    # crows in flight toward the moon
    for (fx, fy, s, ph) in ((0.57, 0.34, 64, 0.2), (0.63, 0.27, 48, 0.85), (0.80, 0.37, 40, 0.5), (0.76, 0.29, 30, 0.1), (0.52, 0.23, 34, 0.65)):
        x, y = to_tex("L2", fx, fy, ss)
        crow_flying(dr, x, y, s * ss, (6, 7, 9, 255), ph)
    img = img.resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    return save("T_Painting_L2_Tree.png", a, "RGBA"), len(chosen)


# ------------------------------------------------------------------ L3 foreground grass and painted vignette
def make_fore():
    ss = 2
    img = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(9)
    for i in range(900):
        cxv = rng.uniform(-0.05, 1.05)
        edge = min(abs(cxv - 0.0), abs(cxv - 1.0))
        if rng.random() < edge * 2.2:
            continue                                                      # denser toward the corners
        base = rng.uniform(0.95, 1.06); hgt = rng.uniform(0.02, 0.10) * (1.4 - edge)
        x0, y0 = to_tex("L3", cxv, base, ss)
        bend = rng.normal(0, 0.35)
        x1, y1 = to_tex("L3", cxv + bend * hgt * 0.5, base - hgt, ss)
        w = rng.uniform(1.5, 4.0) * ss
        dr.polygon([(x0 - w, y0), (x0 + w, y0), (x1, y1)], fill=(4, 5, 6, 255))
    img = img.resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    cx, cy = canvas_grid("L3")
    r = np.sqrt(((cx - 0.5) / 0.56) ** 2 + ((cy - 0.48) / 0.60) ** 2)
    vig = sstep(0.70, 1.10, r) * 0.88
    va = vig * 255.0
    vcol = np.array([9, 8, 7], np.float32)
    out = np.zeros((H, W, 4), np.float32)
    aa = a[..., 3:4] / 255.0
    out[..., :3] = vcol * (1 - aa) + a[..., :3] * aa
    out[..., 3] = np.maximum(va, a[..., 3])
    return save("T_Painting_L3_Fore.png", out, "RGBA")


# ------------------------------------------------------------------ canvas surface
def make_surface():
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    weave = 0.5 + 0.25 * np.sin(2 * math.pi * xx / 4.0) * np.sign(np.sin(2 * math.pi * yy / 8.0)) \
        + 0.25 * np.sin(2 * math.pi * yy / 4.0) * np.sign(np.sin(2 * math.pi * xx / 8.0 + 1.0))
    # craquelure: tileable Voronoi edges (distance F2 - F1) on a jittered grid
    cells = 26; cs = n / cells
    rng = np.random.default_rng(77)
    jit = rng.random((cells, cells, 2)).astype(np.float32)
    f1 = np.full((n, n), 1e9, np.float32); f2 = np.full((n, n), 1e9, np.float32)
    ci = (xx // cs).astype(np.int32); cj = (yy // cs).astype(np.int32)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ii = ci + di; jj = cj + dj
            px = (ii + jit[jj % cells, ii % cells, 0]) * cs; py = (jj + jit[jj % cells, ii % cells, 1]) * cs
            d = np.hypot(xx - px, yy - py)
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d)); f1 = np.where(m, d, f1)
    crack = 1.0 - sstep(0.0, 1.6, f2 - f1)
    patch = sstep(0.45, 0.7, fbm(n, n, 4, 4, 4, 78, periodic_x=True))
    R = (0.80 + 0.12 * weave) * (1.0 - 0.45 * crack * patch)
    G = 0.80 + 0.20 * fbm(n, n, 3, 3, 5, 79)
    B = np.zeros_like(R)
    rgb = np.stack([R, G, B], -1) * 255.0
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "T_Painting_Surface.png"))


def preview(views):
    """Composite the layers as the material does, for a few view tangents (vx, vy), into one strip."""
    L = {k: np.asarray(Image.open(os.path.join(OUT, f)).convert("RGBA")).astype(np.float32) / 255.0
         for k, f in (("L0", "T_Painting_L0_Sky.png"), ("L1", "T_Painting_L1_Hills.png"), ("L2", "T_Painting_L2_Tree.png"), ("L3", "T_Painting_L3_Fore.png"))}
    depth = {"L0": 220.0, "L1": 110.0, "L2": 45.0, "L3": 6.0}
    wrap = {"L0": True, "L1": True, "L2": False, "L3": False}
    pw, ph = 600, 512
    u = (np.arange(pw) + 0.5) / pw; v = (np.arange(ph) + 0.5) / ph
    U, V = np.meshgrid(u, v)
    tiles = []
    for vx, vy in views:
        col = np.zeros((ph, pw, 3), np.float32)
        for k in ("L0", "L1", "L2", "L3"):
            z = ZOOM[k]
            uu = (U - 0.5) * z + 0.5 - vx * depth[k] / 300.0
            vv = (V - 0.5) * z + 0.5 - vy * depth[k] / 256.0
            uu = np.mod(uu, 1.0) if wrap[k] else np.clip(uu, 0, 0.9999)
            vv = np.clip(vv, 0, 0.9999)
            s = L[k][(vv * TEX).astype(int), (uu * TEX).astype(int)]
            if k == "L0":
                col = s[..., :3]
            else:
                col = col * (1 - s[..., 3:4]) + s[..., :3] * s[..., 3:4]
        tiles.append(col)
    strip = np.concatenate(tiles, axis=1)
    Image.fromarray(np.clip(strip * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "preview_parallax.jpg"), quality=90)


if __name__ == "__main__":
    make_sky(); make_hills(); _, ncrows = make_tree(); make_fore(); make_surface()
    preview([(0.0, 0.0), (-0.6, 0.0), (0.6, 0.15)])
    print("PAINTING_LAYERS_OK", OUT, "perched crows:", ncrows)
