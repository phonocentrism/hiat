# Remove the v2 kneeler bench (v3 builds the seat into the frame). Run after hiat_p1_props.py has respawned the bed.
import unreal
p = "/Game/Hiat/Props/Bed/NoirBed_SM_NoirBed_Bench"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
left = [a.get_actor_label() for a in eas.get_all_level_actors() if a.get_actor_label().startswith("NoirBed_Bench")]
for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith("NoirBed_Bench"):
        eas.destroy_actor(a)
ok = unreal.EditorAssetLibrary.delete_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else "absent"
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("HIAT_BENCH_CLEANUP actors_removed=%s asset_deleted=%s" % (left, ok))
