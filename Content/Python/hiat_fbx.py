# Shared FBX import for the Hiat build scripts. Use: exec(open(<Content/Python>/hiat_fbx.py).read()) then import_fbx(...).
# Legacy FBX importer (Interchange off for the call), Blender metres -> cm via import_uniform_scale 100,
# normals and vertex colours imported, no lightmap UVs, no collision.
import unreal


def import_fbx(fbx, dest, collision=False):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        task = unreal.AssetImportTask()
        for k, v in (("filename", fbx), ("destination_path", dest), ("automated", True), ("replace_existing", True), ("save", True)):
            task.set_editor_property(k, v)
        ui = unreal.FbxImportUI()
        for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                     ("import_animations", False), ("create_physics_asset", False)):
            ui.set_editor_property(k, v)
        smd = ui.static_mesh_import_data
        for k, v in (("combine_meshes", True), ("auto_generate_collision", collision), ("import_uniform_scale", 100.0),
                     ("generate_lightmap_u_vs", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                     ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)):
            try:
                smd.set_editor_property(k, v)
            except Exception as e:
                unreal.log_warning("hiat_fbx option %s: %s" % (k, e))
        task.set_editor_property("options", ui)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    finally:
        unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 1")
    paths = [str(x) for x in task.get_editor_property("imported_object_paths")]
    meshes = [unreal.load_asset(p.split(".")[0]) for p in paths]
    meshes = [m for m in meshes if isinstance(m, unreal.StaticMesh)]
    if not meshes:
        raise RuntimeError("hiat_fbx: nothing imported from " + fbx)
    return meshes[0]


def assign_by_slot(sm, table):
    """table: slot name -> material asset path. Returns the slots it could not match."""
    missing = []
    for i, slot in enumerate(sm.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        base = name.split("_")[0] if name not in table else name
        path = table.get(name) or table.get(base)
        if path:
            sm.set_material(i, unreal.load_asset(path))
        else:
            missing.append(name)
    unreal.EditorAssetLibrary.save_asset(sm.get_path_name())
    return missing


def place(sm, label, tag, folder, loc, rot=unreal.Rotator(0, 0, 0), scale=1.0, material=None):
    """Spawn or move (persistently: modify() first) the actor with this label and tag. scale: number or (x, y, z);
    material: optional override for slot 0 (per-actor, the mesh asset is untouched)."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    act = None
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label and tag in [str(t) for t in a.tags]:
            act = a
            break
    if act is None:
        act = eas.spawn_actor_from_object(sm, loc, rot)
        act.set_actor_label(label); act.tags = [unreal.Name(tag)]
    act.modify()
    c = act.get_component_by_class(unreal.StaticMeshComponent)
    c.modify()
    c.set_static_mesh(sm)
    if material:
        c.set_material(0, material)
    act.set_actor_location_and_rotation(loc, rot, False, False)
    sc = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    act.set_actor_scale3d(unreal.Vector(*sc))
    act.set_folder_path(folder)
    return act
