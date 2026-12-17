# Hiat P2 materials (re-runnable, rebuilds the graphs): M_Hiat_AntiqueMirror, M_Hiat_BeamDust (+ MI_Hiat_BeamDust).
# M_Hiat_BeamDust draws the camera-facing dust quads of SM_Hiat_BeamDust (SourceArt/FX/beam_dust.py) and lights a mote
# only while it sits inside a sunbeam of the chamber's three south windows. The beam test is analytic: trace back along
# the sun's travel direction to the window wall and check the openings, frames, mullions and transoms. It works in
# room-local space from the mote position baked into UV2/UV3, so the dust actor must stay at the room centre
# (1040, 895, 0), unrotated, scale 1. The sun direction comes live from the atmosphere sun (SkyAtmosphereLightDirection),
# so the beams follow Ultra Dynamic Sky's time of day; the SunDir parameter is only the fallback when no atmosphere sun
# exists (or UseAtmosphereSun = 0).
# Brightness: a mote smaller than MinPixel is drawn bigger and dimmer. EnergyPow 1 = energy-conserving (a far mote
# keeps its total light, so it fades with distance); lower keeps far motes brighter. Motes closer than about NearFade cm
# fade out instead of blooming into big bright dots.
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
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def C(a, b, bi, ao=""): MEL.connect_material_expressions(a, ao, b, bi)
def sp(m, n, v, x, y): return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)
def vp(m, n, c, x, y): return X(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=n, default_value=unreal.LinearColor(c[0], c[1], c[2], 1.0))
def custom(m, x, y, desc, code, ins, out):
    e = X(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("code", code); e.set_editor_property("output_type", out); e.set_editor_property("description", desc)
    lst = []
    for n in ins:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); lst.append(ci)
    e.set_editor_property("inputs", lst)
    return e

# ---------- antique mirror: dim warm silvering, foxed patches that dull and darken the reflection ----------
m, p = master("M_Hiat_AntiqueMirror")
tint = vp(m, "Tint", (0.42, 0.40, 0.36), -900, -250)
nz = X(m, unreal.MaterialExpressionNoise, -1100, 50, scale=0.035, levels=5, output_min=0.0, output_max=1.0, quality=2)
fox = custom(m, -800, 50, "Foxing", "return saturate((n - 0.52) * 3.0);", ["n"], F1); C(nz, fox, "n")
bc = custom(m, -500, -200, "Silvering", "return t * (1.0 - 0.55 * f);", ["t", "f"], F3); C(tint, bc, "t"); C(fox, bc, "f")
r0 = sp(m, "RoughClean", 0.06, -800, 250); r1 = sp(m, "RoughFoxed", 0.38, -800, 350)
rg = custom(m, -500, 200, "Rough", "return lerp(a, b, f);", ["a", "b", "f"], F1); C(r0, rg, "a"); C(r1, rg, "b"); C(fox, rg, "f")
one = X(m, unreal.MaterialExpressionConstant, -500, 50, r=1.0)
MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(one, "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(rg, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(m); EAL.save_asset(p); report["mirror"] = p

# ---------- beam dust ----------
m, p = master("M_Hiat_BeamDust")
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("two_sided", True)
uv0 = X(m, unreal.MaterialExpressionTextureCoordinate, -1500, -300, coordinate_index=0)
uv1 = X(m, unreal.MaterialExpressionTextureCoordinate, -1500, -180, coordinate_index=1)
tm = X(m, unreal.MaterialExpressionTime, -1500, -60)
rel = X(m, unreal.MaterialExpressionWorldPosition, -1500, 60,
        world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
uv2 = X(m, unreal.MaterialExpressionTextureCoordinate, -1500, 140, coordinate_index=2)
uv3 = X(m, unreal.MaterialExpressionTextureCoordinate, -1500, 200, coordinate_index=3)
def view_axis(v, y):
    k = X(m, unreal.MaterialExpressionConstant3Vector, -1700, y, constant=unreal.LinearColor(v[0], v[1], v[2], 0.0))
    t = X(m, unreal.MaterialExpressionTransform, -1500, y,
          transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_VIEW,
          transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    C(k, t, "Input")
    return t
camr = view_axis((1, 0, 0), 300); camu = view_axis((0, 1, 0), 420)
smin = sp(m, "SizeMin", 0.25, -1500, 540); smax = sp(m, "SizeMax", 0.65, -1500, 620)
drift = sp(m, "Drift", 9.0, -1500, 700); minpix = sp(m, "MinPixel", 0.0021, -1500, 780)
sun = vp(m, "SunDir", (-0.259, -0.761, -0.595), -1500, 860)
col = vp(m, "SunColor", (1.0, 0.86, 0.68), -1500, 960); inten = sp(m, "Intensity", 10000.0, -1500, 1040)
dbg = sp(m, "DebugNoMask", 0.0, -1500, 1120)
atmo = X(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1500, 1200, light_index=0)
useatmo = sp(m, "UseAtmosphereSun", 1.0, -1500, 1280)
epow = sp(m, "EnergyPow", 1.0, -1500, 1360); nearf = sp(m, "NearFade", 300.0, -1500, 1440)
# Forward scattering (Henyey-Greenstein): motes glow when you look toward the sun through a beam and fade when the sun
# is beside or behind you (a uniform glow made the up-and-away views read as a starfield). Normalised to 1 at
# PhaseRefCos (0.5 = 60 degrees off the light, about the window-facing shafts view); PhaseG 0 = the old uniform look.
phg = sp(m, "PhaseG", 0.65, -1500, 1520); phr = sp(m, "PhaseRefCos", 0.5, -1500, 1600); phx = sp(m, "PhaseMax", 3.0, -1500, 1680)
WPO = """float s = lerp(SMin, SMax, UV1.x * UV1.x);
float d = length(Rel);
float se = max(s, d * MinPix);                 // never smaller than about a pixel and a half: no shimmer
float2 c = UV0 - 0.5;
float ph = UV1.y * 6.2831853;
float f = 0.08 + 0.12 * UV1.x;
float3 w = float3(sin(T * f + ph * 3.0), sin(T * f * 0.83 + ph * 5.0), 0.6 * sin(T * f * 0.61 + ph * 7.0)) * Drift;
return (CamR * c.x - CamU * c.y) * se + w;"""
wpo = custom(m, -1000, 300, "BillboardDrift", WPO, ["UV0", "UV1", "T", "Rel", "CamR", "CamU", "SMin", "SMax", "Drift", "MinPix"], F3)
for src, pin in ((uv0, "UV0"), (uv1, "UV1"), (tm, "T"), (rel, "Rel"), (camr, "CamR"), (camu, "CamU"), (smin, "SMin"), (smax, "SMax"), (drift, "Drift"), (minpix, "MinPix")):
    C(src, wpo, pin)
EM = """// Lit only inside a sunbeam of the three south windows. Room-local cm: window centres x -480/0/+480, width 240,
// sill 70, head 640; wall faces y +645 (inner) and +685 (outer), glass and frames at y +664. 10 cm frames,
// 8 cm mullion, transom 470-480. Atmo points toward the sun; Ld is the direction the light travels.
float3 Ld = (UseAtmo > 0.5 && dot(Atmo, Atmo) > 0.25) ? -normalize(Atmo) : normalize(Sun.xyz);
float ph = UV1.y * 6.2831853;
float f = 0.08 + 0.12 * UV1.x;
float3 P = float3(UV2.x, UV2.y, UV3.x)
         + float3(sin(T * f + ph * 3.0), sin(T * f * 0.83 + ph * 5.0), 0.6 * sin(T * f * 0.61 + ph * 7.0)) * Drift;
float mask = 0.0;
if (Ld.y < -0.05) {
    float tIn = (645.0 - P.y) / -Ld.y;
    float tOut = (685.0 - P.y) / -Ld.y;
    float tGl = (664.0 - P.y) / -Ld.y;
    if (tIn > 0.0) {
        float3 hIn = P - Ld * tIn; float3 hOut = P - Ld * tOut; float3 hG = P - Ld * tGl;
        [unroll] for (int i = 0; i < 3; i++) {
            float cx = -480.0 + 480.0 * i;
            float a = step(abs(hIn.x - cx), 120.0) * step(abs(hOut.x - cx), 120.0);
            a *= step(70.0, hIn.z) * step(hIn.z, 640.0) * step(70.0, hOut.z) * step(hOut.z, 640.0);
            a *= step(abs(hG.x - cx), 110.0) * step(4.0, abs(hG.x - cx));
            a *= 1.0 - step(470.0, hG.z) * step(hG.z, 480.0);
            mask = max(mask, a);
        }
    }
}
mask = max(mask, Dbg);
float s = lerp(SMin, SMax, UV1.x * UV1.x);
float d = length(Rel);
float se = max(s, d * MinPix);
float energy = pow(saturate(s / se), 2.0 * EPow);
float nearv = saturate((d - 25.0) / max(NearF, 1.0));
float cosT = -dot(Ld, Rel / max(d, 1.0));       // angle between the light's travel and the path to the camera
float g2 = PhG * PhG;
float hg = (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * PhG * cosT, 1e-4), 1.5);
float hr = (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * PhG * PhRef, 1e-4), 1.5);
float phase = min(hg / hr, PhMax);
float r = length(UV0 - 0.5) * 2.0;
float dotv = saturate(1.0 - r); dotv *= dotv;
float tw = 0.55 + 0.45 * sin(T * (1.5 + 2.5 * UV1.x) + UV1.y * 40.0);
return Col.rgb * Inten * mask * dotv * tw * energy * nearv * phase;"""
em = custom(m, -1000, 800, "BeamMotes", EM, ["UV2", "UV3", "Drift", "Sun", "UV0", "UV1", "T", "Rel", "SMin", "SMax", "MinPix", "Col", "Inten", "Dbg", "Atmo", "UseAtmo", "EPow", "NearF", "PhG", "PhRef", "PhMax"], F3)
for src, pin in ((uv2, "UV2"), (uv3, "UV3"), (drift, "Drift"), (sun, "Sun"), (uv0, "UV0"), (uv1, "UV1"), (tm, "T"), (rel, "Rel"), (smin, "SMin"), (smax, "SMax"), (minpix, "MinPix"), (col, "Col"), (inten, "Inten"), (dbg, "Dbg"), (atmo, "Atmo"), (useatmo, "UseAtmo"), (epow, "EPow"), (nearf, "NearF"), (phg, "PhG"), (phr, "PhRef"), (phx, "PhMax")):
    C(src, em, pin)
MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m); EAL.save_asset(p); report["dust"] = p
ip = DIR + "/MI_Hiat_BeamDust"
mi = unreal.load_asset(ip) if EAL.does_asset_exist(ip) else AT.create_asset("MI_Hiat_BeamDust", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
MEL.set_material_instance_parent(mi, m)
MEL.clear_all_material_instance_parameters(mi)        # the graph defaults above are the tuned look
EAL.save_asset(ip, only_if_is_dirty=False); report["dust_mi"] = ip   # clearing does not mark it dirty
print("HIAT_P2_MATS " + str(report))
