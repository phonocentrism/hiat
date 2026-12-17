"""Read-only survey of FirstPersonMap: actor classes, outliner folders, lights/env/tree with transforms.
Saves the current level first, loads FirstPersonMap, writes Saved/hiat_old_survey.json."""
import json, os, collections
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.save_all_dirty_levels()
les.load_level("/Game/FirstPerson/Maps/FirstPersonMap")
acts = eas.get_all_level_actors()
cls = collections.Counter(a.get_class().get_name() for a in acts)
folders = collections.Counter(str(a.get_folder_path()) for a in acts)
KEYS = ("Light", "Fog", "Sky", "PostProcess", "Ultra", "UDS", "Atmo", "Exponential", "Volume", "Niagara", "Reflection")
env, tree, meshes = [], [], collections.Counter()
for a in acts:
    c = a.get_class().get_name(); lbl = a.get_actor_label(); f = str(a.get_folder_path())
    t = a.get_actor_transform()
    rec = {"label": lbl, "class": c, "folder": f, "loc": [round(v) for v in (t.translation.x, t.translation.y, t.translation.z)],
           "rot": [round(t.rotation.rotator().yaw), round(t.rotation.rotator().pitch)], "scale": round(t.scale3d.x, 2)}
    if any(k in c for k in KEYS) or any(k.lower() in lbl.lower() for k in ("light", "sun", "sky", "fog", "atmo", "lamp", "candle")):
        env.append(rec)
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    mp = smc.static_mesh.get_path_name() if smc and smc.static_mesh else ""
    if "Foliage/Tree" in mp or "tree" in lbl.lower() or "Tree" in f:
        rec["mesh"] = mp; tree.append(rec)
    if mp:
        meshes["/".join(mp.split("/")[:5])] += 1
o, d = unreal.Vector(), unreal.Vector()
out = {"count": len(acts), "classes": cls.most_common(40), "folders": folders.most_common(60),
       "env": env, "tree": tree, "mesh_dirs": meshes.most_common(40)}
p = os.path.join(unreal.Paths.project_saved_dir(), "hiat_old_survey.json")
json.dump(out, open(p, "w"), indent=1)
unreal.log("HIAT_SURVEY %d actors, env %d, tree %d" % (len(acts), len(env), len(tree)))
