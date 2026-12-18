# Hiat P5: the low oriental sitting table replaces the wolf-leg table, and the old FirstPersonMap still life moves onto
# it (Nikita, 17 Dec: "Redefine the table more to oriental sitting table. put everything that was on the table ...
# some models are missing, like the snake, bypass them"). The snake was never on the old table; nothing is skipped.
# Sources in SourceArt/Table: oriental_table.py (Blender) -> OrientalTable.fbx, TableRunner.fbx, FloorCushion.fbx,
# OrientalTable.json (top height, seats); old_table_items.json (the old still life: exact transforms read from
# FirstPersonMap); dress_table.py (how it is laid out on the new top).
# Re-runnable: everything spawned here carries the tag HIAT_TABLE and is rebuilt; the inherited hero candle flame and
# the table practical are moved (modify() first so the moves save). Saves only the packages this run dirtied.
import unreal, json, math, os

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SA = PROJ + "SourceArt/Table/"
TAG = "HIAT_TABLE"
DEST = "/Game/Hiat/Props/OrientalTable"
MAT = "/Game/Hiat/Materials"
CX, CY = 1040.0, 895.0                       # room centre, under the chandelier
FOLDER = "Props/OrientalTable"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
LSU = unreal.EditorLoadingAndSavingUtils
AT = unreal.AssetToolsHelpers.get_asset_tools()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
exec(open(PROJ + "Content/Python/hiat_fbx.py").read())
DT = {}
exec(open(SA + "dress_table.py").read(), DT)
V = unreal.Vector
rep = {"warn": []}


def dirty():
    return {p.get_name(): p for p in list(LSU.get_dirty_map_packages()) + list(LSU.get_dirty_content_packages())}


# Packages that were already dirty (Nikita's unsaved edits) are never saved here. The first run records them; a re-run
# after a failed run reuses that record, so what the failed run touched still gets saved.
PRE = PROJ + "Saved/hiat_p5_predirty.json"
cur = set(dirty())
if os.path.exists(PRE):
    pre_dirty = set(json.load(open(PRE))) & cur
else:
    pre_dirty = cur
    json.dump(sorted(cur), open(PRE, "w"))
rep["pre_dirty"] = len(pre_dirty)


# ---------------------------------------------------------------- materials (instances of the Hiat masters)
def mi(name, parent, vec=None, sca=None):
    p = MAT + "/" + name
    inst = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, unreal.load_asset(MAT + "/" + parent))
    MEL.clear_all_material_instance_parameters(inst)     # no stale overrides from an earlier parent or value set
    for k, val in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*val, 1.0))
    for k, val in (sca or {}).items():
        MEL.set_material_instance_scalar_parameter_value(inst, k, val)
    MEL.update_material_instance(inst)
    EAL.save_asset(p, only_if_is_dirty=False)
    return p


LACE = {}
exec(open(PROJ + "Content/Python/hiat_p5_lace.py").read(), LACE)   # (re)builds the M_Hiat_Lace master
M = {
    "Lacquer": mi("MI_Hiat_LacquerOxblood", "M_Hiat_Aged", {"Tint": (0.060, 0.007, 0.007)},
                  {"Metallic": 0.0, "RoughMin": 0.12, "RoughMax": 0.30, "GrimeAmount": 0.20, "GrimeScale": 0.06, "Specular": 0.55}),
    "LacquerBlack": mi("MI_Hiat_LacquerBlack", "M_Hiat_Aged", {"Tint": (0.010, 0.0075, 0.007)},
                       {"Metallic": 0.0, "RoughMin": 0.18, "RoughMax": 0.42, "GrimeAmount": 0.25, "GrimeScale": 0.06, "Specular": 0.5}),
    "Pearl": mi("MI_Hiat_MotherOfPearl", "M_Hiat_Surface", {"BaseColor": (0.55, 0.53, 0.50), "SheenColor": (0.35, 0.48, 0.60)},
                {"SheenAmount": 0.55, "SheenPower": 2.5, "Roughness": 0.18, "Metallic": 0.0, "Specular": 0.6, "DetailAmount": 0.0}),
    "Gilt": MAT + "/MI_Hiat_GiltAged",
    # rosette lace with a scalloped, eyeleted border (hiat_p5_lace.py); the runner UVs are decimetres, Period 1.3 = 13 cm
    "Lace": mi("MI_Hiat_TableLace", "M_Hiat_Lace", {"Color": (0.56, 0.50, 0.40)},
               {"Roughness": 0.75, "Specular": 0.3, "Period": 1.3, "EdgeU": 2.42, "EndV": 14.1, "Thread": 1.0}),
    "Velvet": mi("MI_Hiat_VelvetOxblood", "M_Hiat_Surface", {"BaseColor": (0.035, 0.002, 0.005), "SheenColor": (0.12, 0.02, 0.03)},
                 {"SheenAmount": 0.9, "SheenPower": 3.5, "Roughness": 0.95, "Specular": 0.12, "DetailAmount": 0.0}),
    "Cord": MAT + "/MI_Hiat_GiltAged",
    "Tassel": mi("MI_Hiat_SilkGold", "M_Hiat_Surface", {"BaseColor": (0.40, 0.27, 0.09), "SheenColor": (0.75, 0.55, 0.25)},
                 {"SheenAmount": 0.5, "SheenPower": 2.5, "Roughness": 0.4, "Specular": 0.35, "Metallic": 0.0, "DetailAmount": 0.0}),
}
# head seat: near-black velvet with a wine undertone. The neutral black (sheen 0.05, Specular 0.12) read grey-beige in
# the window sun at 11:00.
VELVET_BLACK = mi("MI_Hiat_VelvetBlack", "M_Hiat_Surface", {"BaseColor": (0.0045, 0.0012, 0.0016), "SheenColor": (0.028, 0.008, 0.010)},
                  {"SheenAmount": 0.85, "SheenPower": 3.5, "Roughness": 0.95, "Specular": 0.06, "DetailAmount": 0.0})
# candle wax: the M5VFXVOL2 candle mesh has an empty material slot, so the candles drew the engine default (lavender-grey)
CANDLE_WAX = mi("MI_Hiat_CandleWax", "M_Hiat_Surface", {"BaseColor": (0.66, 0.58, 0.45), "SheenColor": (0.95, 0.80, 0.55)},
                {"SheenAmount": 0.3, "SheenPower": 2.0, "Roughness": 0.42, "Specular": 0.35, "DetailAmount": 0.0})

# ---------------------------------------------------------------- meshes
t_sm = import_fbx(SA + "OrientalTable.fbx", DEST, collision=True)
r_sm = import_fbx(SA + "TableRunner.fbx", DEST)
c_sm = import_fbx(SA + "FloorCushion.fbx", DEST)
rep["meshes"] = [m.get_path_name() for m in (t_sm, r_sm, c_sm)]
rep["missing_slots"] = assign_by_slot(t_sm, M) + assign_by_slot(r_sm, M) + assign_by_slot(c_sm, M)
info = json.load(open(SA + "OrientalTable.json"))
TOP = info["top_m"] * 100.0

# ---------------------------------------------------------------- clear: earlier runs, the wolf-leg table, its stand-ins
gone = []
for a in EAS.get_all_level_actors():
    tags = [str(t) for t in a.tags]
    lab = a.get_actor_label()
    if TAG in tags or "WolfTable" in str(a.get_folder_path()) or (lab == "Table_Candlestick" and "HIAT_LIGHT" in tags) \
            or (lab == "Crow_0" and "HIAT_PROPS" in tags):
        gone.append([lab, a.get_package().get_name()])
        EAS.destroy_actor(a)
rep["removed"] = len(gone)
by = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}


# ---------------------------------------------------------------- floor and the table
def floor_at(x, y):
    h = unreal.SystemLibrary.line_trace_single(world, V(x, y, 120.0), V(x, y, -80.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return t[4].z, (t[9].get_actor_label() if t[9] else "?")


legs = [floor_at(CX + dx, CY + dy) for dx, dy in ((112, 25), (112, -25), (0, 66), (0, -66), (-112, 25), (-112, -25))]
fz = [z for z, l in [h for h in legs if h] if -30.0 < z < 20.0]
FZ = max(fz) if fz else 0.0
rep["floor"] = [round(FZ, 2), sorted(set(l for z, l in [h for h in legs if h]))]
TOPW = FZ + TOP


def spawn(obj, loc, rot, label, folder, scale=None):
    a = EAS.spawn_actor_from_object(obj, loc, rot)
    a.set_actor_label(label)
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path(folder)
    if scale is not None:
        a.set_actor_scale3d(V(*scale))
    return a


table = spawn(t_sm, V(CX, CY, FZ), unreal.Rotator(0, 0, 0), "OrientalTable", FOLDER)
runner = spawn(r_sm, V(CX, CY, FZ), unreal.Rotator(0, 0, 0), "OrientalTable_Runner", FOLDER)
cush = []
slots = [str(s.get_editor_property("material_slot_name")) for s in c_sm.get_editor_property("static_materials")]
for i, s in enumerate(info["seats_ue"]):
    x, y = CX + s["x_cm"], CY + s["y_cm"]
    f = floor_at(x, y)
    z = f[0] if f and -30.0 < f[0] < 20.0 else FZ
    c = spawn(c_sm, V(x, y, z), unreal.Rotator(0, 0, s["yaw"]), "Cushion_%d%s" % (i, "_Head" if s["head"] else ""), FOLDER + "/Cushions")
    if s["head"] and "Velvet" in slots:
        c.static_mesh_component.set_material(slots.index("Velvet"), unreal.load_asset(VELVET_BLACK))
    cush.append(c)

# ---------------------------------------------------------------- the old still life: layout, spawn, settle
src = json.load(open(SA + "old_table_items.json"))
rows = []
for it in src:
    if it["cls"] != "StaticMeshActor":
        continue
    sm = unreal.load_asset(it["mesh"].split(".")[0])
    if sm is None:
        rep["warn"].append("missing mesh " + it["mesh"]); continue
    bb = sm.get_bounding_box()
    r = it["rot"]
    t = unreal.Transform(V(*it["loc"]), unreal.Rotator(r[0], r[1], r[2]), V(*it["scale"]))
    pts = [t.transform_location(V(x, y, z)) for x in (bb.min.x, bb.max.x) for y in (bb.min.y, bb.max.y) for z in (bb.min.z, bb.max.z)]
    row = dict(it)
    row["lo"] = [min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)]
    row["hi"] = [max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)]
    row["sm"] = sm
    rows.append(row)
L = DT["layout"](rows, TOP=TOP)
rep["groups"] = len(L["groups"]); rep["overlaps"] = L["overlaps"]
acts = []
row_by = {(r["f"], r["label"]): r for r in rows}
for it in L["items"]:
    row = row_by[(it["f"], it["label"])]
    x, y, z = it["loc"]
    folder = FOLDER + ("/Candles" if it["kind"] in ("candle", "candelabra") else "/Dressing")
    a = spawn(row["sm"], V(CX + x, CY + y, FZ + z), unreal.Rotator(*it["rot"]), "Dress_" + it["label"], folder, it["scale"])
    comp = a.static_mesh_component
    for k, mp in enumerate(it["mats"] or []):
        if mp:
            m = unreal.load_asset(mp.split(".")[0])
            if m:
                comp.set_material(k, m)
    if it["kind"] == "candle":
        for k in range(comp.get_num_materials()):
            if comp.get_material(k) is None:
                comp.set_material(k, unreal.load_asset(CANDLE_WAX))
    acts.append((it, a))


def tr(comp, z0, z1, x, y):
    """first hit of a vertical segment against one component: z or None"""
    fn = getattr(comp, "line_trace_component", None) or getattr(comp, "k2_line_trace_component", None)
    try:
        res = fn(V(x, y, z0), V(x, y, z1), True, False, False)
    except Exception as e:
        rep.setdefault("trace_err", str(e)); return None
    if not res:                                  # UE Python returns None when a bool UFUNCTION with outputs misses
        return None
    res = res if isinstance(res, tuple) else (res,)
    loc = next((v for v in res if isinstance(v, unreal.Vector)), None)
    return loc.z if loc is not None else None


tcomp, rcomp = table.static_mesh_component, runner.static_mesh_component
rep["trace_test"] = [tr(tcomp, TOPW + 30.0, TOPW - 30.0, CX + 40.0, CY + 40.0), tr(rcomp, TOPW + 30.0, TOPW - 30.0, CX + 40.0, CY), round(TOPW, 2)]
drops = []
for gi, g in enumerate(L["groups"]):
    mem = [a for it, a in acts if it["group"] == gi]
    if g["droop"]:
        drops.append([gi, "droop", None]); continue
    best = None
    for it, a in acts:
        if it["group"] != gi or it["kind"] == "candle":
            continue
        o, e = a.get_actor_bounds(False)
        if e.x < 0.4 and e.y < 0.4:
            continue
        c = a.static_mesh_component
        for i in range(5):
            for j in range(5):
                x = o.x + e.x * 0.9 * (i / 2.0 - 1.0)
                y = o.y + e.y * 0.9 * (j / 2.0 - 1.0)
                b = tr(c, TOPW - 12.0, TOPW + 80.0, x, y)            # underside of this thing
                if b is None:
                    b = tr(c, TOPW + 120.0, TOPW - 12.0, x, y)       # thin things: its top face
                if b is None:
                    continue
                s = [h for h in (tr(tcomp, TOPW + 30.0, TOPW - 30.0, x, y), tr(rcomp, TOPW + 30.0, TOPW - 30.0, x, y)) if h is not None]
                if not s:
                    continue
                d = max(s) - b
                best = d if best is None else max(best, d)
    if best is None or abs(best) > 15.0:
        drops.append([gi, "kept", None if best is None else round(best, 2)]); continue
    for a in mem:
        l = a.get_actor_location()
        a.set_actor_location(V(l.x, l.y, l.z + best), False, False)
    drops.append([gi, "drop", round(best, 2)])
rep["drops"] = drops

# ---------------------------------------------------------------- candle flames, the practical, the crow
FLAME = unreal.EditorAssetLibrary.load_blueprint_class("/Game/Project/VFX/Candle/BP_CandleFlame")
per = {}
for it, a in acts:
    if it["kind"] == "candle":
        l = a.get_actor_location()
        per.setdefault(it["group"], []).append((l.z + DT["CANDLE_TOP"] * it["scale"][2], l.x, l.y, it["label"]))
centre_g = min(per, key=lambda gi: math.hypot(L["groups"][gi]["x"], L["groups"][gi]["y"]))
hero = by.get("FX_CandleFlame_Hero")
flames = []
for gi, lst in per.items():
    lst.sort(reverse=True)                     # tallest candle first: it keeps its light
    for k, (zt, x, y, lab) in enumerate(lst):
        loc = V(x, y, zt + 1.0)
        if gi == centre_g and k == 0 and hero:
            hero.modify(); hero.set_actor_location(loc, False, False); f = hero
            for comp in hero.get_components_by_class(unreal.SceneComponent):
                if comp.get_name() == "GlowCard":   # the glow shell reads as a glass egg round the flame (was in P1 lighting)
                    comp.modify(); comp.set_visibility(False)
        else:
            f = EAS.spawn_actor_from_class(FLAME, loc, unreal.Rotator(0, 0, 0))
            f.set_actor_label("FX_CandleFlame_T%02d" % (len(flames) + 1)); f.tags = [unreal.Name(TAG)]
            f.set_folder_path("Lighting/Bedroom/Candles/Table")
            for comp in f.get_components_by_class(unreal.SceneComponent):
                if comp.get_name() == "GlowCard" or (comp.get_name() == "FlameLight" and k > 0):
                    comp.modify(); comp.set_visibility(False)
        flames.append([f.get_actor_label(), round(loc.x, 1), round(loc.y, 1), round(loc.z, 1), k == 0])
rep["flames"] = flames
pr = by.get("Practical_TableCandles")
if pr:
    lst = per[centre_g]
    pr.modify()
    pr.set_actor_location(V(sum(v[1] for v in lst) / len(lst), sum(v[2] for v in lst) / len(lst), max(v[0] for v in lst) + 6.0), False, False)
    rep["practical"] = str(pr.get_actor_location())

# crow: on the runner at the open east end, facing down the table toward the head seat
boxes = [(g["x"], g["y"], g["hx"] + 2.0, g["hy"] + 2.0) for g in L["groups"] if not g["droop"]]
spot = None
for x in (112, 108, 104, 100, 96, 92):
    for y in (0, 6, -6, 12, -12):
        if all(abs(x - bx) > 11 + hx or abs(y - by_) > 6 + hy for bx, by_, hx, hy in boxes) and (x / 118.0) ** 2 + (y / 63.0) ** 2 < 1:
            spot = (x, y); break
    if spot:
        break
rep["crow_spot"] = spot
spot = spot or (112, 0)
crow = spawn(unreal.load_asset("/Game/AnimalVarietyPack/Crow/Meshes/SK_Crow"), V(CX + spot[0], CY + spot[1], TOPW + 0.16), unreal.Rotator(0, 0, 0), "Crow_0", "Creatures/Crows", (0.45, 0.45, 0.45))
sk = crow.skeletal_mesh_component
head = None
for i in range(sk.get_num_bones()):
    n = str(sk.get_bone_name(i))
    if "head" in n.lower():
        head = n; break
yaw = 180.0
if head:
    hp = sk.get_socket_location(head); cl = crow.get_actor_location()
    yaw = 180.0 - math.degrees(math.atan2(hp.y - cl.y, hp.x - cl.x))     # turn the head toward -X
crow.set_actor_rotation(unreal.Rotator(0, 0, yaw), False)
sk.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
d = unreal.SingleAnimationPlayData()
d.set_editor_property("anim_to_play", unreal.load_asset("/Game/AnimalVarietyPack/Crow/Animations/ANIM_Crow_IdleLookAround"))
d.set_editor_property("saved_looping", True); d.set_editor_property("saved_playing", True); d.set_editor_property("saved_position", 0.3)
sk.set_editor_property("animation_data", d)
rep["crow"] = [head, round(yaw, 1), str(crow.get_actor_location())]

# ---------------------------------------------------------------- save only what this run dirtied
post = dirty()
mine = [p for n, p in post.items() if n not in pre_dirty]
rep["saved_pkgs"] = sorted(n for n in post if n not in pre_dirty)      # names first: saving drops deleted packages
rep["saving"] = len(mine)
ok = LSU.save_packages(mine, True)
rep["saved_ok"] = ok
if ok:
    os.remove(PRE)
left = dirty()
rep["still_dirty_mine"] = [n for n in left if n not in pre_dirty]
files = []
for lab, pk in gone:
    fp = PROJ + "Content/" + pk[len("/Game/"):] + ".uasset"
    files.append([lab, pk, unreal.Paths.file_exists(fp)])
rep["removed_files_still_there"] = [f for f in files if f[2]]
rep["removed_pkgs"] = [pk for lab, pk in gone]
rep["placed"] = [[it["label"], it["group"], it["kind"]] + [round(v, 2) for v in (a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z)] for it, a in acts]
json.dump(rep, open(PROJ + "Saved/hiat_p5_table.json", "w"), indent=1)
print("HIAT_P5 trace_test=%s floor=%s groups=%d overlaps=%d removed=%d spawned=%d flames=%d crow=%s saved=%d ok=%s left=%d files_left=%d warn=%s trace_err=%s drops=%s" % (
    rep["trace_test"], rep["floor"], rep["groups"], len(rep["overlaps"]), len(gone), len(acts), len(flames), rep["crow"][:2], len(mine), ok,
    len(rep["still_dirty_mine"]), len(rep["removed_files_still_there"]), rep["warn"][:3], rep.get("trace_err"),
    [d for d in drops if d[1] != "drop"]))
