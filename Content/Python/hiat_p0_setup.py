"""Hiat P0: create the /Game/Hiat content tree and the L_Hiat_Chamber map with
discipline sublevels. Safe to re-run: existing assets are left alone.
Run headless:
  UnrealEditor-Cmd.exe Hiat.uproject -ExecutePythonScript=<this file> -unattended -nosplash
"""
import json
import os
import unreal

ROOT = "/Game/Hiat"
FOLDERS = ["Maps", "Maps/Instances", "Blockout", "Architecture", "Props", "Painting",
           "Painting/Layers", "Creatures", "Foliage", "Lighting", "Materials",
           "Materials/Functions", "Core", "Data", "VFX", "Audio", "UI"]
MAP = ROOT + "/Maps/L_Hiat_Chamber"
SUBLEVELS = ["Geo", "Lighting", "Dressing", "Gameplay", "Audio"]

eal = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
report = {"created": [], "existing": [], "errors": []}


def note(kind, item):
    report[kind].append(item)
    unreal.log("HIAT_P0 %s %s" % (kind, item))


for f in FOLDERS:
    path = ROOT + "/" + f
    if eal.does_directory_exist(path):
        note("existing", path)
    elif eal.make_directory(path):
        note("created", path)
    else:
        note("errors", "dir " + path)

sub_paths = [MAP + "_" + s for s in SUBLEVELS]
for p in [MAP] + sub_paths:
    if eal.does_asset_exist(p):
        note("existing", p)
        continue
    if les.new_level(p, False):  # False = not World Partition
        les.save_current_level()
        note("created", p)
    else:
        note("errors", "level " + p)

if les.load_level(MAP):
    world = ues.get_editor_world()



    for p in sub_paths:
        try:
            unreal.EditorLevelUtils.add_level_to_world(world, p, unreal.LevelStreamingAlwaysLoaded)
            note("created", "sublevel " + p)
        except Exception as e:  # already added or failed
            note("errors", "sublevel %s: %s" % (p, e))
    # Player start at the east door, facing west down the entry axis (cm, origin NW inner corner, +X east, +Y south)
    starts = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
              if isinstance(a, unreal.PlayerStart)]
    if not starts:
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            unreal.PlayerStart, unreal.Vector(930, 510, 100), unreal.Rotator(0, 0, 180))
        note("created", "PlayerStart at door")
    les.save_all_dirty_levels()
else:
    note("errors", "could not load " + MAP)

out = os.path.join(unreal.Paths.project_saved_dir(), "hiat_p0_report.json")
with open(out, "w") as fh:
    json.dump(report, fh, indent=1)
unreal.log("HIAT_P0 done -> " + out)
