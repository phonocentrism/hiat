import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
ues.set_level_viewport_camera_info(unreal.Vector(930, 510, 165), unreal.Rotator(0, -3, 180))
unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "viewmode lit")
gb = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if unreal.Name("HIAT_GREYBOX") in a.tags]
m = gb[0].get_component_by_class(unreal.StaticMeshComponent).get_material(0) if gb else None
unreal.log("HIAT_CAM greybox=%d mat=%s" % (len(gb), m.get_path_name() if m else None))
