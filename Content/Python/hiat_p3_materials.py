# Hiat P3 materials (re-runnable, rebuilds the graphs):
#   M_Hiat_Aged       generic aged surface: Tint, Metallic, RoughMin/Max and world-space grime; MIs for blackened iron,
#                     aged brass, tarnished gilt, ivory plaster and ash.
#   M_Hiat_Wax        candle wax (subsurface).
#   M_Hiat_Crystal    smoky cut crystal (opaque, glossy).
#   M_Hiat_Embers     coal: black, with glowing cracks driven by the mesh's vertex heat (R) and phase (G).
import unreal
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Materials"
F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
report = {}


def master(name):
    p = DIR + "/" + name
    if EAL.does_asset_exist(p):
        m = unreal.load_asset(p); MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    return m, p


def X(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def C(a, b, bi, ao=""):
    MEL.connect_material_expressions(a, ao, b, bi)


def sp(m, n, v, x, y):
    return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)


def vp(m, n, c, x, y):
    return X(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=n, default_value=unreal.LinearColor(c[0], c[1], c[2], 1.0))


def custom(m, x, y, desc, code, ins, out):
    e = X(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("code", code); e.set_editor_property("output_type", out); e.set_editor_property("description", desc)
    lst = []
    for n in ins:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); lst.append(ci)
    e.set_editor_property("inputs", lst)
    return e


def mi(name, parent, scalars=None, vectors=None):
    p = DIR + "/" + name
    inst = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, parent)
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(inst, k, v)
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
    EAL.save_asset(p, only_if_is_dirty=False)
    return p


# ---------- M_Hiat_Aged ----------
m, p = master("M_Hiat_Aged")
tint = vp(m, "Tint", (0.04, 0.04, 0.04), -900, -300)
met = sp(m, "Metallic", 1.0, -900, -150)
rmin = sp(m, "RoughMin", 0.35, -900, 0); rmax = sp(m, "RoughMax", 0.65, -900, 80)
grime = sp(m, "GrimeAmount", 0.35, -900, 160); gscale = sp(m, "GrimeScale", 0.08, -1300, 260)
spec = sp(m, "Specular", 0.5, -900, 360)
wp = X(m, unreal.MaterialExpressionWorldPosition, -1500, 260)
mul = X(m, unreal.MaterialExpressionMultiply, -1150, 260); C(wp, mul, "A"); C(gscale, mul, "B")
nz = X(m, unreal.MaterialExpressionNoise, -950, 260, scale=1.0, levels=4, output_min=0.0, output_max=1.0, quality=1)
C(mul, nz, "Position")
bc = custom(m, -600, -250, "AgedColour", "return T * (1.0 - G * saturate(N * 1.4 - 0.2));", ["T", "G", "N"], F3)
C(tint, bc, "T"); C(grime, bc, "G"); C(nz, bc, "N")
rg = custom(m, -600, 50, "AgedRough", "return lerp(A, B, saturate(N));", ["A", "B", "N"], F1)
C(rmin, rg, "A"); C(rmax, rg, "B"); C(nz, rg, "N")
MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(rg, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_asset(p); aged = m; report["aged"] = p
report["mis"] = [
    mi("MI_Hiat_IronBlack", aged, {"Metallic": 0.85, "RoughMin": 0.42, "RoughMax": 0.70, "GrimeAmount": 0.30, "GrimeScale": 0.11}, {"Tint": (0.032, 0.031, 0.030)}),
    mi("MI_Hiat_BrassAged", aged, {"Metallic": 1.0, "RoughMin": 0.30, "RoughMax": 0.58, "GrimeAmount": 0.55, "GrimeScale": 0.09}, {"Tint": (0.46, 0.33, 0.14)}),
    mi("MI_Hiat_GiltAged", aged, {"Metallic": 1.0, "RoughMin": 0.40, "RoughMax": 0.66, "GrimeAmount": 0.60, "GrimeScale": 0.05}, {"Tint": (0.55, 0.41, 0.19)}),
    mi("MI_Hiat_PlasterAged", aged, {"Metallic": 0.0, "RoughMin": 0.75, "RoughMax": 0.92, "GrimeAmount": 0.25, "GrimeScale": 0.04, "Specular": 0.35}, {"Tint": (0.52, 0.50, 0.45)}),
    mi("MI_Hiat_AshGrey", aged, {"Metallic": 0.0, "RoughMin": 0.85, "RoughMax": 1.0, "GrimeAmount": 0.45, "GrimeScale": 0.35, "Specular": 0.3}, {"Tint": (0.10, 0.097, 0.094)}),
    mi("MI_Hiat_SootBlack", aged, {"Metallic": 0.2, "RoughMin": 0.75, "RoughMax": 0.95, "GrimeAmount": 0.30, "GrimeScale": 0.15, "Specular": 0.3}, {"Tint": (0.012, 0.011, 0.010)}),
]

# ---------- M_Hiat_Wax ----------
m, p = master("M_Hiat_Wax")
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE)
wc = vp(m, "WaxColor", (0.72, 0.66, 0.52), -600, -200)
ssc = vp(m, "SubsurfaceColor", (0.85, 0.45, 0.20), -600, 0)
wr = sp(m, "Roughness", 0.55, -600, 150); wo = sp(m, "SubsurfaceAmount", 0.65, -600, 250)
MEL.connect_material_property(wc, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(wr, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(ssc, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
MEL.connect_material_property(wo, "", unreal.MaterialProperty.MP_OPACITY)
MEL.recompile_material(m); EAL.save_asset(p); report["wax"] = p

# ---------- M_Hiat_Crystal ----------
m, p = master("M_Hiat_Crystal")
cc = vp(m, "Color", (0.025, 0.025, 0.03), -600, -200)
cr = sp(m, "Roughness", 0.04, -600, 0); cs = sp(m, "Specular", 1.0, -600, 100)
MEL.connect_material_property(cc, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(cr, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(cs, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_asset(p); report["crystal"] = p

# ---------- M_Hiat_Embers ----------
m, p = master("M_Hiat_Embers")
vc = X(m, unreal.MaterialExpressionVertexColor, -1500, -100)
tm = X(m, unreal.MaterialExpressionTime, -1500, 50)
wp = X(m, unreal.MaterialExpressionWorldPosition, -1700, 200)
cks = sp(m, "CrackScale", 0.45, -1700, 300)
mul = X(m, unreal.MaterialExpressionMultiply, -1450, 220); C(wp, mul, "A"); C(cks, mul, "B")
nz = X(m, unreal.MaterialExpressionNoise, -1250, 220, scale=1.0, levels=3, output_min=0.0, output_max=1.0, quality=1, turbulence=True)
C(mul, nz, "Position")
hot = vp(m, "EmberHot", (1.0, 0.42, 0.08), -1250, 420); cool = vp(m, "EmberDeep", (0.85, 0.10, 0.015), -1250, 520)
inten = sp(m, "Intensity", 40.0, -1250, 620); flick = sp(m, "Flicker", 0.6, -1250, 700); gain = sp(m, "HeatGain", 1.0, -1250, 780)
EM = """float h = saturate(Heat * Gain);
float breathe = 0.72 + 0.28 * sin(T * (0.5 + 0.9 * Ph) + Ph * 6.2831853) * sin(T * (0.23 + 0.31 * Ph) + Ph * 17.0);
float fl = lerp(1.0, breathe, Flick);
// glowing veins: turbulence noise is near 0 along its creases; hotter coal glows over more of its surface
float vein = 1.0 - saturate(N / max(0.06 + 0.55 * h * h, 0.02));
float glow = h * (0.25 * h + 0.75 * vein) * fl;
float3 c = lerp(Deep.rgb, Hot.rgb, saturate(glow * 1.3));
return c * glow * Inten;"""
em = custom(m, -800, 300, "EmberGlow", EM, ["Heat", "Ph", "N", "T", "Hot", "Deep", "Inten", "Flick", "Gain"], F3)
C(vc, em, "Heat", "R"); C(vc, em, "Ph", "G"); C(nz, em, "N"); C(tm, em, "T"); C(hot, em, "Hot"); C(cool, em, "Deep")
C(inten, em, "Inten"); C(flick, em, "Flick"); C(gain, em, "Gain")
base = X(m, unreal.MaterialExpressionConstant3Vector, -800, -150, constant=unreal.LinearColor(0.012, 0.011, 0.010, 1.0))
rough = X(m, unreal.MaterialExpressionConstant, -800, 0, r=0.78)
MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m); EAL.save_asset(p); report["embers"] = p
report["embers_mi"] = mi("MI_Hiat_Embers", m, {"Intensity": 400.0, "HeatGain": 1.15})
print("HIAT_P3_MATS " + str(report))
