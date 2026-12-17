# Screenshot from a camera spec in Saved/hiat_shot_spec.json: {"name":..., "loc":[x,y,z], "rot":[roll,pitch,yaw], "w":1600, "h":900, "fov":90}
import unreal, json
spec = json.load(open(unreal.Paths.project_saved_dir() + "hiat_shot_spec.json"))
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
ues.set_level_viewport_camera_info(unreal.Vector(*spec["loc"]), unreal.Rotator(*spec["rot"]))
w = ues.get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "viewmode lit")
unreal.AutomationLibrary.take_high_res_screenshot(spec.get("w", 1600), spec.get("h", 900), spec["name"] + ".png")
print("SHOT2", spec["name"])
