# Hiat light shafts: the sky's sun and moon (Ultra Dynamic Sky's "Sun" and "Moon" directional lights) cast shadow-map
# (CSM) shadows instead of ray-traced ones. Volumetric fog only gets its shadowing from shadow maps, so with ray-traced
# sun shadows (the project default, r.RayTracing.Shadows=True) the room haze was lit by the sun everywhere: a flat grey
# veil with no shafts. With CSM the walls shadow the haze and the windows throw real light shafts, which the beam dust
# (M_Hiat_BeamDust) sits inside. This is a per-instance setting on L_Hiat's sky only: the project setting and the old
# FirstPersonMap keep ray-traced sun shadows. Re-runnable; hiat_p1_lighting.py runs it at the end.
import unreal
_eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
_res = {}
for _a in _eas.get_all_level_actors():
    if _a.get_actor_label() != "Ultra_Dynamic_Sky":
        continue
    for _c in _a.get_components_by_class(unreal.DirectionalLightComponent):
        if _c.get_name() in ("Sun", "Moon"):
            _a.modify(); _c.modify()
            _c.set_editor_property("cast_raytraced_shadow", unreal.CastRayTracedShadow.DISABLED)
            _res[_c.get_name()] = str(_c.get_editor_property("cast_raytraced_shadow"))
print("HIAT_SUNSHAFTS " + str(_res))
