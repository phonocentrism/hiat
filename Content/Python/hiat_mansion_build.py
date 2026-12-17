# Hiat House grey-box blockout (re-runnable). Builds /Game/Hiat/Maps/L_Hiat_Mansion_Blockout from
# SourceArt/Mansion/mansion_plan.json (written by SourceArt/Mansion/mansion_plan.py). L_Hiat is not touched:
# the chamber here sits on the same coordinates as the real room (interior X 200-1880, Y 250-1540, Z 0-900).
import unreal, json
MAP = "/Game/Hiat/Maps/L_Hiat_Mansion_Blockout"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
TAG = "HIAT_MANSION"
LABEL_ROT = (0.0, 90.0, 90.0)          # roll, pitch, yaw: text lies flat, reads with north (-Y) up in a top view
LABEL_ROT_TURNED = (0.0, 90.0, 0.0)    # for labels in narrow north-south rooms
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
plan = json.load(open(proj + "SourceArt/Mansion/mansion_plan.json"))
EAL = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
report = {"errors": []}

dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()] + \
        [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
if dirty:
    raise RuntimeError("HIAT_MANSION_ABORT dirty packages: %s" % dirty)

if EAL.does_asset_exist(MAP):
    les.load_level(MAP); report["level"] = "loaded"
else:
    ok = les.new_level_from_template(MAP, TEMPLATE); report["level"] = "created" if ok else "create_failed"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
report["world"] = world.get_path_name()

# template actors: drop the template floor (the blockout brings its own ground), aim the sun like L_Hiat at 11:00
report["template"] = []
for a in eas.get_all_level_actors():
    if a.actor_has_tag(TAG):
        continue
    report["template"].append(a.get_class().get_name() + ":" + a.get_actor_label())
    if isinstance(a, unreal.StaticMeshActor):
        eas.destroy_actor(a)
    elif isinstance(a, unreal.DirectionalLight):
        a.set_actor_rotation(unreal.Rotator(0.0, -36.5, -108.8), False)
    elif isinstance(a, unreal.PlayerStart):
        a.set_actor_location_and_rotation(unreal.Vector(3700, -2400, -20), unreal.Rotator(0, 0, 90), False, False)

old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)]
for a in old:
    eas.destroy_actor(a)
report["removed"] = len(old)

CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
CYL = unreal.load_asset("/Engine/BasicShapes/Cylinder")
SPH = unreal.load_asset("/Engine/BasicShapes/Sphere")
GABLE = unreal.load_asset("/Game/Hiat/Blockout/Meshes/BlockoutShapes_SM_BO_Gable")
PYR = unreal.load_asset("/Game/Hiat/Blockout/Meshes/BlockoutShapes_SM_BO_Pyramid")
_mats = {}
def mat(key):
    if key not in _mats:
        _mats[key] = unreal.load_asset("/Game/Hiat/Blockout/Materials/MI_BO_" + key)
        if not _mats[key]:
            report["errors"].append("missing material " + key)
    return _mats[key]

count = {"n": 0}
def spawn(mesh, name, folder, loc, scale, key, tags, rot=(0.0, 0.0, 0.0), collide=True):
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(*loc), unreal.Rotator(*rot))
    if not a:
        report["errors"].append("spawn failed " + name); return None
    count["n"] += 1
    a.set_actor_label("%s_%04d" % (name, count["n"]))
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.set_folder_path(folder)
    a.tags = [unreal.Name(TAG)] + [unreal.Name(t) for t in tags]
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    c.set_material(0, mat(key))
    if not collide:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a

with unreal.ScopedSlowTask(len(plan["boxes"]) + 80, "Hiat House blockout") as task:
    for b in plan["boxes"]:
        task.enter_progress_frame(1)
        (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
        spawn(CUBE, b["n"], b["f"], ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0),
              ((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0), b["m"], b.get("t", []))
    for p in plan["prisms"]:
        (x0, y0, z0), (x1, y1, z1) = p["min"], p["max"]
        loc = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0)
        if p["ridge"] == "x":
            spawn(GABLE, p["n"], "Mansion/Roofs", loc, ((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0), p["m"], ["roof"])
        else:
            spawn(GABLE, p["n"], "Mansion/Roofs", loc, ((y1 - y0) / 100.0, (x1 - x0) / 100.0, (z1 - z0) / 100.0), p["m"], ["roof"], rot=(0.0, 0.0, 90.0))
    for p in plan["pyramids"]:
        (x0, y0, z0), (x1, y1, z1) = p["min"], p["max"]
        spawn(PYR, p["n"], "Mansion/Tower", ((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0),
              ((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0), p["m"], ["roof"])
    for t in plan["trees"]:
        x, y, z, r, h = t["trunk"]
        spawn(CYL, t["n"] + "_Trunk", "Site/Tree", (x, y, z + h / 2.0), (2 * r / 100.0, 2 * r / 100.0, h / 100.0), "trunk", ["site"])
        x, y, z, rh, rv = t["canopy"]
        spawn(SPH, t["n"] + "_Canopy", "Site/Tree", (x, y, z), (2 * rh / 100.0, 2 * rh / 100.0, 2 * rv / 100.0), "canopy", ["site"], collide=False)
    for i, l in enumerate(plan["labels"]):
        a = eas.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*l["pos"]),
                                       unreal.Rotator(*(LABEL_ROT_TURNED if l.get("rot") else LABEL_ROT)))
        a.set_actor_label("Label_%s_%02d" % (l["lv"], i))
        a.set_folder_path("Labels/" + l["lv"])
        a.tags = [unreal.Name(TAG), unreal.Name("label"), unreal.Name(l["lv"])]
        tr = a.get_component_by_class(unreal.TextRenderComponent)
        tr.set_text(unreal.Text(l["text"]))
        tr.set_world_size(float(l["size"]))
        tr.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        tr.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
        light = l["text"].startswith("THE CHAMBER")
        tr.set_text_render_color(unreal.Color(r=235, g=225, b=210, a=255) if light else unreal.Color(r=22, g=20, b=18, a=255))
        count["n"] += 1

# blockout post process: auto exposure biased down so the grey values read, no lens-flare ghosts, light bloom
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
ppv.set_actor_label("PP_Blockout")
ppv.set_folder_path("Lighting")
ppv.tags = [unreal.Name(TAG)]
ppv.set_editor_property("unbound", True)
pps = ppv.get_editor_property("settings")
for k, v in (("override_auto_exposure_bias", True), ("auto_exposure_bias", -1.2),
             ("override_lens_flare_intensity", True), ("lens_flare_intensity", 0.0),
             ("override_bloom_intensity", True), ("bloom_intensity", 0.25),
             ("override_vignette_intensity", True), ("vignette_intensity", 0.2)):
    pps.set_editor_property(k, v)
ppv.set_editor_property("settings", pps)
count["n"] += 1

report["spawned"] = count["n"]
report["saved"] = les.save_current_level()
report["dirty_after"] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()] + \
                        [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
open(unreal.Paths.project_saved_dir() + "hiat_mansion_build.json", "w").write(json.dumps(report, indent=1))
print("HIAT_MANSION_BUILD " + json.dumps(report))
