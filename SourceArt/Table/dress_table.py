"""Lay the old FirstPersonMap table still life onto the Hiat oriental table.

Plain Python (no Unreal, no numpy): hiat_p5_table.py runs it in the editor, and it runs offline for previews.
Input rows come from Saved/hiat_fpm_table_true.json (label, cls, loc, rot = [roll, pitch, yaw], scale, mesh, mats),
each with its world AABB under the old transform ("lo", "hi"). Output positions are in the new table's frame: cm,
relative to the table centre on the floor, long axis +X (east, the open end), +Y south, top surface at TOP.

Method
- Old frame -> new frame: yaw -90 about the old table centre, so the old long axis (+Y) runs along the new one (+X).
- Rigid groups keep their exact arrangement: kits that share a pivot, candles with their candelabra, things that
  touch (shrunken AABBs overlap and meet in height), the fan with the book it leans on.
- The big vignettes go to set-dressing spots (ANCHORS): the tea and chess corner in front of the head seat, the three
  candelabras zig-zagging down the runner, the dove with the ink pen and plate, the glove, the book and fan, the
  scissors, the doilies. Small things travel with the vignette they lay next to; anything left maps from the old
  157 x 80 cm top onto the new oval (elliptical grid mapping), then everything is kept on the top and pushed apart.
- Leaves that hung over the old edge go to the matching point of the new edge, turned to face out; things that
  floated about 30 cm above the old top (a leaf and a glove) are laid down.
Heights here are first guesses (height above the old top); the editor script then drops every group onto the real
surface with traces.
"""
import math

OLD_C = (669.28, 870.28)      # old table centre in FirstPersonMap
OLD_H = (40.0, 78.0)          # old top half-size along old X, old Y (WolfTable top 156 x 80, long axis along old Y)
OLD_SURF = 78.5               # height the old still life rested on
CANDLE_TOP = 92.05            # candle mesh (M5VFXVOL2 defaultMaterial1): local z of the wick end
# set-dressing spots in the new frame: member label -> (x, y, extra yaw in degrees)
ANCHORS = {
    "SM_CHESS_obj3": (-86.0, 0.0, 0.0),      # tea and chess, in front of the head seat (west end)
    "SM__22_obj3": (-30.0, -8.0, 0.0),       # three candelabras zig-zag down the lace runner
    "SM__22_obj": (28.0, 8.0, 0.0),
    "SM__22_obj2": (86.0, -8.0, 0.0),
    "GLOVEkill": (-54.0, -44.0, 0.0),        # north side: glove and trinkets, then scissors and cutlery
    "scissors2": (60.0, -44.0, 0.0),
    "SM_PLATE_obj": (4.0, 44.0, 180.0),      # south side, toward the windows: dove, ink pen, plate, candle stub
    "SM_BOOK_obj": (-50.0, 44.0, 0.0),       # book with the fan leaning on it
    "Object_142": (62.0, 42.0, 0.0),         # the two doilies
}
FORCE = [("SM_compo_obj", "SM_BOOK_obj")]  # the fan leans on the book


def kind_of(it):
    m = it["mesh"].split(".")[0]
    if "listiki" in m:
        return "leaf"
    if "defaultMaterial1" in m:
        return "candle"
    if m.endswith("/SM_22_obj"):
        return "candelabra"
    if "GLOVE" in m or m.endswith("/SM_mesh2"):
        return "glove"
    return "prop"


def rot_new(dx, dy):
    """old-frame offset -> new-frame offset (yaw -90: old +Y becomes new +X)."""
    return dy, -dx


def grid_map(u, v):
    """elliptical grid mapping: unit square -> unit disc, boundary to boundary."""
    u = max(-1.0, min(1.0, u)); v = max(-1.0, min(1.0, v))
    return u * math.sqrt(max(0.0, 1 - v * v / 2)), v * math.sqrt(max(0.0, 1 - u * u / 2))


def _shrunk(r, f=0.85):
    c = [(r["lo"][k] + r["hi"][k]) / 2 for k in range(2)]
    h = [(r["hi"][k] - r["lo"][k]) / 2 * f for k in range(2)]
    return (c[0] - h[0], c[1] - h[1]), (c[0] + h[0], c[1] + h[1])


def group_rows(rows):
    n = len(rows)
    par = list(range(n))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i

    def u(a, b):
        a, b = f(a), f(b)
        if a != b:
            par[max(a, b)] = min(a, b)

    for r in rows:
        r["kind"] = kind_of(r)
        r["floating"] = r["kind"] in ("leaf", "glove") and r["lo"][2] > OLD_SURF + 5.0
    for a in range(n):                                   # kits sharing a pivot
        for b in range(a + 1, n):
            ra, rb = rows[a], rows[b]
            if {ra["kind"], rb["kind"]} & {"leaf", "candle"}:
                continue
            if sum((ra["loc"][k] - rb["loc"][k]) ** 2 for k in range(3)) < 1.5 ** 2:
                u(a, b)
    cls = [i for i in range(n) if rows[i]["kind"] == "candelabra"]
    for i in range(n):                                   # candles to their candelabra
        if rows[i]["kind"] == "candle" and cls:
            j = min(cls, key=lambda j: (rows[j]["loc"][0] - rows[i]["loc"][0]) ** 2 + (rows[j]["loc"][1] - rows[i]["loc"][1]) ** 2)
            u(i, j)
    for a in range(n):                                   # touching (props and the glove on the table)
        for b in range(n):
            ra, rb = rows[a], rows[b]
            if a == b or ra["kind"] not in ("prop", "glove") or rb["kind"] not in ("prop", "glove") or ra["floating"] or rb["floating"]:
                continue
            (la, ha), (lb, hb) = _shrunk(ra), _shrunk(rb)
            w = min(ha[0], hb[0]) - max(la[0], lb[0]); h = min(ha[1], hb[1]) - max(la[1], lb[1])
            if w <= 0 or h <= 0:
                continue
            small = min((ha[0] - la[0]) * (ha[1] - la[1]), (hb[0] - lb[0]) * (hb[1] - lb[1]))
            zgap = max(ra["lo"][2], rb["lo"][2]) - min(ra["hi"][2], rb["hi"][2])
            if w * h >= 0.25 * max(small, 1e-6) and zgap < 1.0:
                u(a, b)
    lab = {}
    for i, r in enumerate(rows):
        lab.setdefault(r["label"], []).append(i)
    for x, y in FORCE:
        if x in lab and y in lab:
            u(lab[x][0], lab[y][0])
    gm = {}
    for i in range(n):
        gm.setdefault(f(i), []).append(i)
    groups = []
    for root in sorted(gm):
        mem = gm[root]
        lo = [min(rows[i]["lo"][k] for i in mem) for k in range(3)]
        hi = [max(rows[i]["hi"][k] for i in mem) for k in range(3)]
        groups.append(dict(members=mem, lo=lo, hi=hi, kinds=sorted(set(rows[i]["kind"] for i in mem)),
                           labels=sorted(set(rows[i]["label"] for i in mem)),
                           c_old=((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2),
                           floating=all(rows[i]["floating"] for i in mem), droop=False))
    return groups


def layout(rows, A=130.0, B=75.0, TOP=35.0, RUN_W=26.0, RUN_T=0.16, item_axes=(112.0, 58.0), fit_margin=6.0,
           edge_inset=1.5, satellite_r=35.0, iters=80, anchors=None):
    anchors = ANCHORS if anchors is None else anchors
    groups = group_rows(rows)
    AI, BI = item_axes
    AE, BE = A - fit_margin, B - fit_margin
    for g in groups:
        lo, hi = g["lo"], g["hi"]
        g["hx"] = 0.85 * (hi[1] - lo[1]) / 2          # new-frame half sizes (old y extent runs along new x)
        g["hy"] = 0.85 * (hi[0] - lo[0]) / 2
        g["theta"] = 0.0
        g["anchor"] = next((anchors[l] for l in g["labels"] if l in anchors), None)
        g["weight"] = 50.0 if g["anchor"] else (0.4 if g["kinds"] == ["leaf"] else 1.0)
        if g["kinds"] == ["leaf"] and not g["floating"]:
            r = rows[g["members"][0]]
            over = {"w": (OLD_C[0] - OLD_H[0]) - r["lo"][0], "e": r["hi"][0] - (OLD_C[0] + OLD_H[0]),
                    "n": (OLD_C[1] - OLD_H[1]) - r["lo"][1], "s": r["hi"][1] - (OLD_C[1] + OLD_H[1])}
            side = max(over, key=over.get)
            if r["lo"][2] < OLD_SURF - 1.0 and over[side] > 1.0:
                g["droop"] = side

    def inside(cx, cy, hx, hy):
        pts = [(cx + sx * hx * 0.85, cy + sy * hy * 0.85) for sx in (-1, 1) for sy in (-1, 1)]
        pts += [(cx + hx, cy), (cx - hx, cy), (cx, cy + hy), (cx, cy - hy)]
        return all((px / AE) ** 2 + (py / BE) ** 2 <= 1.0 for px, py in pts)

    def fit(g):
        if inside(g["x"], g["y"], g["hx"], g["hy"]):
            return
        a, b = 0.0, 1.0
        for _ in range(30):
            m = (a + b) / 2
            if inside(g["x"] * m, g["y"] * m, g["hx"], g["hy"]):
                a = m
            else:
                b = m
        g["x"] *= a; g["y"] *= a

    def gmap(cx, cy):
        rx, ry = rot_new(cx - OLD_C[0], cy - OLD_C[1])
        mx, my = grid_map(rx / OLD_H[1], ry / OLD_H[0])
        return AI * mx, BI * my

    anchored = [g for g in groups if g["anchor"]]
    for g in sorted(groups, key=lambda g: 0 if g["anchor"] else 1):     # anchors first: satellites follow them
        g["fixed"] = False
        if g["anchor"]:
            g["x"], g["y"], dyaw = g["anchor"]
            g["theta"] = math.radians(dyaw)
            g["ref"] = g["c_old"]
        elif g["droop"]:
            ex0, ex1 = OLD_C[0] - OLD_H[0], OLD_C[0] + OLD_H[0]
            ey0, ey1 = OLD_C[1] - OLD_H[1], OLD_C[1] + OLD_H[1]
            cx, cy = g["c_old"]
            p_old, n_old = {"w": ((ex0, min(max(cy, ey0), ey1)), (-1, 0)), "e": ((ex1, min(max(cy, ey0), ey1)), (1, 0)),
                            "n": ((min(max(cx, ex0), ex1), ey0), (0, -1)), "s": ((min(max(cx, ex0), ex1), ey1), (0, 1))}[g["droop"]]
            rx, ry = rot_new(p_old[0] - OLD_C[0], p_old[1] - OLD_C[1])
            mx, my = grid_map(rx / OLD_H[1], ry / OLD_H[0])
            k = 1.0 / max(1e-6, math.hypot(mx, my))
            AE2, BE2 = A - edge_inset, B - edge_inset
            px, py = AE2 * mx * k, BE2 * my * k
            no = rot_new(*n_old)
            g["theta"] = math.atan2(py / BE2 ** 2, px / AE2 ** 2) - math.atan2(no[1], no[0])
            g["ref"], g["x"], g["y"], g["fixed"] = p_old, px, py, True
        else:
            near = [(math.hypot(a["c_old"][0] - g["c_old"][0], a["c_old"][1] - g["c_old"][1]), a) for a in anchored]
            near.sort(key=lambda t: t[0])
            if near and near[0][0] <= satellite_r:
                p = near[0][1]
                dx, dy = rot_new(g["c_old"][0] - p["c_old"][0], g["c_old"][1] - p["c_old"][1])
                ct, st = math.cos(p["theta"]), math.sin(p["theta"])
                g["x"] = p["x"] + 1.15 * (dx * ct - dy * st)
                g["y"] = p["y"] + 1.15 * (dx * st + dy * ct)
                g["theta"] = p["theta"]
                g["parent"] = p["labels"][0]
            else:
                g["x"], g["y"] = gmap(*g["c_old"])
            g["ref"] = g["c_old"]
    for g in groups:
        if not g["fixed"]:
            fit(g)
    for _ in range(iters):                                 # push groups off each other, keep them on the top
        moved = 0.0
        for a in range(len(groups)):
            for b in range(a + 1, len(groups)):
                ga, gb = groups[a], groups[b]
                if ga["fixed"] and gb["fixed"]:
                    continue
                px = ga["hx"] + gb["hx"] + 1.0 - abs(ga["x"] - gb["x"])
                py = ga["hy"] + gb["hy"] + 1.0 - abs(ga["y"] - gb["y"])
                if px <= 0 or py <= 0:
                    continue
                wa = 0.0 if ga["fixed"] else 1.0 / ga["weight"]
                wb = 0.0 if gb["fixed"] else 1.0 / gb["weight"]
                if px < py:
                    s = 1.0 if ga["x"] >= gb["x"] else -1.0
                    ga["x"] += s * px * wa / (wa + wb); gb["x"] -= s * px * wb / (wa + wb)
                else:
                    s = 1.0 if ga["y"] >= gb["y"] else -1.0
                    ga["y"] += s * py * wa / (wa + wb); gb["y"] -= s * py * wb / (wa + wb)
                moved += min(px, py)
        for g in groups:
            if not g["fixed"]:
                fit(g)
        if moved < 0.05:
            break
    overlaps = []
    for a in range(len(groups)):
        for b in range(a + 1, len(groups)):
            ga, gb = groups[a], groups[b]
            px = ga["hx"] + gb["hx"] - abs(ga["x"] - gb["x"])
            py = ga["hy"] + gb["hy"] - abs(ga["y"] - gb["y"])
            if px > 0.5 and py > 0.5:
                overlaps.append((a, b, round(min(px, py), 1)))
    items = []
    for gi, g in enumerate(groups):
        lift = RUN_T if abs(g["y"]) - g["hy"] < RUN_W else 0.0
        ct, st = math.cos(g["theta"]), math.sin(g["theta"])
        for i in g["members"]:
            r = rows[i]
            dx, dy = rot_new(r["loc"][0] - g["ref"][0], r["loc"][1] - g["ref"][1])
            x = g["x"] + dx * ct - dy * st
            y = g["y"] + dx * st + dy * ct
            if g["floating"]:
                z = TOP + lift + (r["loc"][2] - g["lo"][2]) + 0.05
            else:
                z = TOP + lift + (r["loc"][2] - OLD_SURF)
            roll, pitch, yaw = r["rot"]
            items.append(dict(f=r["f"], label=r["label"], kind=r["kind"], mesh=r["mesh"], mats=r.get("mats", []),
                              scale=r["scale"], loc=[round(x, 3), round(y, 3), round(z, 3)],
                              rot=[roll, pitch, round(yaw - 90.0 + math.degrees(g["theta"]), 4)], group=gi))
    return dict(groups=groups, items=items, overlaps=overlaps)


def flames(items):
    """candle wick ends in the table frame, by group: {group: [(x, y, z_tip, label), ...]}"""
    out = {}
    for it in items:
        if it["kind"] == "candle":
            out.setdefault(it["group"], []).append((it["loc"][0], it["loc"][1], it["loc"][2] + CANDLE_TOP * it["scale"][2], it["label"]))
    return out
