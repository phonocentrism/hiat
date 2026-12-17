# Thin the inherited room fog for the larger 9 m room; keep shafts readable.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Atmo_RoomDust":
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        c.set_editor_property("radial_fog_extinction", 0.012)
        c.set_editor_property("height_fog_extinction", 0.12)
        a.set_actor_location(unreal.Vector(1040, 895, 420), False, False)
        a.set_actor_scale3d(unreal.Vector(9.0, 7.0, 4.6))
        print("FOG tuned")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
