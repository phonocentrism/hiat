# Probe the chamber fireplace's firebox with line traces (complex collision) and write Saved/hiat_firebox.json:
# per-height depth profile through the centre, the opening's width at mid-height, the hearth floor and the opening top.
import unreal, json
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
fp = [a for a in eas.get_all_level_actors() if a.get_actor_label() == "Fireplace"]
fpy = fp[0].get_actor_location().y if fp else 890.6
CH = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ignore = [a for a in eas.get_all_level_actors() if a.get_actor_label() in ("FX_BeamDust", "Fire_Grate", "Fire_Fireback", "Fire_FirebackBase")]


def tr(s, e):
    h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(*s), unreal.Vector(*e), CH, True, ignore,
                                                unreal.DrawDebugTrace.NONE, True)
    if h is None:
        return None
    t = h.to_tuple()
    vecs = [v for v in t if isinstance(v, unreal.Vector)]
    acts = [v for v in t if isinstance(v, unreal.Actor)]
    p = vecs[1] if len(vecs) > 1 else vecs[0]
    return [round(p.x, 1), round(p.y, 1), round(p.z, 1), acts[0].get_actor_label() if acts else "?"]


rep = {"fireplace_y": round(fpy, 1), "depth_by_z": [], "width_at": {}, "floor": [], "top": []}
for z in range(5, 160, 10):
    rep["depth_by_z"].append([z, tr((1650, fpy, z), (2150, fpy, z))])
deep = [z for z, h in rep["depth_by_z"] if h and h[0] > 1840]
zmid = (min(deep) + max(deep)) / 2 if deep else 50
rep["opening_z"] = [min(deep), max(deep)] if deep else None
for y in range(int(fpy) - 110, int(fpy) + 111, 10):
    h = tr((1650, y, zmid), (2150, y, zmid))
    rep["width_at"][str(y)] = h[0] if h else None
for x in (1840, 1855, 1870):
    rep["floor"].append([x, tr((x, fpy, 140), (x, fpy, -60))])
    rep["top"].append([x, tr((x, fpy, 20), (x, fpy, 300))])
for y0, y1 in ((fpy, fpy - 200), (fpy, fpy + 200)):
    rep.setdefault("sides", []).append(tr((1860, y0, zmid), (1860, y1, zmid)))
open(unreal.Paths.project_saved_dir() + "hiat_firebox.json", "w").write(json.dumps(rep))
print("HIAT_FIREBOX_OK")
