import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if "Fog" in cn or "PostProcess" in cn or "Niagara" in cn or "Volume" in cn:
        line = "%s | %s | %s | %s" % (a.get_actor_label(), cn, a.get_folder_path(), a.get_actor_location())
        try:
            if cn == "LocalFogVolume":
                c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
                line += " rad_ext=%s h_ext=%s scale=%s" % (c.get_editor_property("radial_fog_extinction"), c.get_editor_property("height_fog_extinction"), a.get_actor_scale3d())
            if cn == "ExponentialHeightFog":
                c = a.component
                line += " dens=%s falloff=%s volfog=%s ext=%s" % (c.get_editor_property("fog_density"), c.get_editor_property("fog_height_falloff"), c.get_editor_property("enable_volumetric_fog"), c.get_editor_property("volumetric_fog_extinction_scale"))
        except Exception as e:
            line += " ERR " + str(e)
        print(line)
