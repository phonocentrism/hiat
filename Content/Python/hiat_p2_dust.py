# Hiat beam dust: imports SourceArt/FX/BeamDust.fbx (beam_dust.py) to /Game/Hiat/VFX and places FX_BeamDust at the
# chamber centre with MI_Hiat_BeamDust. Re-runnable. SunDir on the material instance is taken from the level's sun.
import unreal, json
TAG = "HIAT_FX"
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
FBX = proj + "SourceArt/FX/BeamDust.fbx"
DEST = "/Game/Hiat/VFX"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
rep = {}

unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 0")
task = unreal.AssetImportTask()
for k, v in (("filename", FBX), ("destination_path", DEST), ("automated", True), ("replace_existing", True), ("save", True)):
    task.set_editor_property(k, v)
ui = unreal.FbxImportUI()
for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
             ("import_animations", False), ("create_physics_asset", False)):
    ui.set_editor_property(k, v)
smd = ui.static_mesh_import_data
for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("import_uniform_scale", 100.0),
             ("generate_lightmap_u_vs", False), ("remove_degenerates", False)):
    try:
        smd.set_editor_property(k, v)
    except Exception as e:
        rep.setdefault("import_opt_err", []).append("%s: %s" % (k, e))
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 1")
paths = [str(x) for x in task.get_editor_property("imported_object_paths")]
rep["imported"] = paths
sm = unreal.load_asset(paths[0].split(".")[0]) if paths else None
if not sm:
    raise RuntimeError("HIAT_DUST no mesh imported")

bs = sme.get_lod_build_settings(sm, 0)
for k, v in (("remove_degenerates", False), ("generate_lightmap_u_vs", False), ("use_full_precision_u_vs", True),
             ("recompute_normals", False), ("recompute_tangents", False), ("distance_field_resolution_scale", 0.0)):
    try:
        bs.set_editor_property(k, v)
    except Exception as e:
        rep.setdefault("build_opt_err", []).append("%s: %s" % (k, e))
sme.set_lod_build_settings(sm, 0, bs)
sm.set_editor_property("positive_bounds_extension", unreal.Vector(25, 25, 25))
sm.set_editor_property("negative_bounds_extension", unreal.Vector(25, 25, 25))
mi = unreal.load_asset("/Game/Hiat/Materials/MI_Hiat_BeamDust")
sm.set_material(0, mi)
EAL.save_asset(sm.get_path_name())
rep["tris"] = sm.get_num_triangles(0)
b = sm.get_bounding_box(); rep["bounds"] = [[round(b.min.x), round(b.min.y), round(b.min.z)], [round(b.max.x), round(b.max.y), round(b.max.z)]]

# sun direction from the level's strongest directional light
best = None
for a in eas.get_all_level_actors():
    for c in a.get_components_by_class(unreal.DirectionalLightComponent):
        if c.is_visible() and (best is None or c.intensity > best.intensity):
            best = c
if best:
    f = best.get_forward_vector(); rep["sun"] = [round(f.x, 3), round(f.y, 3), round(f.z, 3), best.get_owner().get_actor_label()]
    MEL.set_material_instance_vector_parameter_value(mi, "SunDir", unreal.LinearColor(f.x, f.y, f.z, 0.0))
    EAL.save_asset(mi.get_path_name())

for a in eas.get_all_level_actors():
    if a.get_actor_label() == "FX_BeamDust" and TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
act = eas.spawn_actor_from_object(sm, unreal.Vector(1040.0, 895.0, 0.0), unreal.Rotator(0, 0, 0))
act.set_actor_label("FX_BeamDust"); act.tags = [unreal.Name(TAG)]; act.set_folder_path("FX/Dust")
c = act.get_component_by_class(unreal.StaticMeshComponent)
for k, v in (("cast_shadow", False), ("affect_distance_field_lighting", False), ("affect_dynamic_indirect_lighting", False),
             ("visible_in_ray_tracing", False), ("mobility", unreal.ComponentMobility.STATIC)):
    try:
        c.set_editor_property(k, v)
    except Exception as e:
        rep.setdefault("comp_err", []).append("%s: %s" % (k, e))
rep["actor"] = act.get_actor_label()
print("HIAT_DUST " + json.dumps(rep))
