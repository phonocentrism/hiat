"""Hiat greybox work lighting (18:00 key: low sun through the west bays + chandelier + fire).
Goes into L_Hiat_Chamber_Lighting. Re-runnable: removes actors tagged HIAT_WORKLIGHT first.
Starting values from the lighting spec; P2 replaces this with the real per-hour rig."""
import unreal

MAP = "/Game/Hiat/Maps/L_Hiat_Chamber"
LVL = "L_Hiat_Chamber_Lighting"
TAG = unreal.Name("HIAT_WORKLIGHT")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or not world.get_path_name().startswith(MAP):
    les.load_level(MAP)
les.set_current_level_by_name(LVL)
for a in [a for a in eas.get_all_level_actors() if TAG in a.tags]:
    eas.destroy_actor(a)


def spawn(cls, label, loc=(0, 0, 0), rot=(0, 0, 0)):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(rot[0], rot[1], rot[2]))
    a.set_actor_label(label)
    a.set_folder_path("WorkLight")
    a.set_editor_property("tags", [TAG])
    return a


def kelvin(comp, k):
    comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)  # no baked-lighting "Preview" shadows
    comp.set_editor_property("use_temperature", True)
    comp.set_editor_property("temperature", k)


# Low sun 18:00: from west-south-west, 12 deg above horizon, through the west bays
sun = spawn(unreal.DirectionalLight, "WL_Sun_1800", (500, 490, 1200), (0, -12, -20))
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_editor_property("intensity", 20000.0)
kelvin(sc, 3500)
sc.set_editor_property("atmosphere_sun_light", True)
sc.set_editor_property("volumetric_scattering_intensity", 2.0)
sc.set_editor_property("cast_volumetric_shadow", True)

spawn(unreal.SkyAtmosphere, "WL_SkyAtmosphere")
sky = spawn(unreal.SkyLight, "WL_SkyLight", (500, 490, 1200))
skc = sky.get_component_by_class(unreal.SkyLightComponent)
skc.set_editor_property("real_time_capture", True)
skc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)

fog = spawn(unreal.ExponentialHeightFog, "WL_HeightFog", (500, 490, 0))
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property("enable_volumetric_fog", True)
fc.set_editor_property("fog_density", 0.002)

# Chandelier: 8 gas jets x 16 cd at 2,000 K, hoop at 2.7-2.9 m over the floor table
ch = spawn(unreal.PointLight, "WL_Chandelier", (560, 360, 285))
cc = ch.get_component_by_class(unreal.PointLightComponent)
cc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
cc.set_editor_property("intensity", 128.0)
cc.set_editor_property("attenuation_radius", 1500.0)
cc.set_editor_property("source_radius", 60.0)
kelvin(cc, 2000)

# Coal fire in the grate opening
fi = spawn(unreal.PointLight, "WL_Fire", (955, 450, 40))
fic = fi.get_component_by_class(unreal.PointLightComponent)
fic.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
fic.set_editor_property("intensity", 60.0)
fic.set_editor_property("attenuation_radius", 900.0)
fic.set_editor_property("source_radius", 30.0)
kelvin(fic, 1900)

# Post process: auto exposure clamped for an interior evening, Lumen tuned for a small room
ppv = spawn(unreal.PostProcessVolume, "WL_PostProcess")
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
for k, v in [("auto_exposure_min_brightness", 6.5), ("auto_exposure_max_brightness", 10.0),
             ("lumen_scene_detail", 2.0), ("lumen_final_gather_quality", 2.0),
             ("lumen_max_trace_distance", 2000.0)]:
    s.set_editor_property("override_" + k, True)
    s.set_editor_property(k, v)
ppv.set_editor_property("settings", s)

les.save_all_dirty_levels()
unreal.log("HIAT_WORKLIGHT placed")
