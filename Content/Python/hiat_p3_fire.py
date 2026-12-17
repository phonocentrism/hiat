# Hiat fireplace fire: imports SourceArt/Fire/FireGrate.fbx (fire_grate.py in Blender), assigns the P3 materials and
# sets the basket into the firebox, which it finds with hiat_probe_firebox.py (line traces). The fireplace model's
# firebox is open at the back (the room's panelled wall showed through), so a sooty iron fireback plate closes it.
# Probed 17 Dec (1 cm traces): the mantel's stone surround ends at X 1867-1871; white marble reveals run back to a 7 cm
# white flange at X 1878.2 framing the open back (Y 846-944, up to Z 88.5) on the dado wall (X 1880); the room's
# skirting (front X 1877, top Z 21.75) runs across the bottom in front of the flange. So the fireback is two plates:
# one between the flange and the wall, edges tucked behind the flange, and a low one in front of the skirting.
# The ember practical light sits just inside the front bars, so the bars throw their shadows onto the hearth.
# Re-runnable. Needs hiat_p3_materials.py to have run.
import unreal, json, statistics
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(proj + "Content/Python/hiat_fbx.py").read())
exec(open(proj + "Content/Python/hiat_probe_firebox.py").read())
fb = json.load(open(unreal.Paths.project_saved_dir() + "hiat_firebox.json"))
GRATE_D, GRATE_W = 28.0, 56.0          # basket depth and width in cm (fire_grate.py, width 0.56 m)
rep = {"probe": {"opening_z": fb["opening_z"]}}

deep = [h for z, h in fb["depth_by_z"] if h and h[0] > 1840 and fb["opening_z"] and fb["opening_z"][0] <= z <= fb["opening_z"][0] + 40]
x_back = min(h[0] for h in deep) if deep else 1878.0
fronts = [h[0] for z, h in fb["depth_by_z"] if h and h[0] <= 1840]
x_front = statistics.median(fronts) if fronts else 1831.0
floors = [h[2] for x, h in fb["floor"] if h]
z_floor = statistics.median(floors) if floors else 0.0
# the open back of the firebox: the run of samples around the fireplace's centre where the trace reaches the back
samples = sorted((int(y), x) for y, x in fb["width_at"].items())
ys = [y for y, x in samples]
mid = min(range(len(ys)), key=lambda i: abs(ys[i] - fb["fireplace_y"]))
deep_ok = lambda i: samples[i][1] is not None and samples[i][1] >= x_back - 4.0
lo = hi = mid
while lo > 0 and deep_ok(lo - 1):
    lo -= 1
while hi < len(ys) - 1 and deep_ok(hi + 1):
    hi += 1
y_min, y_max = (ys[lo], ys[hi]) if deep_ok(mid) else (fb["fireplace_y"] - 45, fb["fireplace_y"] + 45)
width = (y_max - y_min) + 10.0          # sampled every 10 cm
scale = min(1.0, max(0.6, (width - 10.0) / (GRATE_W + 8.0)))
cx = x_back - 3.0 - GRATE_D / 2 * scale
cy = (y_min + y_max) / 2.0
rep["firebox"] = {"x_front": x_front, "x_back": x_back, "z_floor": z_floor, "y": [y_min, y_max], "width": width}
rep["place"] = {"loc": [round(cx, 1), round(cy, 1), round(z_floor, 1)], "scale": round(scale, 3)}

sm = import_fbx(proj + "SourceArt/Fire/FireGrate.fbx", "/Game/Hiat/Props/Fire")
rep["mesh"] = sm.get_path_name()
rep["missing_slots"] = assign_by_slot(sm, {
    "GrateIron": "/Game/Hiat/Materials/MI_Hiat_IronBlack", "Brass": "/Game/Hiat/Materials/MI_Hiat_BrassAged",
    "Coal": "/Game/Hiat/Materials/MI_Hiat_Embers", "Ash": "/Game/Hiat/Materials/MI_Hiat_AshGrey"})
act = place(sm, "Fire_Grate", "HIAT_PROPS", "Props", unreal.Vector(cx, cy, z_floor), unreal.Rotator(0, 0, 180), scale)
# fireback (see header). Runs of 1 cm traces: OPEN = reaches the wall, DEEP = past the stone surround (flange or wall).
x_wall = max(h[0] for z, h in fb["depth_by_z"] if h)
open_ok = lambda h: h is not None and h[0] >= x_wall - 0.5
deep_ok = lambda h: h is not None and h[0] >= x_wall - 2.5


def run_around(samples, c, ok):
    i0 = min(range(len(samples)), key=lambda i: abs(samples[i][0] - c))
    if not ok(samples[i0][1]):
        return None
    lo = hi = i0
    while lo > 0 and ok(samples[lo - 1][1]):
        lo -= 1
    while hi < len(samples) - 1 and ok(samples[hi + 1][1]):
        hi += 1
    return samples[lo][0], samples[hi][0]


ZM = 50.0                                   # above the skirting, below the opening's top
row = [(y, tr((1700, y, ZM), (1950, y, ZM))) for y in range(int(cy) - 80, int(cy) + 81)]
col = [(z, tr((1700, cy, z), (1950, cy, z))) for z in range(int(ZM), 170)]
low = [(z * 0.5, tr((1700, cy, z * 0.5), (1950, cy, z * 0.5))) for z in range(int(z_floor * 2) + 1, 120)]
y_rev, y_open = run_around(row, cy, deep_ok), run_around(row, cy, open_ok)
z_rev = next((z for z, h in col if not deep_ok(h)), None)
z_open = next((z for z, h in col if not open_ok(h)), None)
flange = [h[0] for y, h in row if deep_ok(h) and not open_ok(h)]
x_flange = min(flange) if flange else x_wall - 1.5
cube, soot = unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.load_asset("/Game/Hiat/Materials/MI_Hiat_SootBlack")


def plate(label, x0, x1, y0, y1, z0, z1):
    a = place(cube, label, "HIAT_PROPS", "Props", unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), unreal.Rotator(0, 0, 0),
              ((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0), soot)
    a.set_is_temporarily_hidden_in_editor(False)
    return {"x": [round(x0, 2), round(x1, 2)], "y": [round(y0, 1), round(y1, 1)], "z": [round(z0, 1), round(z1, 1)]}


if y_open and z_open:
    rep["fireback"] = plate("Fire_Fireback", x_flange + 0.6, x_wall - 0.4, y_open[0] - 3.0, y_open[1] + 3.0, z_floor, z_open + 2.5)
else:                                       # fallback: just in front of the wall over the 10 cm open-back run
    rep["fireback"] = plate("Fire_Fireback", x_wall - 1.4, x_wall - 0.4, y_min - 2.0, y_max + 2.0, z_floor, 90.0)
# the skirting crossing the opening's foot (anything solid in front of the flange at the centre line, low down)
skirt = [(z, h) for z, h in low if h and x_flange - 4.0 < h[0] < x_flange - 0.3]
if skirt and y_rev:
    x_sk, z_sk = min(h[0] for z, h in skirt), max(z for z, h in skirt)
    rep["fireback_base"] = plate("Fire_FirebackBase", x_sk - 0.7, x_sk - 0.2, y_rev[0] - 2.5, y_rev[1] + 2.5, z_floor, z_sk + 0.75)
rep["firebox_probe"] = {"x_wall": x_wall, "x_flange": x_flange, "y_reveal": y_rev, "y_open": y_open, "z_reveal": z_rev,
                        "z_open": z_open, "skirt": [x_sk, z_sk] if skirt and y_rev else None}
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Practical_FireplaceEmbers":
        a.modify()
        a.set_actor_location(unreal.Vector(cx - GRATE_D / 2 * scale + 4.0, cy, z_floor + 30.0 * scale), False, False)
        for c in a.get_components_by_class(unreal.PointLightComponent):
            c.modify()
            c.set_editor_property("intensity", 60.0)            # candelas: a bed of embers, not a blaze
            c.set_editor_property("source_radius", 16.0)
            c.set_editor_property("attenuation_radius", 450.0)
        l = a.get_actor_location(); rep["ember_light"] = [round(l.x, 1), round(l.y, 1), round(l.z, 1)]
print("HIAT_FIRE " + json.dumps(rep))
