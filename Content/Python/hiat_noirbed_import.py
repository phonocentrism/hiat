# Hiat: import SourceArt/Bed/<ver>/NoirBed.fbx into /Game/Hiat/Props/Bed and assign the noir materials.
import unreal, json
VER = open(unreal.Paths.project_saved_dir() + "hiat_noirbed_ver.txt").read().strip()
FBX = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Bed/%s/NoirBed.fbx" % VER
DEST = "/Game/Hiat/Props/Bed"
EAL = unreal.EditorAssetLibrary
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 0")
task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
ui = unreal.FbxImportUI()
for k, val in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False),
               ("import_textures", False), ("import_animations", False), ("create_physics_asset", False)):
    ui.set_editor_property(k, val)
smd = ui.static_mesh_import_data
smd.set_editor_property("combine_meshes", False)
smd.set_editor_property("auto_generate_collision", False)
smd.set_editor_property("import_uniform_scale", 100.0)   # Blender metres -> UE centimetres
smd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 1")
imported = [str(p) for p in task.get_editor_property("imported_object_paths")]

MATS = {n: unreal.load_asset("/Game/Hiat/Materials/MI_NoirBed_" + n) for n in
        ("Ebony", "Brass", "Inlay", "Velvet", "Lace", "Tulle", "SilkBlack", "SatinOxblood",
         "Rosewood", "Satinwood", "Teak", "Mirror", "Nacre", "Obsidian") if EAL.does_asset_exist("/Game/Hiat/Materials/MI_NoirBed_" + n)}
sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
report = {"fbx": FBX, "imported": imported, "meshes": {}}
for part in ("Frame", "Bedding", "Drapes"):
    p = DEST + "/NoirBed_SM_NoirBed_" + part
    sm = unreal.load_asset(p)
    if not sm:
        report["meshes"][part] = None; continue
    slots = []
    for i, s in enumerate(sm.static_materials):
        n = str(s.material_slot_name)
        key = next((k for k in MATS if n.lower().startswith(k.lower())), None)
        if key: sm.set_material(i, MATS[key])
        slots.append([n, key])
    has_ucx = sme.get_simple_collision_count(sm) > 0      # v7 ships UCX_ boxes sized for the player capsule: keep them
    report.setdefault("ucx", {})[part] = sme.get_simple_collision_count(sm)
    report.setdefault("sockets", {})[part] = [str(s.socket_name) for s in sm.get_sockets_by_tag("")]   # "sockets" is protected in UE 5.9
    if part == "Bedding" and not has_ucx:
        sme.remove_collisions(sm)
        sme.add_simple_collisions(sm, unreal.ScriptingCollisionShapeType.BOX)
    if part == "Drapes":  # veils never block the player
        try:
            sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        except Exception as e:
            unreal.log_warning("HIAT drapes collision flag: %s" % e)
    if part == "Frame" and has_ucx:
        try:
            sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        except Exception as e:
            unreal.log_warning("HIAT frame collision flag: %s" % e)
    if part == "Frame" and not has_ucx:   # v3 frame carries the built-in seat: per-poly collision so the seat can be reached
        sme.remove_collisions(sm)
        try:
            sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as e:
            unreal.log_warning("HIAT complex-as-simple failed: %s" % e)
    b = sm.get_bounding_box()
    report["meshes"][part] = {"slots": slots, "min": [b.min.x, b.min.y, b.min.z], "max": [b.max.x, b.max.y, b.max.z]}
    if part == "Frame":
        try:
            ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True); sm.set_editor_property("nanite_settings", ns)
        except Exception as e:
            unreal.log_warning("HIAT nanite: %s" % e)
    EAL.save_asset(p)
open(unreal.Paths.project_saved_dir() + "hiat_noirbed_import.json", "w").write(json.dumps(report, indent=1))
print("HIAT_NOIRBED_IMPORT", json.dumps(report))
