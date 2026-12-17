import unreal, sys
# shots: list of (loc, rot(roll,pitch,yaw))
SHOTS = [((1040, 380, 170), (0, 2, 90)), ((400, 1350, 170), (0, 8, -35)), ((1700, 1300, 600), (0, -25, -140))]
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
import os
k = int(open(unreal.Paths.project_saved_dir()+"hiat_shot_k.txt").read().strip())
loc, rot = SHOTS[k]
ues.set_level_viewport_camera_info(unreal.Vector(*loc), unreal.Rotator(*rot))
w = ues.get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "viewmode lit")
unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "hiat_room_%d.png" % k)
print("SHOT", k)
