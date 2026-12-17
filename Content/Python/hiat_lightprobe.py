# Audit lights, fog, post-process, sky and FX in the open level -> Saved/hiat_lightprobe.json
import unreal, json
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {"level": unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name(), "actors": []}
def g(o, p):
    try:
        v = o.get_editor_property(p)
        if isinstance(v, (int, float, bool, str)) or v is None: return v
        if isinstance(v, unreal.LinearColor): return [round(v.r,4), round(v.g,4), round(v.b,4)]
        if isinstance(v, unreal.Color): return [v.r, v.g, v.b]
        if hasattr(v, "get_path_name"): return v.get_path_name()
        return str(v)
    except Exception as e:
        return "ERR"
def vec(v): return [round(v.x,1), round(v.y,1), round(v.z,1)]
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    rec = None
    lc = a.get_component_by_class(unreal.LightComponent)
    if lc is not None:
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location()),
               "rot": [round(a.get_actor_rotation().roll,1), round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1)],
               "hidden_ed": a.is_hidden_ed(), "hidden_game": a.get_editor_property("hidden"), "visible": lc.is_visible() if hasattr(lc,"is_visible") else g(lc,"visible")}
        for p in ("intensity","intensity_units","light_color","use_temperature","temperature","attenuation_radius","source_radius","source_length","soft_source_radius",
                  "cast_shadows","volumetric_scattering_intensity","mobility","inner_cone_angle","outer_cone_angle","source_width","source_height","barn_door_angle",
                  "barn_door_length","ies_texture","use_ies_brightness","atmosphere_sun_light","enable_light_shaft_bloom","enable_light_shaft_occlusion",
                  "light_source_angle","forward_shading_priority","indirect_lighting_intensity","specular_scale","light_function_material","cast_volumetric_shadow","affects_world"):
            v = g(lc, p)
            if v != "ERR": rec[p] = v
    elif cn == "SkyLight":
        c = a.light_component
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path())}
        for p in ("intensity","real_time_capture","source_type","cubemap","lower_hemisphere_is_black","volumetric_scattering_intensity","mobility","light_color"):
            rec[p] = g(c, p)
    elif cn == "ExponentialHeightFog":
        c = a.component
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location()), "hidden_ed": a.is_hidden_ed()}
        for p in ("fog_density","fog_height_falloff","fog_inscattering_luminance","fog_max_opacity","start_distance","enable_volumetric_fog","volumetric_fog_scattering_distribution",
                  "volumetric_fog_albedo","volumetric_fog_extinction_scale","volumetric_fog_distance","volumetric_fog_start_distance","second_fog_data","directional_inscattering_luminance"):
            rec[p] = g(c, p)
    elif cn == "LocalFogVolume":
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location()), "scale": vec(a.get_actor_scale3d()), "hidden_ed": a.is_hidden_ed()}
        for p in ("radial_fog_extinction","height_fog_extinction","height_fog_falloff","height_fog_offset","fog_phase_g","fog_albedo","fog_emissive"):
            rec[p] = g(c, p)
    elif cn == "PostProcessVolume":
        s = a.settings
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location()), "scale": vec(a.get_actor_scale3d()),
               "unbound": a.get_editor_property("unbound"), "priority": a.get_editor_property("priority"), "enabled": a.get_editor_property("enabled"), "blend_weight": a.get_editor_property("blend_weight"), "overrides": {}}
        for p in dir(s):
            if p.startswith("override_"):
                try:
                    if s.get_editor_property(p):
                        k = p[len("override_"):]
                        rec["overrides"][k] = g(s, k)
                except Exception: pass
    elif "Niagara" in cn:
        c = a.get_component_by_class(unreal.NiagaraComponent)
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location()), "hidden_ed": a.is_hidden_ed(),
               "hidden_game": a.get_editor_property("hidden"), "asset": c.get_asset().get_path_name() if c and c.get_asset() else None, "auto_activate": g(c, "auto_activate") if c else None}
    elif "Sky" in cn or "Ultra" in cn or "Cloud" in cn or "Atmosphere" in cn or "Weather" in cn:
        rec = {"label": a.get_actor_label(), "class": cn, "folder": str(a.get_folder_path()), "loc": vec(a.get_actor_location())}
        for p in ("Time of Day","time_of_day","TimeOfDay","Sky Mode","sky_mode","Cloud Coverage","cloud_coverage","Fog","fog","Animate Time of Day","animate_time_of_day"):
            v = g(a, p)
            if v != "ERR": rec[p] = v
    if rec: out["actors"].append(rec)
open(unreal.Paths.project_saved_dir() + "hiat_lightprobe.json", "w").write(json.dumps(out, indent=1, default=str))
print("LIGHTPROBE", len(out["actors"]))
