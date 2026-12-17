# Place the level viewport camera from Saved/hiat_shot_spec.json without taking a shot. shot.ps1 runs this first and
# lets the view settle (auto exposure, volumetric fog and Lumen history) before hiat_shot2.py takes the shot.
import unreal, json
spec = json.load(open(unreal.Paths.project_saved_dir() + "hiat_shot_spec.json"))
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(*spec["loc"]), unreal.Rotator(*spec["rot"]))
print("SHOTCAM", spec["name"])