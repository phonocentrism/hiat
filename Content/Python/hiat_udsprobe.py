import unreal, json
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {}
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn not in ("Ultra_Dynamic_Sky_C", "BP_AtmosphereDirector_C", "BP_CandleFlame_C"): continue
    rec = {"class_path": a.get_class().get_path_name(), "props": {}, "components": []}
    for p in dir(a):
        if p.startswith("_"): continue
        try:
            v = a.get_editor_property(p)
        except Exception:
            continue
        if isinstance(v, (int, float, bool, str)):
            rec["props"][p] = v
        elif isinstance(v, (unreal.LinearColor, unreal.Vector, unreal.Rotator)):
            rec["props"][p] = str(v)
        elif hasattr(v, "get_path_name"):
            try: rec["props"][p] = v.get_path_name()
            except Exception: pass
    for c in a.get_components_by_class(unreal.ActorComponent):
        d = {"name": c.get_name(), "class": c.get_class().get_name()}
        if isinstance(c, unreal.SceneComponent):
            r = c.get_world_rotation(); l = c.get_world_location()
            d["wrot"] = [round(r.roll,2), round(r.pitch,2), round(r.yaw,2)]; d["wloc"] = [round(l.x), round(l.y), round(l.z)]
            d["visible"] = c.is_visible()
        if isinstance(c, unreal.LightComponentBase):
            try: d["intensity"] = c.get_editor_property("intensity")
            except Exception: pass
        rec["components"].append(d)
    out[a.get_actor_label()] = rec
open(unreal.Paths.project_saved_dir() + "hiat_udsprobe.json", "w").write(json.dumps(out, indent=1, default=str))
print("UDSPROBE", list(out.keys()))
