# Hiat P5: M_Hiat_Lace, the procedural lace of the oriental table's runner. Re-runnable; hiat_p5_table.py runs it
# before it makes MI_Hiat_TableLace. M_Hiat_Veil's dithered sine motif read as grey knit at table distance, so this
# master draws real lace shapes with crisp edges.
# Runner UVs are decimetres (U across the runner, V along it; the legacy FBX import flips V, undone in the shader).
# Per lattice cell (Period dm): a solid boss, eight cloth-stitch petals split by open veins, a ring with sixteen
# picots, brides to the next rosettes and a fine net in the corners. A solid border pierced by eyelets runs along both
# long edges (|U| > EdgeU) and both ends (|V| > EndV), under the scallops modelled in oriental_table.py.
# Masked and two-sided; coverage is anti-aliased with fwidth and dithered (as in M_Hiat_Veil) so TSR softens the edges.
import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Materials"
NAME = "M_Hiat_Lace"

LACE_HLSL = """
float2 q = float2(UV.x, 1.0 - UV.y);
float2 p = q / Period;
float aa = max(length(fwidth(p)), 1e-4);
float2 c = frac(p) - 0.5;
float r = length(c);
float a = atan2(c.y, c.x + 1e-6);
float tw = Thread;
float d = r - 0.06;
float arc = abs(frac(a * 1.2732395 + 0.5) - 0.5) * 0.7853982 * r;
float t = saturate((r - 0.085) / 0.215);
float pw = 0.3 * sin(3.1415927 * t) * 0.7853982 * r;
float dp = max(max(0.085 - r, r - 0.30), arc - pw);
float dv = max(max(0.115 - r, r - 0.255), arc - 0.010 * tw);
d = min(d, max(dp, -dv));
d = min(d, abs(r - 0.335) - 0.016 * tw);
float s16 = abs(frac(a * 2.5464791 + 0.5) - 0.5) * 0.3926991 * r;
d = min(d, length(float2(r - 0.37, s16)) - 0.018 * tw);
d = min(d, max(abs(c.y) - 0.011 * tw, 0.35 - abs(c.x)));
d = min(d, max(abs(c.x) - 0.011 * tw, 0.35 - abs(c.y)));
float n1 = abs(frac((c.x + c.y) * 5.0 + 0.5) - 0.5) * 0.1414214;
float n2 = abs(frac((c.x - c.y) * 5.0 + 0.5) - 0.5) * 0.1414214;
d = min(d, max(min(n1, n2) - 0.008 * tw, 0.385 - r));
float cov = saturate(0.5 - d / aa);
float aad = aa * Period;
float db = min(EdgeU - abs(q.x), EndV - abs(q.y));
float ey = (frac((q.y - 0.35) / 0.7 + 0.5) - 0.5) * 0.7;
float ex = (frac((q.x - 0.325) / 0.65 + 0.5) - 0.5) * 0.65;
float dh = min(length(float2(abs(q.x) - EdgeU - 0.13, ey)), length(float2(abs(q.y) - EndV - 0.13, ex))) - 0.05;
float band = saturate(0.5 - db / aad);
return lerp(cov, saturate(0.5 + dh / aad), band);
"""
DITHER_HLSL = "return Alpha - InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8) + 0.499;"


def build_lace_master():
    path = DIR + "/" + NAME
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.5)

    def X(cls, x, y, **props):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def S(name, val, x, y):
        return X(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=val)

    def custom(code, desc, names, x, y):
        e = X(unreal.MaterialExpressionCustom, x, y)
        e.set_editor_property("code", code)
        e.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        e.set_editor_property("description", desc)
        ins = []
        for n in names:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", n)
            ins.append(ci)
        e.set_editor_property("inputs", ins)
        return e

    col = X(unreal.MaterialExpressionVectorParameter, -600, -300, parameter_name="Color",
            default_value=unreal.LinearColor(0.56, 0.50, 0.40, 1.0))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(S("Roughness", 0.75, -600, -120), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(S("Specular", 0.3, -600, -20), "", unreal.MaterialProperty.MP_SPECULAR)

    lace = custom(LACE_HLSL, "LaceCoverage", ["UV", "Period", "EdgeU", "EndV", "Thread"], -700, 200)
    MEL.connect_material_expressions(X(unreal.MaterialExpressionTextureCoordinate, -1100, 150), "", lace, "UV")
    MEL.connect_material_expressions(S("Period", 1.3, -1100, 250), "", lace, "Period")
    MEL.connect_material_expressions(S("EdgeU", 2.42, -1100, 350), "", lace, "EdgeU")
    MEL.connect_material_expressions(S("EndV", 14.1, -1100, 450), "", lace, "EndV")
    MEL.connect_material_expressions(S("Thread", 1.0, -1100, 550), "", lace, "Thread")
    dit = custom(DITHER_HLSL, "DitherAlpha", ["Alpha"], -350, 200)
    MEL.connect_material_expressions(lace, "", dit, "Alpha")
    MEL.connect_material_property(dit, "", unreal.MaterialProperty.MP_OPACITY_MASK)

    MEL.recompile_material(m)
    EAL.save_asset(path, only_if_is_dirty=False)
    return m


LACE_MASTER = build_lace_master()
