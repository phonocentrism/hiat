# Hiat: real wood grain and woven tulle/lace for the noir bed. Re-runnable.
#  1. imports SourceArt/Bed/textures/T_Bed_{WoodGrain,Tulle,Lace}.png (make_bed_textures.py) to /Game/Hiat/Textures/Bed
#  2. M_Hiat_Wood: clear-coated wood. The frame's UVs are per-face cube UVs (0..1 whatever the face size), so the grain
#     is projected in local space instead: per triangle, the UV axis that spans the most centimetres is the face's long
#     axis and the grain runs along it (posts vertical, rails horizontal). Ties (world-scale UVs) prefer vertical.
#  3. M_Hiat_Tulle: masked, two-sided net. The texture is thread coverage; its mips average to the net's density, so
#     the temporal dither (as in M_Hiat_Veil) shows threads close up and an even sheer far away, without moire.
#  4. points MI_NoirBed_{Ebony,Rosewood,Satinwood,Teak} at M_Hiat_Wood and MI_NoirBed_{Tulle,Lace} at M_Hiat_Tulle.
# Saves only the assets it writes; prints any other package that became dirty (none should).
import os
import unreal

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
ELS = unreal.EditorLoadingAndSavingUtils
MDIR = "/Game/Hiat/Materials"
TDIR = "/Game/Hiat/Textures/Bed"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt/Bed/textures")


def dirty():
    return {p.get_name() for p in ELS.get_dirty_content_packages() + ELS.get_dirty_map_packages()}


before = dirty()
saved = []

# ---------------- textures
TEX = {"T_Bed_WoodGrain": unreal.TextureCompressionSettings.TC_MASKS,
       "T_Bed_Tulle": unreal.TextureCompressionSettings.TC_GRAYSCALE,
       "T_Bed_Lace": unreal.TextureCompressionSettings.TC_GRAYSCALE}
tasks = []
for name in TEX:
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(SRC, name + ".png"))
    t.set_editor_property("destination_path", TDIR)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    tasks.append(t)
AT.import_asset_tasks(tasks)
tex = {}
for name, comp in TEX.items():
    p = TDIR + "/" + name
    tx = unreal.load_asset(p)
    assert tx, "import failed: " + p
    tx.set_editor_property("srgb", False)
    tx.set_editor_property("compression_settings", comp)
    EAL.save_asset(p, only_if_is_dirty=False); saved.append(p)
    tex[name] = tx


def master(name):
    p = MDIR + "/" + name
    if EAL.does_asset_exist(p):
        m = unreal.load_asset(p); MEL.delete_all_material_expressions(m); return m
    return AT.create_asset(name, MDIR, unreal.Material, unreal.MaterialFactoryNew())


def X(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e


def C(a, ao, b, bi):
    assert MEL.connect_material_expressions(a, ao, b, bi), "connect %s.%s -> %s.%s" % (a.get_name(), ao, b.get_name(), bi)


def vparam(m, n, v, x, y): return X(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=n, default_value=unreal.LinearColor(*v, 1.0))
def sparam(m, n, v, x, y): return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)


def custom(m, x, y, code, inputs, otype, desc):
    e = X(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("code", code)
    e.set_editor_property("output_type", otype)
    e.set_editor_property("description", desc)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    e.set_editor_property("inputs", ins)
    return e


def out(e, prop, o=""):
    assert MEL.connect_material_property(e, o, prop), prop


# ---------------- M_Hiat_Wood
GRAIN_HLSL = """
float det = ux.x * uy.y - ux.y * uy.x;
float3 n = normalize(N);
float3 g = abs(n.z) > 0.7 ? float3(0, 1, 0) : float3(0, 0, 1);
if (abs(det) > 1e-14) {
    float3 a = (dpx * uy.y - dpy * ux.y) / det;   // dP/du, cm per UV unit
    float3 b = (dpy * ux.x - dpx * uy.x) / det;   // dP/dv
    float la = length(a), lb = length(b);
    if (la > 1e-6 && lb > 1e-6) {
        a /= la; b /= lb;
        g = la > lb ? a : b;
        if (max(la, lb) < 1.25 * min(la, lb)) {     // square-ish in UV: prefer vertical, then the bed's length
            g = abs(a.z) > abs(b.z) ? a : b;
            if (abs(g.z) < 0.5) g = abs(a.y) > abs(b.y) ? a : b;
        }
    }
}
g = normalize(g - n * dot(g, n) + 1e-6);
g *= dot(g, float3(0.31, 0.53, 1.0)) < 0 ? -1 : 1;
float3 r = abs(g.z) < 0.9 ? float3(0, 0, 1) : float3(1, 0, 0);
float3 e1 = normalize(cross(g, r));
float3 e2 = cross(g, e1);
return float2((dot(P, e1) + dot(P, e2)) / Scale, dot(P, g) / (Scale * Stretch));
"""

w = master("M_Hiat_Wood")
w.set_editor_property("two_sided", True)
w.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT)
lp = X(w, unreal.MaterialExpressionLocalPosition, -2200, 0)
nws = X(w, unreal.MaterialExpressionVertexNormalWS, -2400, 200)
nl = X(w, unreal.MaterialExpressionTransform, -2200, 200,
       transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
       transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
C(nws, "", nl, "")
uv = X(w, unreal.MaterialExpressionTextureCoordinate, -2400, 400)
dpx = X(w, unreal.MaterialExpressionDDX, -2000, -100); C(lp, "", dpx, "")
dpy = X(w, unreal.MaterialExpressionDDY, -2000, 0); C(lp, "", dpy, "")
ux = X(w, unreal.MaterialExpressionDDX, -2000, 350); C(uv, "", ux, "")
uy = X(w, unreal.MaterialExpressionDDY, -2000, 450); C(uv, "", uy, "")
sc = sparam(w, "GrainScale", 25.0, -2000, 550)
st = sparam(w, "GrainStretch", 4.0, -2000, 650)
gc = custom(w, -1700, 200, GRAIN_HLSL, ["P", "N", "dpx", "dpy", "ux", "uy", "Scale", "Stretch"],
            unreal.CustomMaterialOutputType.CMOT_FLOAT2, "GrainUV")
for src, pin in ((lp, "P"), (nl, "N"), (dpx, "dpx"), (dpy, "dpy"), (ux, "ux"), (uy, "uy"), (sc, "Scale"), (st, "Stretch")):
    C(src, "", gc, pin)
gt = X(w, unreal.MaterialExpressionTextureSampleParameter2D, -1400, 200, parameter_name="GrainTex",
       texture=tex["T_Bed_WoodGrain"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
C(gc, "", gt, "UVs")
dark = vparam(w, "ColorDark", (0.004, 0.003, 0.003), -1400, -250)
light = vparam(w, "ColorLight", (0.02, 0.015, 0.012), -1400, -100)
gpow = sparam(w, "GrainContrast", 1.5, -1400, 500)
rp = X(w, unreal.MaterialExpressionPower, -1150, 150); C(gt, "R", rp, "Base"); C(gpow, "", rp, "Exp")
col = X(w, unreal.MaterialExpressionLinearInterpolate, -950, -150); C(dark, "", col, "A"); C(light, "", col, "B"); C(rp, "", col, "Alpha")
# mottling: (1 + (B - 0.5) * MottleAmount); pores darken: (1 - G * PoreDarken)
half = X(w, unreal.MaterialExpressionConstant, -1150, 300, r=0.5)
bm = X(w, unreal.MaterialExpressionSubtract, -1000, 300); C(gt, "B", bm, "A"); C(half, "", bm, "B")
mot = sparam(w, "MottleAmount", 0.6, -1000, 400)
bm2 = X(w, unreal.MaterialExpressionMultiply, -850, 300); C(bm, "", bm2, "A"); C(mot, "", bm2, "B")
one = X(w, unreal.MaterialExpressionConstant, -850, 420, r=1.0)
bm3 = X(w, unreal.MaterialExpressionAdd, -700, 300); C(bm2, "", bm3, "A"); C(one, "", bm3, "B")
pd = sparam(w, "PoreDarken", 0.5, -1000, 520)
pm = X(w, unreal.MaterialExpressionMultiply, -850, 520); C(gt, "G", pm, "A"); C(pd, "", pm, "B")
pm2 = X(w, unreal.MaterialExpressionSubtract, -700, 520); C(one, "", pm2, "A"); C(pm, "", pm2, "B")
c1 = X(w, unreal.MaterialExpressionMultiply, -500, -100); C(col, "", c1, "A"); C(bm3, "", c1, "B")
c2 = X(w, unreal.MaterialExpressionMultiply, -350, -100); C(c1, "", c2, "A"); C(pm2, "", c2, "B")
out(c2, unreal.MaterialProperty.MP_BASE_COLOR)
# roughness under the coat: base + pores + latewood
rb = sparam(w, "Roughness", 0.4, -700, 700)
pr = sparam(w, "PoreRoughness", 0.35, -850, 800)
prm = X(w, unreal.MaterialExpressionMultiply, -700, 800); C(gt, "G", prm, "A"); C(pr, "", prm, "B")
ra = X(w, unreal.MaterialExpressionAdd, -500, 750); C(rb, "", ra, "A"); C(prm, "", ra, "B")
rs = X(w, unreal.MaterialExpressionSaturate, -350, 750); C(ra, "", rs, "")
out(rs, unreal.MaterialProperty.MP_ROUGHNESS)
out(sparam(w, "Specular", 0.5, -350, 850), unreal.MaterialProperty.MP_SPECULAR)
out(sparam(w, "ClearCoat", 1.0, -350, 950), unreal.MaterialProperty.MP_CUSTOM_DATA0)
out(sparam(w, "ClearCoatRoughness", 0.1, -350, 1050), unreal.MaterialProperty.MP_CUSTOM_DATA1)
MEL.recompile_material(w)
EAL.save_asset(MDIR + "/M_Hiat_Wood", only_if_is_dirty=False); saved.append(MDIR + "/M_Hiat_Wood")

# ---------------- M_Hiat_Tulle
t = master("M_Hiat_Tulle")
t.set_editor_property("two_sided", True)
t.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
t.set_editor_property("opacity_mask_clip_value", 0.5)
tc = X(t, unreal.MaterialExpressionTextureCoordinate, -1600, 200)
til = sparam(t, "Tiling", 24.0, -1600, 320)
tcm = X(t, unreal.MaterialExpressionMultiply, -1400, 250); C(tc, "", tcm, "A"); C(til, "", tcm, "B")
nt = X(t, unreal.MaterialExpressionTextureSampleParameter2D, -1200, 250, parameter_name="NetTex",
       texture=tex["T_Bed_Tulle"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
C(tcm, "", nt, "UVs")
fr = X(t, unreal.MaterialExpressionFresnel, -1200, -100, exponent=2.5, base_reflect_fraction=0.0)
fb = sparam(t, "FresnelBoost", 1.5, -1200, 20)
fm = X(t, unreal.MaterialExpressionMultiply, -1000, -50); C(fr, "", fm, "A"); C(fb, "", fm, "B")
one = X(t, unreal.MaterialExpressionConstant, -1000, 60, r=1.0)
fa = X(t, unreal.MaterialExpressionAdd, -850, -20); C(fm, "", fa, "A"); C(one, "", fa, "B")
gain = sparam(t, "Gain", 1.2, -1000, 400)
cv = X(t, unreal.MaterialExpressionMultiply, -850, 300); C(nt, "R", cv, "A"); C(gain, "", cv, "B")
cv2 = X(t, unreal.MaterialExpressionMultiply, -700, 150); C(cv, "", cv2, "A"); C(fa, "", cv2, "B")
sat = X(t, unreal.MaterialExpressionSaturate, -550, 150); C(cv2, "", sat, "")
dit = custom(t, -400, 150, "return Alpha - InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8) + 0.5;",
             ["Alpha"], unreal.CustomMaterialOutputType.CMOT_FLOAT1, "DitherAlpha")
C(sat, "", dit, "Alpha")
out(dit, unreal.MaterialProperty.MP_OPACITY_MASK)
base = vparam(t, "Color", (0.005, 0.005, 0.006), -700, -400)
sheen = vparam(t, "SheenColor", (0.06, 0.055, 0.06), -700, -280)
sa = sparam(t, "SheenAmount", 0.6, -1000, -200)
sfm = X(t, unreal.MaterialExpressionMultiply, -850, -200); C(fr, "", sfm, "A"); C(sa, "", sfm, "B")
bl = X(t, unreal.MaterialExpressionLinearInterpolate, -450, -300); C(base, "", bl, "A"); C(sheen, "", bl, "B"); C(sfm, "", bl, "Alpha")
out(bl, unreal.MaterialProperty.MP_BASE_COLOR)
out(sparam(t, "Roughness", 0.45, -450, -150), unreal.MaterialProperty.MP_ROUGHNESS)
out(sparam(t, "Specular", 0.4, -450, -50), unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(t)
EAL.save_asset(MDIR + "/M_Hiat_Tulle", only_if_is_dirty=False); saved.append(MDIR + "/M_Hiat_Tulle")


# ---------------- instances
def mi(name, parent, vec=None, sca=None, texp=None):
    p = MDIR + "/" + name
    inst = unreal.load_asset(p)
    assert inst, p
    MEL.set_material_instance_parent(inst, parent)
    MEL.clear_all_material_instance_parameters(inst)
    for k, v in (vec or {}).items(): MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1.0))
    for k, v in (sca or {}).items(): MEL.set_material_instance_scalar_parameter_value(inst, k, v)
    for k, v in (texp or {}).items(): MEL.set_material_instance_texture_parameter_value(inst, k, v)
    MEL.update_material_instance(inst)
    EAL.save_asset(p, only_if_is_dirty=False); saved.append(p)


# noir French polish: deep, low saturation, glossy coat; GrainScale = cm across one texture tile (46 rings)
mi("MI_NoirBed_Ebony", w, {"ColorDark": (0.0035, 0.0028, 0.0026), "ColorLight": (0.024, 0.017, 0.013)},
   {"GrainScale": 14.0, "GrainStretch": 5.0, "GrainContrast": 2.0, "Roughness": 0.35, "PoreRoughness": 0.3,
    "PoreDarken": 0.3, "MottleAmount": 0.5, "ClearCoatRoughness": 0.07})
mi("MI_NoirBed_Rosewood", w, {"ColorDark": (0.0045, 0.0017, 0.0014), "ColorLight": (0.042, 0.015, 0.010)},
   {"GrainScale": 26.0, "GrainStretch": 4.0, "GrainContrast": 1.3, "Roughness": 0.38, "PoreRoughness": 0.35,
    "PoreDarken": 0.55, "MottleAmount": 0.7, "ClearCoatRoughness": 0.08})
mi("MI_NoirBed_Satinwood", w, {"ColorDark": (0.07, 0.05, 0.028), "ColorLight": (0.20, 0.15, 0.09)},
   {"GrainScale": 24.0, "GrainStretch": 4.0, "GrainContrast": 1.2, "Roughness": 0.32, "PoreRoughness": 0.25,
    "PoreDarken": 0.35, "MottleAmount": 0.6, "ClearCoatRoughness": 0.1})
mi("MI_NoirBed_Teak", w, {"ColorDark": (0.012, 0.007, 0.0045), "ColorLight": (0.045, 0.028, 0.017)},
   {"GrainScale": 40.0, "GrainStretch": 4.0, "GrainContrast": 1.4, "Roughness": 0.48, "PoreRoughness": 0.3,
    "PoreDarken": 0.6, "MottleAmount": 0.7, "ClearCoat": 0.6, "ClearCoatRoughness": 0.18})
# cloth UVs are metres: Tiling = 100 / tile cm
mi("MI_NoirBed_Tulle", t, {"Color": (0.003, 0.003, 0.0035), "SheenColor": (0.02, 0.019, 0.022)},
   {"Tiling": 24.0, "Gain": 1.25, "FresnelBoost": 1.6, "SheenAmount": 0.5, "Roughness": 0.6, "Specular": 0.25})
mi("MI_NoirBed_Lace", t, {"Color": (0.0035, 0.0035, 0.004), "SheenColor": (0.022, 0.02, 0.024)},
   {"Tiling": 14.0, "Gain": 1.1, "FresnelBoost": 1.0, "SheenAmount": 0.25, "Roughness": 0.7, "Specular": 0.12},
   {"NetTex": tex["T_Bed_Lace"]})

extra = sorted(dirty() - before - {s.rsplit(".", 1)[0] for s in saved})
print("HIAT_BEDTEX saved", len(saved), "| newly dirty, not saved:", extra)
