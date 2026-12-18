# Hiat noir bed: tileable source textures, generated with numpy (no Blender needed). Re-runnable, seeded.
#   python SourceArt/Bed/textures/make_bed_textures.py   -> PNGs next to this file
# T_Bed_WoodGrain  2048 RGB masks, grain runs along V: R ring figure (1 earlywood .. 0 latewood),
#                  G open pores/fine streaks, B broad mottling. The material tints them per wood.
# T_Bed_Tulle      1024 grey thread coverage of a hexagonal bobbinet net, 14 x 16 cells per tile.
# T_Bed_Lace       1024 grey coverage: the same net ground with cloth-work rosettes, leaves and a vine.
# Every layer is built from integer-frequency (periodic) noise or a lattice that divides the tile, so all tile.
import os
import numpy as np
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1977)


def pnoise(n, kx, ky, power=1.0):
    """Periodic noise in [-1, 1]: random spectrum on integer frequencies |fx| <= kx (across), |fy| <= ky (along)."""
    fx = np.fft.fftfreq(n, 1.0 / n)[None, :]
    fy = np.fft.fftfreq(n, 1.0 / n)[:, None]
    keep = (np.abs(fx) <= kx) & (np.abs(fy) <= ky) & ((fx != 0) | (fy != 0))
    f = np.sqrt((fx / max(kx, 1)) ** 2 + (fy / max(ky, 1)) ** 2) + 0.05
    spec = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * keep / f ** power
    v = np.real(np.fft.ifft2(spec))
    return v / np.abs(v).max()


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def save(a, name, mode):
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8), mode).save(os.path.join(OUT, name + ".png"))
    print("wrote", name, a.shape, "mean %.3f" % a.mean())


def wood(n=2048, rings=46):
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    warp = 0.012 * pnoise(n, 3, 2) + 0.004 * pnoise(n, 9, 5) + 0.0015 * pnoise(n, 40, 6)
    width = 0.5 * pnoise(n, 7, 1)                       # rings bunch and spread across the board
    t = (x + warp) * rings + width * 1.5
    f = t - np.floor(t)
    late = smooth(0.70, 0.92, f) * (1 - smooth(0.95, 1.0, f))   # dark latewood band, soft into earlywood
    k = np.mod(np.floor(t), rings).astype(int)            # each ring its own strength, so they do not read as ribs
    late = late * rng.uniform(0.25, 1.0, rings)[k]
    ring = 1.0 - 0.75 * late - 0.18 * f * rng.uniform(0.3, 1.0, rings)[k]
    streak = pnoise(n, 260, 14, 0.6)                     # long fine fibres along the grain
    ring = ring * (0.80 + 0.20 * streak) * (0.9 + 0.1 * pnoise(n, 30, 3))
    pores = smooth(0.12, 0.6, pnoise(n, 420, 22, 0.4)) * (1 - 0.6 * late)
    mottle = 0.5 + 0.5 * pnoise(n, 4, 5)
    return np.dstack([np.clip(ring, 0, 1), pores, mottle])


def hexnet(n, cols=14, rows=16, thread=0.065):
    """Thread coverage of a hex net: Voronoi edges of a triangular lattice that tiles the square (rows even)."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    px, py = x * cols, y * rows                          # lattice units: centres at (i + j/2 mod 1, j)
    best = np.full((n, n), 9.0); second = np.full((n, n), 9.0)
    sy = rows * 0.866 / cols                             # aspect so cells are near-regular (1% stretch)
    for dj in (-1, 0, 1):
        j = np.floor(py) + dj
        off = 0.5 * (np.mod(j, 2))
        for di in (-1, 0, 1):
            i = np.floor(px - off) + di
            d = np.hypot(px - (i + off + 0.5), (py - (j + 0.5)) * sy)
            second = np.where(d < best, best, np.minimum(second, d)); best = np.minimum(best, d)
    edge = (second - best) * 0.5                         # distance to the cell wall, lattice units
    aa = 1.5 * cols / n
    return 1.0 - smooth(thread - aa, thread + aa, edge)


def lace(n=1024):
    net = hexnet(n, cols=28, rows=32, thread=0.07) * 0.85
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    cloth = np.zeros((n, n))
    gimp = np.zeros((n, n))
    aa = 2.0 / n
    for cx, cy, R in ((0.25, 0.25, 0.16), (0.75, 0.75, 0.16), (0.75, 0.25, 0.08), (0.25, 0.75, 0.08)):
        dx = (x - cx + 0.5) % 1 - 0.5; dy = (y - cy + 0.5) % 1 - 0.5
        r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
        petal = R * (0.62 + 0.38 * np.abs(np.cos(3 * a)))          # six petals
        body = smooth(petal + aa, petal - aa, r) * smooth(0.22 * R - aa, 0.22 * R + aa, r)
        vein = smooth(0.012, 0.004, np.abs(np.sin(6 * a)) * r) * (r > 0.3 * R)   # open veins between petals
        cloth = np.maximum(cloth, body * (1 - vein))
        gimp = np.maximum(gimp, smooth(0.006, 0.002, np.abs(r - petal)))        # raised outline thread
        eye = smooth(0.1 * R + aa, 0.1 * R - aa, r)                              # solid boss
        cloth = np.maximum(cloth, eye)
    # vine with leaves on the diagonal between the big rosettes
    u = (x + y) % 1; v = (x - y) % 1
    vine_c = 0.5 + 0.06 * np.sin(2 * np.pi * 2 * u)
    dv = np.abs(v - vine_c)
    gimp = np.maximum(gimp, smooth(0.008, 0.004, dv))
    leaf = smooth(0.035, 0.03, dv / (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 4 * u)))) * (np.abs(v - 0.5) < 0.2)
    cloth = np.maximum(cloth, leaf * 0.95)
    weave = 0.82 + 0.18 * (0.5 + 0.5 * np.sin(2 * np.pi * 180 * (x * 0.7 + y * 0.3)))   # cloth stitch texture
    return np.maximum(np.maximum(net, cloth * weave), gimp)


if __name__ == "__main__":
    save(wood(), "T_Bed_WoodGrain", "RGB")
    save(hexnet(1024), "T_Bed_Tulle", "L")
    save(lace(), "T_Bed_Lace", "L")
