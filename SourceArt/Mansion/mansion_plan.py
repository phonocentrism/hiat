# Hiat House: grey-box plan of the mansion around the Hiat bedroom (L_Hiat coordinates, cm).
# Pure Python. Writes mansion_plan.json: boxes / prisms / pyramids / labels for the Unreal blockout,
# plus room and opening data for the 2D plans. Axes: +X east, +Y south (garden, tree), Z up.
# Rooms are centreline rectangles. Walls come from room boundaries: exterior and chamber walls 40, inner 25.
import json, sys

GF, FF = "GF", "FF"
EXT_T, INT_T = 40, 25
WALL_Z = {GF: (-20, 450), FF: (450, 930)}     # wall bottoms; tops depend on what sits above
GF_TOP_UNDER_SLAB, FF_TOP_UNDER_CEIL = 430, 900
SLAB = {GF: (-20, 0), FF: (430, 450)}
CEIL = (900, 930)
R = 450 / 26.0                                  # stair riser

# name, level, zone, (x0, y0, x1, y1), extra
ROOMS = [
    # ---------------- ground floor
    ("Hiat Chamber", GF, "chamber", (180, 230, 1900, 1560), {"double": (180, 230, 1900, 1560), "label": "THE CHAMBER<br>(HIAT BEDROOM)"}),
    ("Dressing Room", GF, "family", (180, -430, 1000, 230), {}),
    ("Chamber Bath", GF, "family", (1000, -430, 1500, 230), {}),
    ("Private Stair", GF, "stair", (1500, -430, 1900, 230), {"double": (1500, -430, 1900, 30), "label_at": (1700, 130), "label": "PRIVATE<br>STAIR"}),
    ("Tower Lobby", GF, "tower", (1900, -430, 2600, 230), {}),
    ("Study", GF, "public", (2600, -430, 3200, 230), {}),
    ("Stair Hall", GF, "stair", (3200, -900, 4200, 230), {"double": (3200, -900, 4200, 30), "label_at": (3390, -300), "label": "STAIR<br>HALL", "label_size": 40}),
    ("Porch", GF, "circ", (3400, -1400, 4000, -900), {"single": True}),
    ("Dining Room", GF, "public", (4200, -430, 5300, 230), {}),
    ("Picture Gallery", GF, "circ", (1900, 230, 5300, 620), {"label_size": 45, "label": "PICTURE GALLERY"}),
    ("Drawing Room", GF, "public", (1900, 620, 3300, 1560), {}),
    ("Library", GF, "public", (3300, 620, 4300, 1560), {}),
    ("Morning Room", GF, "public", (4300, 620, 5000, 1560), {}),
    ("Garden Hall", GF, "circ", (5000, 620, 5300, 1560), {"label_rot": True}),
    ("Conservatory", GF, "glass", (5300, 860, 6500, 1560), {"single": True}),
    ("Service Passage", GF, "service", (5300, -2100, 5550, 620), {"label_at": (5425, -1150), "label_rot": True}),
    ("Butler's Pantry", GF, "service", (5550, -430, 6150, 230), {}),
    ("Housekeeper", GF, "service", (6150, -430, 6650, 230), {"label": "HOUSE-<br>KEEPER'S<br>ROOM"}),
    ("Still Room", GF, "service", (6650, -430, 7150, 230), {}),
    ("Kitchen", GF, "service", (5550, -1300, 6750, -430), {"double": (5550, -1300, 6750, -430)}),
    ("Scullery", GF, "service", (6750, -1300, 7150, -860), {}),
    ("Larder", GF, "service", (6750, -860, 7150, -430), {}),
    ("Back Stair", GF, "stair", (5550, -2100, 5950, -1300), {"double": (5550, -1950, 5950, -1300), "label_at": (5676, -1600), "label": "BACK<br>STAIR"}),
    ("Servants' Hall", GF, "service", (5950, -2100, 6750, -1300), {}),
    ("Servants' Entrance", GF, "service", (6750, -2100, 7150, -1300), {"label": "SERVANTS'<br>ENTRANCE"}),
    # ---------------- first floor
    ("Private Landing", FF, "stair", (1500, 30, 1900, 230), {"nolabel": True}),
    ("West Corridor", FF, "circ", (180, 30, 1500, 230), {"label_size": 28}),
    ("Bedroom 4", FF, "family", (180, -430, 900, 30), {}),
    ("Bath 4", FF, "family", (900, -430, 1200, 30), {}),
    ("Lady's Maid", FF, "family", (1200, -430, 1500, 30), {"label": "LADY'S<br>MAID"}),
    ("Tower Room", FF, "tower", (1900, -430, 2600, 230), {}),
    ("Bedroom 3", FF, "family", (2600, -430, 3200, 230), {}),
    ("Stair Landing", FF, "stair", (3200, 30, 4200, 230), {"label_size": 28}),
    ("Day Nursery", FF, "family", (4200, -430, 4800, 230), {"label": "DAY<br>NURSERY"}),
    ("Night Nursery", FF, "family", (4800, -430, 5300, 230), {"label": "NIGHT<br>NURSERY"}),
    ("Upper Gallery", FF, "circ", (1900, 230, 5300, 620), {}),
    ("Dressing 1", FF, "family", (1900, 620, 2450, 910), {}),
    ("Bath 1", FF, "family", (2450, 620, 3000, 910), {}),
    ("Principal Bedroom", FF, "family", (1900, 910, 3000, 1560), {}),
    ("Boudoir Lobby", FF, "circ", (3000, 620, 3350, 910), {"label": "LOBBY"}),
    ("WC", FF, "family", (3350, 620, 3700, 910), {}),
    ("Boudoir", FF, "family", (3000, 910, 3700, 1560), {}),
    ("Dressing 2", FF, "family", (3700, 620, 4100, 910), {}),
    ("Bath 2", FF, "family", (4100, 620, 4500, 910), {}),
    ("Bedroom 2", FF, "family", (3700, 910, 4500, 1560), {}),
    ("Guest Dressing", FF, "family", (4500, 620, 4900, 910), {"label": "GUEST<br>DRESSING"}),
    ("Guest Bath", FF, "family", (4900, 620, 5300, 910), {}),
    ("Guest Bedroom", FF, "family", (4500, 910, 5300, 1560), {}),
    ("Servants' Corridor", FF, "service", (5300, -2100, 5550, 620), {"label_at": (5425, -1150), "label_rot": True}),
    ("Maids' Room", FF, "service", (5550, -430, 6150, 230), {}),
    ("Maids' Dormitory", FF, "service", (6150, -430, 7150, 230), {}),
    ("Store Room", FF, "service", (6750, -1300, 7150, -430), {}),
    ("Back Landing", FF, "stair", (5550, -2100, 5950, -1950), {"nolabel": True}),
    ("Menservants", FF, "service", (5950, -2100, 6750, -1300), {"label": "MENSERVANTS'<br>ROOM"}),
    ("Housekeeper's Bedroom", FF, "service", (6750, -2100, 7150, -1300), {"label": "HOUSE-<br>KEEPER'S<br>BEDROOM"}),
]
ROOM = {r[0]: r for r in ROOMS}

# pairs with no wall between them at a level: (level, a, b, balustrade gap (lo, hi) along the line or None)
OPEN = [
    (FF, "Stair Hall", "Stair Landing", (3570, 3830)),
    (FF, "Private Stair", "Private Landing", (1705, 1888)),
    (FF, "Back Stair", "Back Landing", (5790, 5938)),
]

D_GF, D_FF = 270, 240
# doors: level, a, b, centre along the shared wall, width, height above the level floor
DOORS = [
    (GF, "Hiat Chamber", "Picture Gallery", 425, 150, 330),
    (GF, "Hiat Chamber", "Dressing Room", 320, 100, 260),
    (GF, "Dressing Room", "Chamber Bath", -100, 100, D_GF),
    (GF, "Chamber Bath", "Private Stair", 130, 100, D_GF),
    (GF, "Private Stair", "Tower Lobby", 130, 110, D_GF),
    (GF, "Tower Lobby", "Picture Gallery", 2250, 150, 300),
    (GF, "Study", "Picture Gallery", 2900, 110, D_GF),
    (GF, "Study", "Tower Lobby", -100, 100, D_GF),
    (GF, "Stair Hall", "Picture Gallery", 3700, 500, 400),
    (GF, "Stair Hall", "Porch", 3700, 180, 380),
    (GF, "Dining Room", "Picture Gallery", 4750, 150, 300),
    (GF, "Dining Room", "Service Passage", -100, 100, D_GF),
    (GF, "Picture Gallery", "Service Passage", 425, 110, D_GF),
    (GF, "Picture Gallery", "Drawing Room", 2600, 150, 300),
    (GF, "Picture Gallery", "Library", 3800, 150, 300),
    (GF, "Picture Gallery", "Morning Room", 4650, 120, 300),
    (GF, "Picture Gallery", "Garden Hall", 5150, 150, 300),
    (GF, "Drawing Room", "Library", 1090, 150, 300),
    (GF, "Library", "Morning Room", 1090, 150, 300),
    (GF, "Morning Room", "Garden Hall", 1090, 120, 300),
    (GF, "Garden Hall", "Conservatory", 1210, 200, 300),
    (GF, "Service Passage", "Butler's Pantry", -100, 100, D_GF),
    (GF, "Butler's Pantry", "Housekeeper", -100, 100, D_GF),
    (GF, "Housekeeper", "Still Room", -100, 100, D_GF),
    (GF, "Service Passage", "Kitchen", -865, 120, D_GF),
    (GF, "Kitchen", "Scullery", -1080, 110, D_GF),
    (GF, "Kitchen", "Larder", -645, 100, D_GF),
    (GF, "Kitchen", "Servants' Hall", 6350, 120, D_GF),
    (GF, "Kitchen", "Butler's Pantry", 5850, 100, D_GF),
    (GF, "Service Passage", "Back Stair", -1700, 100, D_GF),
    (GF, "Back Stair", "Servants' Hall", -1700, 100, D_GF),
    (GF, "Servants' Hall", "Servants' Entrance", -1700, 110, D_GF),
    (FF, "Upper Gallery", "Dressing 1", 2175, 110, D_FF),
    (FF, "Dressing 1", "Principal Bedroom", 2175, 110, D_FF),
    (FF, "Dressing 1", "Bath 1", 765, 90, D_FF),
    (FF, "Upper Gallery", "Boudoir Lobby", 3175, 110, D_FF),
    (FF, "Boudoir Lobby", "Boudoir", 3175, 110, D_FF),
    (FF, "Boudoir Lobby", "WC", 765, 80, D_FF),
    (FF, "Principal Bedroom", "Boudoir", 1235, 110, D_FF),
    (FF, "Upper Gallery", "Dressing 2", 3900, 100, D_FF),
    (FF, "Dressing 2", "Bedroom 2", 3900, 100, D_FF),
    (FF, "Dressing 2", "Bath 2", 765, 80, D_FF),
    (FF, "Upper Gallery", "Guest Dressing", 4700, 100, D_FF),
    (FF, "Guest Dressing", "Guest Bedroom", 4700, 100, D_FF),
    (FF, "Guest Dressing", "Guest Bath", 765, 80, D_FF),
    (FF, "Upper Gallery", "Tower Room", 2250, 110, D_FF),
    (FF, "Upper Gallery", "Bedroom 3", 2900, 100, D_FF),
    (FF, "Upper Gallery", "Stair Landing", 3700, 600, 350),
    (FF, "Upper Gallery", "Day Nursery", 4500, 100, D_FF),
    (FF, "Day Nursery", "Night Nursery", -100, 100, D_FF),
    (FF, "Upper Gallery", "Servants' Corridor", 425, 100, D_FF),
    (FF, "Tower Room", "Private Landing", 130, 100, D_FF),
    (FF, "Private Landing", "West Corridor", 130, 150, D_FF),
    (FF, "West Corridor", "Bedroom 4", 540, 100, D_FF),
    (FF, "West Corridor", "Bath 4", 1050, 80, D_FF),
    (FF, "West Corridor", "Lady's Maid", 1350, 80, D_FF),
    (FF, "Servants' Corridor", "Maids' Room", -100, 90, D_FF),
    (FF, "Maids' Room", "Maids' Dormitory", -100, 90, D_FF),
    (FF, "Servants' Corridor", "Back Landing", -2025, 90, D_FF),
    (FF, "Back Landing", "Menservants", -2025, 90, D_FF),
    (FF, "Menservants", "Housekeeper's Bedroom", -1700, 90, D_FF),
    (FF, "Housekeeper's Bedroom", "Store Room", 6950, 90, D_FF),
]
# exterior doors: level, room, side, centre, width, height
EXT_DOORS = [
    (GF, "Tower Lobby", "N", 2250, 120, 280),
    (GF, "Porch", "N", 3700, 300, 380),
    (GF, "Porch", "W", -1150, 250, 350),
    (GF, "Porch", "E", -1150, 250, 350),
    (GF, "Garden Hall", "S", 5150, 160, 330),
    (GF, "Servants' Entrance", "N", 6950, 120, D_GF),
    (GF, "Service Passage", "N", 5425, 100, D_GF),
]
# windows: level, room, side, centres, width, sill, head (absolute z)
W_GF = (150, 70, 380)
W_FF = (140, 520, 780)
WINDOWS = [
    (GF, "Hiat Chamber", "S", (560, 1040, 1520), 240, 70, 640),          # the real room's windows
    (GF, "Dressing Room", "N", (450, 750)) + W_GF,
    (GF, "Dressing Room", "W", (-100,)) + W_GF,
    (GF, "Chamber Bath", "N", (1250,)) + W_GF,
    (GF, "Private Stair", "N", (1700,), 120, 260, 420),
    (GF, "Study", "N", (2900,)) + W_GF,
    (GF, "Stair Hall", "N", (3300, 4100), 120, 250, 800),
    (GF, "Stair Hall", "W", (-665,), 120, 100, 400),
    (GF, "Stair Hall", "E", (-665,), 120, 100, 400),
    (GF, "Dining Room", "N", (4500, 5000)) + W_GF,
    (GF, "Drawing Room", "S", (2250, 2600, 2950)) + W_GF,
    (GF, "Library", "S", (3550, 3800, 4050)) + W_GF,
    (GF, "Morning Room", "S", (4475, 4825)) + W_GF,
    (GF, "Conservatory", "S", (5450, 5750, 6050, 6350), 240, 50, 400),
    (GF, "Conservatory", "E", (1035, 1385), 240, 50, 400),
    (GF, "Conservatory", "N", (5750, 6250), 200, 100, 400),
    (GF, "Service Passage", "W", (-700, -1100, -1500, -1900), 100, 120, 350),
    (GF, "Butler's Pantry", "S", (5850,)) + W_GF,
    (GF, "Housekeeper", "S", (6400,)) + W_GF,
    (GF, "Still Room", "S", (6900,)) + W_GF,
    (GF, "Still Room", "E", (-100,)) + W_GF,
    (GF, "Scullery", "E", (-1080,)) + W_GF,
    (GF, "Larder", "E", (-645,), 100, 120, 350),
    (GF, "Back Stair", "N", (5750,), 120, 260, 420),
    (GF, "Servants' Hall", "N", (6150, 6550)) + W_GF,
    (GF, "Servants' Entrance", "E", (-1700,)) + W_GF,
    (FF, "Principal Bedroom", "S", (2175, 2725)) + W_FF,
    (FF, "Boudoir", "S", (3350,)) + W_FF,
    (FF, "Bedroom 2", "S", (3900, 4300)) + W_FF,
    (FF, "Guest Bedroom", "S", (4700, 5100)) + W_FF,
    (FF, "Bedroom 3", "N", (2900,)) + W_FF,
    (FF, "Tower Room", "N", (2250,)) + W_FF,
    (FF, "Day Nursery", "N", (4500,)) + W_FF,
    (FF, "Night Nursery", "N", (5050,)) + W_FF,
    (FF, "Bedroom 4", "N", (540,)) + W_FF,
    (FF, "Bedroom 4", "W", (-200,)) + W_FF,
    (FF, "Bath 4", "N", (1050,), 100, 560, 780),
    (FF, "Lady's Maid", "N", (1350,), 100, 520, 780),
    (FF, "Maids' Room", "S", (5850,)) + W_FF,
    (FF, "Maids' Dormitory", "S", (6400, 6900)) + W_FF,
    (FF, "Maids' Dormitory", "E", (-100,)) + W_FF,
    (FF, "Store Room", "E", (-865,), 100, 560, 780),
    (FF, "Menservants", "N", (6150, 6550)) + W_FF,
    (FF, "Housekeeper's Bedroom", "N", (6950,)) + W_FF,
    (FF, "Housekeeper's Bedroom", "E", (-1700,)) + W_FF,
    (FF, "Servants' Corridor", "W", (-700, -1100, -1500, -1900), 100, 540, 780),
]

def rect_at(room, level):
    n, lv, z, r, ex = room
    if level == lv: return r
    if level == FF and "double" in ex: return ex["double"]
    return None

def cells(level):
    out = []
    for room in ROOMS:
        r = rect_at(room, level)
        if r: out.append((room[0], r))
    # validate: no overlaps
    for i in range(len(out)):
        for j in range(i + 1, len(out)):
            a, b = out[i][1], out[j][1]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                raise SystemExit("overlap at %s: %s / %s" % (level, out[i][0], out[j][0]))
    return out

def lookup(cs, x, y):
    for n, r in cs:
        if r[0] < x < r[2] and r[1] < y < r[3]: return n
    return None

def has_slab(name, level):
    if name is None: return False
    room = ROOM[name]
    if level == FF and room[1] == GF:      # double-height room seen at FF: a void
        return False
    return True

def is_open(level, a, b):
    for lv, p, q, gap in OPEN:
        if lv == level and {p, q} == {a, b}: return gap
    return None

def segments(level):
    """Wall runs: (axis, line, lo, hi, a, b) where axis 'h' means a line y=line running in x; a is the -side room, b the +side room."""
    cs = cells(level)
    xs = sorted({v for _, r in cs for v in (r[0], r[2])})
    ys = sorted({v for _, r in cs for v in (r[1], r[3])})
    segs = []
    for y in ys:
        run = None
        for x0, x1 in zip(xs, xs[1:]):
            xm = (x0 + x1) / 2.0
            a, b = lookup(cs, xm, y - 1), lookup(cs, xm, y + 1)
            key = (a, b) if a != b else None
            if run and key == tuple(run[4:]) and run[3] == x0:
                run[3] = x1
            else:
                if run: segs.append(tuple(run))
                run = ["h", y, x0, x1, a, b] if key else None
        if run: segs.append(tuple(run))
    for x in xs:
        run = None
        for y0, y1 in zip(ys, ys[1:]):
            ym = (y0 + y1) / 2.0
            a, b = lookup(cs, x - 1, ym), lookup(cs, x + 1, ym)
            key = (a, b) if a != b else None
            if run and key == tuple(run[4:]) and run[3] == y0:
                run[3] = y1
            else:
                if run: segs.append(tuple(run))
                run = ["v", x, y0, y1, a, b] if key else None
        if run: segs.append(tuple(run))
    return segs

def thickness(a, b):
    if a is None or b is None or "Hiat Chamber" in (a, b): return EXT_T
    return INT_T

def wall_top(level, a, b):
    if level == GF:
        return GF_TOP_UNDER_SLAB if has_slab_ff_above(a) and has_slab_ff_above(b) else WALL_Z[GF][1]
    return FF_TOP_UNDER_CEIL if (a is not None and b is not None) else WALL_Z[FF][1]

def has_slab_ff_above(name):
    """True if the GF room `name` is fully covered by FF slabs at its boundary... approximated per room."""
    if name is None: return False
    room = ROOM[name]
    if room[1] != GF: return False
    ex = room[4]
    if "double" in ex or ex.get("single"): return False
    return True

def side_line(room, level, side):
    r = rect_at(room, level)
    return {"N": ("h", r[1]), "S": ("h", r[3]), "W": ("v", r[0]), "E": ("v", r[2])}[side]

def shared_line(level, a, b):
    ra, rb = rect_at(ROOM[a], level), rect_at(ROOM[b], level)
    if ra is None or rb is None: raise SystemExit("door between rooms not on level %s: %s / %s" % (level, a, b))
    if ra[2] == rb[0] or ra[0] == rb[2]:
        return ("v", ra[2] if ra[2] == rb[0] else ra[0])
    if ra[3] == rb[1] or ra[1] == rb[3]:
        return ("h", ra[3] if ra[3] == rb[1] else ra[1])
    raise SystemExit("no shared wall: %s / %s" % (a, b))

def openings(level):
    """(axis, line, lo, hi, zlo, zhi, kind, rooms)"""
    z0 = WALL_Z[level][0]
    base = 0 if level == GF else 450
    ops = []
    for lv, a, b, c, w, h in DOORS:
        if lv != level: continue
        ax, ln = shared_line(level, a, b)
        ops.append((ax, ln, c - w / 2.0, c + w / 2.0, z0 if level == GF else base, base + h, "door", (a, b)))
    for lv, room, side, c, w, h in EXT_DOORS:
        if lv != level: continue
        ax, ln = side_line(ROOM[room], level, side)
        ops.append((ax, ln, c - w / 2.0, c + w / 2.0, z0 if level == GF else base, base + h, "door", (room, None)))
    for spec in WINDOWS:
        lv, room, side, cs_, w, sill, head = spec
        for c in cs_:
            for L in (GF, FF):
                if L != level: continue
                if lv != L and not (lv == GF and "double" in ROOM[room][4] and L == FF): continue
                ax, ln = side_line(ROOM[room], lv, side)
                lo_z, hi_z = max(sill, WALL_Z[L][0]), min(head, WALL_Z[L][1])
                if hi_z > lo_z:
                    ops.append((ax, ln, c - w / 2.0, c + w / 2.0, sill, head, "window", (room, None)))
    return ops

def box(out, name, folder, mn, mx, mat, tags):
    if mx[0] - mn[0] < 0.5 or mx[1] - mn[1] < 0.5 or mx[2] - mn[2] < 0.5: return
    out["boxes"].append({"n": name, "f": folder, "min": [round(v, 2) for v in mn], "max": [round(v, 2) for v in mx], "m": mat, "t": tags})

def build():
    out = {"boxes": [], "prisms": [], "pyramids": [], "labels": [], "rooms": [], "walls": [], "openings": [], "stairs": []}
    errors = []
    allsegs = {}
    for level in (GF, FF):
        allsegs[level] = segments(level)
    for level in (GF, FF):
        segs = allsegs[level]
        ops = openings(level)
        used = [False] * len(ops)
        z0 = WALL_Z[level][0]
        hs = [s for s in segs if s[0] == "h" and not is_open(level, s[4], s[5])]
        vs = [s for s in segs if s[0] == "v" and not is_open(level, s[4], s[5])]
        def t_at(lst, line_axis_coord, pos):
            best = 0
            for s in lst:
                if s[1] == pos and s[2] <= line_axis_coord <= s[3]:
                    best = max(best, thickness(s[4], s[5]))
            return best
        for s in segs:
            ax, ln, lo, hi, a, b = s
            gap = is_open(level, a, b)
            mat_room = "chamber" if "Hiat Chamber" in (a, b) else "wall"
            if gap is not None:
                # balustrade on the open edge, leaving the stair arrival free
                for p, q in ((lo, gap[0]), (gap[1], hi)):
                    if q - p > 1:
                        if ax == "h": box(out, "Balustrade", "Mansion/%s/Balustrades" % level, (p, ln - 5, 450), (q, ln + 5, 550), "wall", [level])
                        else: box(out, "Balustrade", "Mansion/%s/Balustrades" % level, (ln - 5, p, 450), (ln + 5, q, 550), "wall", [level])
                out["walls"].append({"lv": level, "ax": ax, "ln": ln, "lo": lo, "hi": hi, "t": 10, "open": True})
                continue
            t = thickness(a, b)
            top = wall_top(level, a, b)
            if ax == "h":
                e0 = t_at(vs, ln, lo) / 2.0; e1 = t_at(vs, ln, hi) / 2.0
                lo2, hi2 = lo - e0, hi + e1
            else:
                s0 = t_at(hs, ln, lo) / 2.0; s1 = t_at(hs, ln, hi) / 2.0
                lo2, hi2 = lo + s0, hi - s1
            mine = []
            for k, o in enumerate(ops):
                if o[0] == ax and o[1] == ln and lo2 - 0.1 <= o[2] and o[3] <= hi2 + 0.1:
                    mine.append(o); used[k] = True
            mine.sort(key=lambda o: o[2])
            cuts = [(lo2, None)]
            pieces = []
            cur = lo2
            for o in mine:
                if o[2] < cur - 0.1: errors.append("overlapping openings on %s %s %s" % (level, ax, ln))
                pieces.append((cur, o[2], z0, top))
                ozlo, ozhi = max(o[4], z0), min(o[5], top)
                if ozlo > z0: pieces.append((o[2], o[3], z0, ozlo))
                if ozhi < top: pieces.append((o[2], o[3], ozhi, top))
                if ozhi <= ozlo: pieces.append((o[2], o[3], z0, top))
                cur = o[3]
                out["openings"].append({"lv": level, "ax": ax, "ln": ln, "lo": o[2], "hi": o[3], "zlo": o[4], "zhi": o[5], "kind": o[6], "t": t})
            pieces.append((cur, hi2, z0, top))
            folder = "Mansion/%s/Walls" % level
            for p0, p1, q0, q1 in pieces:
                if ax == "h": box(out, "Wall", folder, (p0, ln - t / 2.0, q0), (p1, ln + t / 2.0, q1), mat_room, [level])
                else: box(out, "Wall", folder, (ln - t / 2.0, p0, q0), (ln + t / 2.0, p1, q1), mat_room, [level])
            out["walls"].append({"lv": level, "ax": ax, "ln": ln, "lo": lo2, "hi": hi2, "t": t, "a": a, "b": b, "top": top})
        for k, o in enumerate(ops):
            if not used[k]: errors.append("opening not placed: %s %s" % (level, o))
    # slabs, ceilings, labels
    for n, lv, zone, r, ex in ROOMS:
        x0, y0, x1, y1 = r
        sz = SLAB[lv]
        if ex.get("single"):
            box(out, "Floor_" + n, "Mansion/%s/Floors" % lv, (x0, y0, sz[0]), (x1, y1, sz[1]), zone, [lv, "floor"])
            box(out, "Ceiling_" + n, "Mansion/Roofs", (x0, y0, 430), (x1, y1, 450), "roof", ["roof"])
        else:
            box(out, "Floor_" + n, "Mansion/%s/Floors" % lv, (x0, y0, sz[0]), (x1, y1, sz[1]), zone, [lv, "floor"])
            cr = ex.get("double", r) if lv == GF and "double" in ex else r
            if lv == FF or "double" in ex:
                box(out, "Ceiling_" + n, "Mansion/Ceilings", (cr[0], cr[1], CEIL[0]), (cr[2], cr[3], CEIL[1]), "ceiling", ["ceiling"])
        iw, id_ = (x1 - x0 - 25) / 100.0, (y1 - y0 - 25) / 100.0
        if n == "Hiat Chamber": iw, id_ = 16.8, 12.9
        text = ex.get("label", n.upper().replace(" ", "<br>", 1) if len(n) > 13 else n.upper())
        if not ex.get("nolabel"):
            lx, ly = ex.get("label_at", ((x0 + x1) / 2.0, (y0 + y1) / 2.0))
            w_ = (y1 - y0) if ex.get("label_rot") else (x1 - x0)
            size = 55 if (w_ >= 900 and min(x1 - x0, y1 - y0) >= 600) else (40 if w_ >= 550 and min(x1 - x0, y1 - y0) >= 400 else 28)
            size = ex.get("label_size", size)
            if n == "Hiat Chamber": size = 90
            out["labels"].append({"text": "%s<br>%.1f x %.1f m" % (text, iw, id_), "pos": [lx, ly, (1 if lv == GF else 451)], "size": size, "lv": lv, "rot": bool(ex.get("label_rot"))})
        out["rooms"].append({"n": n, "lv": lv, "zone": zone, "r": r, "double": ex.get("double"), "single": bool(ex.get("single"))})
    # FF slabs exist only where FF rooms are; double-height rooms keep their void.
    stairs(out)
    roofs(out)
    site(out)
    out["errors"] = errors
    return out

def steps(out, name, x0, x1, ys, z_base, z_start, n, axis="y", solid=True):
    """n step boxes; ys = (start, end) along the climb, rising from z_start by R each step."""
    s0, s1 = ys
    d = (s1 - s0) / float(n)
    for i in range(n):
        a, b = s0 + i * d, s0 + (i + 1) * d
        lo, hi = min(a, b), max(a, b)
        ztop = z_start + (i + 1) * R
        zb = z_base if solid else ztop - 25
        if axis == "y": box(out, name, "Mansion/Stairs", (x0, lo, zb), (x1, hi, ztop), "stair", ["stairs"])
        else: box(out, name, "Mansion/Stairs", (lo, x0, zb), (hi, x1, ztop), "stair", ["stairs"])
    out["stairs"].append({"n": name, "x0": x0, "x1": x1, "s0": s0, "s1": s1, "n_steps": n, "axis": axis})

def stairs(out):
    # Great stair: straight flight up the middle of the hall, rising south to the landing (25 steps + landing riser).
    steps(out, "GrandStair", 3570, 3830, (-640, 30), -20, 0, 25)
    # Private stair (chamber suite to the first floor): dog-leg, west flight rises north, east flight returns south.
    steps(out, "PrivateStair_A", 1513, 1695, (30, -317.5), -20, 0, 12)
    box(out, "PrivateStair_HalfLanding", "Mansion/Stairs", (1513, -417.5, 0), (1887, -317.5, 12 * R + R), "stair", ["stairs"])
    steps(out, "PrivateStair_B", 1705, 1887, (-317.5, 30), 13 * R - 25, 13 * R, 12, solid=False)
    # Back stair: straight flight rising north to the landing.
    steps(out, "BackStair", 5790, 5937, (-1312, -1950), -20, 0, 25)

def prism(out, name, mn_xy, mx_xy, z, height, ridge, mat):
    out["prisms"].append({"n": name, "min": [mn_xy[0], mn_xy[1], z], "max": [mx_xy[0], mx_xy[1], z + height], "ridge": ridge, "m": mat})

def roofs(out):
    import math
    t50, t45, t35 = math.tan(math.radians(50)), 1.0, math.tan(math.radians(35))
    prism(out, "Roof_Chamber", (110, 160), (1970, 1630), 930, (1630 - 160) / 2.0 * t45, "x", "roof")
    prism(out, "Roof_WestWing", (130, -480), (1900, 250), 930, (250 + 480) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_SouthRange", (1900, 570), (5350, 1610), 930, (1610 - 570) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_NorthWest", (2580, -480), (3200, 280), 930, (280 + 480) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_NorthEast", (4200, -480), (5320, 280), 930, (280 + 480) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_StairHall", (3150, -950), (4250, 280), 930, (4250 - 3150) / 2.0 * t50, "y", "roof")
    prism(out, "Roof_ServiceSouth", (5280, -480), (7200, 280), 930, (280 + 480) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_Kitchen", (5530, -1320), (7200, -410), 930, (1320 - 410) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_ServiceNorth", (5280, -2150), (7200, -1280), 930, (2150 - 1280) / 2.0 * t50, "x", "roof")
    prism(out, "Roof_Porch", (3350, -1450), (4050, -880), 450, (4050 - 3350) / 2.0 * t50, "y", "roof")
    prism(out, "Roof_Conservatory", (5280, 830), (6530, 1590), 450, (1590 - 830) / 2.0 * t35, "x", "glass")
    # flat roof over the gallery strip and the passage end, with a glazed lantern lighting the picture gallery
    box(out, "Roof_GalleryFlat", "Mansion/Roofs", (1900, 280, 930), (5350, 570, 950), "roof", ["roof"])
    box(out, "Roof_PassageFlat", "Mansion/Roofs", (5280, 280, 930), (5570, 640, 950), "roof", ["roof"])
    box(out, "Lantern_Gallery", "Mansion/Roofs", (2000, 330, 950), (5200, 520, 1150), "glass", ["roof"])
    box(out, "Lantern_Kitchen", "Mansion/Roofs", (5800, -950, 1300), (6500, -780, 1500), "glass", ["roof"])
    # tower: two more storeys and a belfry above the first floor, then a spire
    tx0, ty0, tx1, ty1, t = 1900, -430, 2600, 230, EXT_T
    for z0, z1, w, sill, head in ((930, 1350, 100, 1000, 1250), (1350, 1800, 160, 1450, 1750)):
        for side in "NSEW":
            if side in "NS":
                y = ty0 if side == "N" else ty1; c = (tx0 + tx1) / 2.0
                for p0, p1 in ((tx0 - t / 2, c - w / 2), (c + w / 2, tx1 + t / 2)):
                    box(out, "Tower", "Mansion/Tower", (p0, y - t / 2, z0), (p1, y + t / 2, z1), "tower_wall", ["roof"])
                box(out, "Tower", "Mansion/Tower", (c - w / 2, y - t / 2, z0), (c + w / 2, y + t / 2, sill), "tower_wall", ["roof"])
                box(out, "Tower", "Mansion/Tower", (c - w / 2, y - t / 2, head), (c + w / 2, y + t / 2, z1), "tower_wall", ["roof"])
            else:
                x = tx0 if side == "W" else tx1; c = (ty0 + ty1) / 2.0
                for p0, p1 in ((ty0 + t / 2, c - w / 2), (c + w / 2, ty1 - t / 2)):
                    box(out, "Tower", "Mansion/Tower", (x - t / 2, p0, z0), (x + t / 2, p1, z1), "tower_wall", ["roof"])
                box(out, "Tower", "Mansion/Tower", (x - t / 2, c - w / 2, z0), (x + t / 2, c + w / 2, sill), "tower_wall", ["roof"])
                box(out, "Tower", "Mansion/Tower", (x - t / 2, c - w / 2, head), (x + t / 2, c + w / 2, z1), "tower_wall", ["roof"])
        box(out, "TowerFloor", "Mansion/Tower", (tx0, ty0, z0 - 20 if z0 > 930 else z0), (tx1, ty1, z0 if z0 > 930 else z0), "tower", ["roof"])
    box(out, "TowerCap", "Mansion/Tower", (tx0 - 40, ty0 - 40, 1800), (tx1 + 40, ty1 + 40, 1830), "roof", ["roof"])
    out["pyramids"].append({"n": "TowerSpire", "min": [tx0 - 30, ty0 - 30, 1830], "max": [tx1 + 30, ty1 + 30, 2780], "m": "roof"})
    # chimneys
    for x, y, w, d, z1 in ((1900, 895, 160, 100, 1800), (3300, 1300, 120, 80, 1660), (4300, 1300, 120, 80, 1660),
                           (2600, -100, 120, 80, 1500), (4800, -100, 120, 80, 1500), (6150, -865, 160, 100, 1720),
                           (6350, -1700, 120, 80, 1560), (600, -100, 120, 80, 1480)):
        box(out, "Chimney", "Mansion/Roofs", (x - w / 2, y - d / 2, 930), (x + w / 2, y + d / 2, z1), "chimney", ["roof"])

def union_rects(rects):
    """Union of axis-aligned rects as non-overlapping row strips."""
    xs = sorted({v for r in rects for v in (r[0], r[2])}); ys = sorted({v for r in rects for v in (r[1], r[3])})
    out = []
    for y0, y1 in zip(ys, ys[1:]):
        ym = (y0 + y1) / 2.0; run = None
        for x0, x1 in zip(xs, xs[1:]):
            xm = (x0 + x1) / 2.0
            inside = any(r[0] < xm < r[2] and r[1] < ym < r[3] for r in rects)
            if inside:
                if run and run[2] == x0: run[2] = x1
                else:
                    if run: out.append(tuple(run))
                    run = [x0, y0, x1, y1]
            elif run: out.append(tuple(run)); run = None
        if run: out.append(tuple(run))
    return out

GROUND = -110          # L_Hiat's landscape sits about 1.1 m below the chamber floor: the ground floor is raised on a plinth

def site(out):
    gf = [r[3] for r in ROOMS if r[1] == GF]
    for i, (x0, y0, x1, y1) in enumerate(union_rects([(a - 20, b - 20, c + 20, d + 20) for a, b, c, d in gf])):
        box(out, "Plinth", "Mansion/Plinth", (x0, y0, GROUND), (x1, y1, -20), "plinth", ["site"])
    box(out, "Ground", "Site", (-60000, -60000, GROUND - 20), (60000, 60000, GROUND), "ground", ["site"])   # 1.2 km so the horizon is ground
    box(out, "Terrace", "Site", (100, 1580, GROUND), (5400, 2300, -2), "paving", ["site"])
    box(out, "Forecourt", "Site", (2400, -3600, GROUND), (5280, -1600, GROUND + 2), "gravel", ["site"])
    box(out, "Drive", "Site", (3350, -1600, GROUND), (4050, -1400, GROUND + 2), "gravel", ["site"])
    box(out, "KitchenYard", "Site", (7150, -2100, GROUND), (8600, 230, GROUND + 2), "gravel", ["site"])
    # steps down from the raised floor: terrace to garden, porch to forecourt, servants' door to the yard
    for name, x0, x1, ya, yb in (("TerraceSteps", 3500, 4100, 2300, 2480), ("PorchSteps", 3500, 3900, -1400, -1580), ("ServiceSteps", 6880, 7020, -2100, -2250)):
        n = 6; d = (yb - ya) / float(n)
        for i in range(n):
            a, b = ya + i * d, ya + (i + 1) * d
            box(out, name, "Site/Steps", (x0, min(a, b), GROUND), (x1, max(a, b), -2 - (i + 1) * (108.0 / (n + 1))), "paving", ["site"])
    # the tree the chamber windows look at (crows perch in it at 2.7-7.8 m), approximate from L_Hiat
    out["trees"] = [{"n": "TheTree", "trunk": [880, 3050, GROUND, 45, 760], "canopy": [1000, 3050, 760, 720, 480]}]
    out["labels"].append({"text": "THE TREE<br>(crows)", "pos": [1000, 3050, GROUND + 2], "size": 70, "lv": "site", "rot": False})

if __name__ == "__main__":
    data = build()
    path = sys.argv[1] if len(sys.argv) > 1 else "mansion_plan.json"
    json.dump(data, open(path, "w"), indent=0)
    print("boxes", len(data["boxes"]), "prisms", len(data["prisms"]), "labels", len(data["labels"]), "rooms", len(data["rooms"]), "errors", len(data["errors"]))
    for e in data["errors"]: print("ERR", e)
