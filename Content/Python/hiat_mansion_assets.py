# Hiat House blockout assets (re-runnable): M_Hiat_Blockout grid master + MI_BO_* colours, and the unit roof shapes
# imported from SourceArt/Mansion/BlockoutShapes.fbx into /Game/Hiat/Blockout/Meshes.
import unreal, json
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Blockout/Materials"
MESH_DIR = "/Game/Hiat/Blockout/Meshes"
COLORS = {
    "wall": (0.60, 0.60, 0.58), "chamber": (0.40, 0.06, 0.09), "public": (0.68, 0.56, 0.38), "family": (0.44, 0.52, 0.66),
    "service": (0.48, 0.58, 0.42), "circ": (0.76, 0.74, 0.69), "stair": (0.64, 0.60, 0.53), "tower": (0.56, 0.47, 0.64),
    "glass": (0.52, 0.72, 0.76), "roof": (0.19, 0.19, 0.21), "ceiling": (0.78, 0.78, 0.76), "chimney": (0.42, 0.28, 0.23),
    "tower_wall": (0.52, 0.52, 0.50), "ground": (0.17, 0.22, 0.13), "paving": (0.52, 0.50, 0.45), "gravel": (0.58, 0.55, 0.48),
    "plinth": (0.33, 0.31, 0.29), "trunk": (0.16, 0.11, 0.08), "canopy": (0.08, 0.14, 0.07),
}
report = {}

def X(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def C(a, ao, b, bi): MEL.connect_material_expressions(a, ao, b, bi)
def sparam(m, n, v, x, y): return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)

p = DIR + "/M_Hiat_Blockout"
if EAL.does_asset_exist(p):
    m = unreal.load_asset(p); MEL.delete_all_material_expressions(m)
else:
    m = AT.create_asset("M_Hiat_Blockout", DIR, unreal.Material, unreal.MaterialFactoryNew())
col = X(m, unreal.MaterialExpressionVectorParameter, -700, -300, parameter_name="Color", default_value=unreal.LinearColor(0.6, 0.6, 0.6, 1))
wp = X(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
gs = sparam(m, "GridSize", 100.0, -1600, 150)
d1 = X(m, unreal.MaterialExpressionDivide, -1400, 0); C(wp, "", d1, "A"); C(gs, "", d1, "B")
f1 = X(m, unreal.MaterialExpressionFrac, -1250, 0); C(d1, "", f1, "")
q = X(m, unreal.MaterialExpressionConstant, -1600, 300, r=0.25)
gs4 = X(m, unreal.MaterialExpressionMultiply, -1400, 250); C(gs, "", gs4, "A"); C(q, "", gs4, "B")
d2 = X(m, unreal.MaterialExpressionDivide, -1400, 120); C(wp, "", d2, "A"); C(gs4, "", d2, "B")
f2 = X(m, unreal.MaterialExpressionFrac, -1250, 120); C(d2, "", f2, "")
nrm = X(m, unreal.MaterialExpressionVertexNormalWS, -1250, 300)
cu = X(m, unreal.MaterialExpressionCustom, -1000, 100)
cu.set_editor_property("code", "float3 w = step(0.5, 1.0 - abs(N));\n"
                               "float3 l = smoothstep(0.47, 0.5, abs(F - 0.5)) * w;\n"
                               "float3 l2 = smoothstep(0.455, 0.5, abs(F2 - 0.5)) * w;\n"
                               "return saturate(max(max(l.x, l.y), l.z) + 0.3 * max(max(l2.x, l2.y), l2.z));")
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
cu.set_editor_property("description", "GridLines")
ins = []
for n in ("F", "F2", "N"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins)
C(f1, "", cu, "F"); C(f2, "", cu, "F2"); C(nrm, "", cu, "N")
dark = sparam(m, "LineDarken", 0.55, -700, -120)
cd = X(m, unreal.MaterialExpressionMultiply, -500, -200); C(col, "", cd, "A"); C(dark, "", cd, "B")
lp = X(m, unreal.MaterialExpressionLinearInterpolate, -300, -150); C(col, "", lp, "A"); C(cd, "", lp, "B"); C(cu, "", lp, "Alpha")
MEL.connect_material_property(lp, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(sparam(m, "Roughness", 0.85, -300, 50), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(sparam(m, "Specular", 0.3, -300, 150), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_asset(p)

for key, c in COLORS.items():
    ip = DIR + "/MI_BO_" + key
    mi = unreal.load_asset(ip) if EAL.does_asset_exist(ip) else AT.create_asset("MI_BO_" + key, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, m)
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(c[0], c[1], c[2], 1.0))
    if key in ("ground", "gravel", "paving", "canopy", "trunk"):
        MEL.set_material_instance_scalar_parameter_value(mi, "LineDarken", 0.85)
    EAL.save_asset(ip)
report["materials"] = len(COLORS)

FBX = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Mansion/BlockoutShapes.fbx"
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 0")
task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", MESH_DIR)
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
smd.set_editor_property("import_uniform_scale", 100.0)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
unreal.SystemLibrary.execute_console_command(w, "Interchange.FeatureFlags.Import.FBX 1")
report["imported"] = [str(x) for x in task.get_editor_property("imported_object_paths")]
for path in report["imported"]:
    sm = unreal.load_asset(path.split(".")[0])
    if sm:
        b = sm.get_bounding_box()
        report[path] = [[round(b.min.x, 1), round(b.min.y, 1), round(b.min.z, 1)], [round(b.max.x, 1), round(b.max.y, 1), round(b.max.z, 1)]]
print("HIAT_MANSION_ASSETS " + json.dumps(report))
