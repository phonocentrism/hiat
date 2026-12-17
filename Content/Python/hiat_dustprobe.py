import unreal
lines = []
for p in ("/Game/Project/VFX/Dust/M_DustMote", "/Game/Project/VFX/Dust/M_DustMoteGlint", "/Game/Project/VFX/Dust/MI_DustMoteGlint", "/Game/Project/VFX/Dust/M_RoomHaze", "/Game/Project/VFX/Dust/MI_RoomHaze"):
    m = unreal.load_asset(p)
    if not m: lines.append(p + " MISSING"); continue
    base = m
    if isinstance(m, unreal.MaterialInstance):
        base = m.get_base_material()
        sp = []
        for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(m): sp.append("%s=%.3f" % (n, unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(m, n)))
        lines.append(p + " MI parent=" + base.get_name() + " scalars: " + ", ".join(sp))
    try:
        lines.append(p + " blend=%s shading=%s lit_translucency=%s" % (base.get_editor_property("blend_mode"), base.get_editor_property("shading_model"), base.get_editor_property("translucency_lighting_mode")))
        sp = []
        for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(base): sp.append(str(n))
        lines.append("   params: " + ", ".join(sp))
    except Exception as e:
        lines.append(p + " ERR " + str(e))
for p in ("/Game/Project/VFX/Dust/NS_SunbeamDust", "/Game/Project/VFX/Dust/NS_RoomDustMotes"):
    s = unreal.load_asset(p)
    lines.append(p + " " + str(type(s).__name__))
    for prop in ("exposed_parameters", "emitter_handles", "warmup_time", "fixed_bounds"):
        try:
            v = s.get_editor_property(prop); lines.append("  %s=%s" % (prop, str(v)[:300]))
        except Exception as e:
            lines.append("  %s ERR %s" % (prop, str(e)[:80]))
print("DUST\n" + "\n".join(lines))
