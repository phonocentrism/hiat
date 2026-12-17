# Hiat: masters + instances for the noir bed. Re-runnable.
#  M_Hiat_Surface: opaque, two-sided, fresnel sheen (velvet/satin read), optional grain detail texture.
#  M_Hiat_Veil:    masked, two-sided, dithered sheer lace/tulle (board spec: no stacked translucency).
import unreal
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Materials"

def master(name):
    p = DIR + "/" + name
    if EAL.does_asset_exist(p):
        m = unreal.load_asset(p); MEL.delete_all_material_expressions(m); return m
    return AT.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())

def X(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def C(a, ao, b, bi): MEL.connect_material_expressions(a, ao, b, bi)
def vparam(m, n, v, x, y): return X(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=n, default_value=unreal.LinearColor(*v))
def sparam(m, n, v, x, y): return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)

# ---------------- M_Hiat_Surface
m = master("M_Hiat_Surface")
m.set_editor_property("two_sided", True)
base = vparam(m, "BaseColor", (0.02, 0.02, 0.02, 1), -1200, -300)
sheen = vparam(m, "SheenColor", (0.05, 0.05, 0.05, 1), -1200, -100)
fr = X(m, unreal.MaterialExpressionFresnel, -1200, 100, exponent=3.0, base_reflect_fraction=0.0)
fpow = sparam(m, "SheenPower", 3.0, -1450, 100)
C(fpow, "", fr, "ExponentIn")
famt = sparam(m, "SheenAmount", 0.5, -1200, 250)
fm = X(m, unreal.MaterialExpressionMultiply, -1000, 150); C(fr, "", fm, "A"); C(famt, "", fm, "B")
lp = X(m, unreal.MaterialExpressionLinearInterpolate, -800, -200); C(base, "", lp, "A"); C(sheen, "", lp, "B"); C(fm, "", lp, "Alpha")
tc = X(m, unreal.MaterialExpressionTextureCoordinate, -1450, 450)
dsc = sparam(m, "DetailScale", 1.0, -1450, 550)
tcm = X(m, unreal.MaterialExpressionMultiply, -1250, 450); C(tc, "", tcm, "A"); C(dsc, "", tcm, "B")
dt = X(m, unreal.MaterialExpressionTextureSampleParameter2D, -1050, 450, parameter_name="DetailTex",
       texture=unreal.load_asset("/Game/Megascans/Surfaces/Worn_Wooden_Planks_whnfbg3/T_Worn_Wooden_Planks_whnfbg3_4K_D"))
C(tcm, "", dt, "UVs")
d2 = X(m, unreal.MaterialExpressionMultiply, -800, 450); C(dt, "R", d2, "A")
two = X(m, unreal.MaterialExpressionConstant, -900, 600, r=2.2); C(two, "", d2, "B")
one = X(m, unreal.MaterialExpressionConstant, -800, 300, r=1.0)
damt = sparam(m, "DetailAmount", 0.0, -800, 650)
dl = X(m, unreal.MaterialExpressionLinearInterpolate, -600, 400); C(one, "", dl, "A"); C(d2, "", dl, "B"); C(damt, "", dl, "Alpha")
bc = X(m, unreal.MaterialExpressionMultiply, -400, -100); C(lp, "", bc, "A"); C(dl, "", bc, "B")
MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(sparam(m, "Roughness", 0.5, -400, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(sparam(m, "Metallic", 0.0, -400, 300), "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(sparam(m, "Specular", 0.5, -400, 400), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_asset(DIR + "/M_Hiat_Surface")
SURF = m

# ---------------- M_Hiat_Veil
v = master("M_Hiat_Veil")
v.set_editor_property("two_sided", True)
v.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
v.set_editor_property("opacity_mask_clip_value", 0.5)
MEL.connect_material_property(vparam(v, "Color", (0.006, 0.006, 0.007, 1), -500, -300), "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(sparam(v, "Roughness", 0.5, -500, -150), "", unreal.MaterialProperty.MP_ROUGHNESS)
tc = X(v, unreal.MaterialExpressionTextureCoordinate, -1700, 200)
freq = sparam(v, "MotifFreq", 25.0, -1700, 350)
tcf = X(v, unreal.MaterialExpressionMultiply, -1500, 250); C(tc, "", tcf, "A"); C(freq, "", tcf, "B")
mr = X(v, unreal.MaterialExpressionComponentMask, -1300, 200, r=True, g=False, b=False, a=False); C(tcf, "", mr, "")
mg = X(v, unreal.MaterialExpressionComponentMask, -1300, 320, r=False, g=True, b=False, a=False); C(tcf, "", mg, "")
sr = X(v, unreal.MaterialExpressionSine, -1150, 200); C(mr, "", sr, "")
sg = X(v, unreal.MaterialExpressionSine, -1150, 320); C(mg, "", sg, "")
sm = X(v, unreal.MaterialExpressionMultiply, -1000, 260); C(sr, "", sm, "A"); C(sg, "", sm, "B")
half = X(v, unreal.MaterialExpressionConstant, -1000, 400, r=0.5)
m1 = X(v, unreal.MaterialExpressionMultiply, -850, 260); C(sm, "", m1, "A"); C(half, "", m1, "B")
a1 = X(v, unreal.MaterialExpressionAdd, -700, 260); C(m1, "", a1, "A"); C(half, "", a1, "B")
one = X(v, unreal.MaterialExpressionConstant, -700, 150, r=1.0)
mamt = sparam(v, "MotifAmount", 0.4, -700, 400)
ml = X(v, unreal.MaterialExpressionLinearInterpolate, -550, 260); C(one, "", ml, "A"); C(a1, "", ml, "B"); C(mamt, "", ml, "Alpha")
fr = X(v, unreal.MaterialExpressionFresnel, -900, 0, exponent=2.5, base_reflect_fraction=0.0)
fb = sparam(v, "FresnelBoost", 0.35, -900, 100)
fm = X(v, unreal.MaterialExpressionMultiply, -750, 50); C(fr, "", fm, "A"); C(fb, "", fm, "B")
dens = sparam(v, "Density", 0.4, -750, -60)
ad = X(v, unreal.MaterialExpressionAdd, -600, 0); C(dens, "", ad, "A"); C(fm, "", ad, "B")
al = X(v, unreal.MaterialExpressionMultiply, -450, 100); C(ad, "", al, "A"); C(ml, "", al, "B")
sat = X(v, unreal.MaterialExpressionSaturate, -320, 100); C(al, "", sat, "")
# temporal dither in HLSL (same idea as the engine's DitherTemporalAA): visible where Alpha > noise, TSR resolves it to sheer
dit = X(v, unreal.MaterialExpressionCustom, -200, 100)
dit.set_editor_property("code", "return Alpha - InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8) + 0.5;")
dit.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
dit.set_editor_property("description", "DitherAlpha")
ci = unreal.CustomInput(); ci.set_editor_property("input_name", "Alpha")
dit.set_editor_property("inputs", [ci])
C(sat, "", dit, "Alpha")
MEL.connect_material_property(dit, "", unreal.MaterialProperty.MP_OPACITY_MASK)
MEL.recompile_material(v); EAL.save_asset(DIR + "/M_Hiat_Veil")
VEIL = v

def mi(name, parent, vec=None, sca=None):
    p = DIR + "/" + name
    inst = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, parent)
    for k, val in (vec or {}).items(): MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*val, 1.0))
    for k, val in (sca or {}).items(): MEL.set_material_instance_scalar_parameter_value(inst, k, val)
    MEL.update_material_instance(inst); EAL.save_asset(p)

mi("MI_NoirBed_Ebony", SURF, {"BaseColor": (0.014, 0.010, 0.009), "SheenColor": (0.035, 0.03, 0.028)},
   {"SheenAmount": 0.25, "SheenPower": 4.0, "Roughness": 0.3, "DetailAmount": 0.45, "DetailScale": 1.5})
mi("MI_NoirBed_Brass", SURF, {"BaseColor": (0.42, 0.30, 0.12), "SheenColor": (0.42, 0.30, 0.12)},
   {"SheenAmount": 0.0, "Roughness": 0.36, "Metallic": 1.0, "DetailAmount": 0.25, "DetailScale": 4.0})
mi("MI_NoirBed_Inlay", SURF, {"BaseColor": (0.055, 0.004, 0.008), "SheenColor": (0.16, 0.03, 0.04)},
   {"SheenAmount": 0.4, "SheenPower": 4.0, "Roughness": 0.16, "DetailAmount": 0.2, "DetailScale": 3.0})
mi("MI_NoirBed_Velvet", SURF, {"BaseColor": (0.004, 0.003, 0.003), "SheenColor": (0.05, 0.035, 0.035)},
   {"SheenAmount": 0.9, "SheenPower": 3.5, "Roughness": 0.95, "Specular": 0.12})
mi("MI_NoirBed_SilkBlack", SURF, {"BaseColor": (0.006, 0.006, 0.007), "SheenColor": (0.045, 0.045, 0.055)},
   {"SheenAmount": 0.45, "SheenPower": 2.0, "Roughness": 0.3, "Specular": 0.35})
mi("MI_NoirBed_SatinOxblood", SURF, {"BaseColor": (0.03, 0.0012, 0.0035), "SheenColor": (0.075, 0.007, 0.012)},
   {"SheenAmount": 0.6, "SheenPower": 3.0, "Roughness": 0.32, "Specular": 0.4})
mi("MI_NoirBed_Lace", VEIL, {"Color": (0.006, 0.006, 0.007)},
   {"Density": 0.42, "FresnelBoost": 0.4, "MotifFreq": 16.0, "MotifAmount": 0.6, "Roughness": 0.5})
mi("MI_NoirBed_Tulle", VEIL, {"Color": (0.005, 0.005, 0.006)},
   {"Density": 0.18, "FresnelBoost": 0.5, "MotifFreq": 70.0, "MotifAmount": 0.2, "Roughness": 0.45})
print("HIAT_NOIRBED_MATS done")
