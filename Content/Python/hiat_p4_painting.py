# Hiat painting portal (re-runnable): imports the painted layers (SourceArt/Painting, made by make_painting_layers.py),
# builds M_Hiat_PaintingPortal + MI_Hiat_PaintingPortal and puts them on the chamber's painting (Painting_Canvas), with
# tarnished gilt on its frame (Painting_Frame). Per-actor material overrides only; /Game/Project assets are untouched.
#
# The material stacks four layers at depths behind the canvas (DepthL0..L3, cm) and offsets each by the view direction
# in tangent space, so the picture opens up like a window as the player moves. RestView is the tangent-space view
# tilt of a standing player (the painting hangs high, so it is always seen from below): at that view the layers line up
# as painted. PortalDepth 0 = a flat painting, 1 = the full portal (a gameplay hook). SignU/SignV/FlipU/FlipV fix the
# canvas mesh's UV and tangent orientation if it differs (checked 17 Dec on the cube canvas: defaults are right, the
# layers slide the way a window's view does). MaxTilt 0.7 with DepthL0 200 keeps the sky's wrapped copy of the moon
# out of the frame at steep angles. VarnishTint warms the picture like old varnish.
import unreal, json
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
TEXDIR = "/Game/Hiat/Props/Painting/Textures"
MATDIR = "/Game/Hiat/Materials"
F1, F2, F3 = (unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT2,
              unreal.CustomMaterialOutputType.CMOT_FLOAT3)
WRAP, CLAMP = unreal.TextureAddress.TA_WRAP, unreal.TextureAddress.TA_CLAMP
rep = {}

# ---------- textures ----------
LAYERS = [("T_Painting_L0_Sky", True, WRAP, CLAMP), ("T_Painting_L1_Hills", True, WRAP, CLAMP),
          ("T_Painting_L2_Tree", True, CLAMP, CLAMP), ("T_Painting_L3_Fore", True, CLAMP, CLAMP),
          ("T_Painting_Surface", False, WRAP, WRAP)]
tex = {}
for name, srgb, ax, ay in LAYERS:
    task = unreal.AssetImportTask()
    for k, v in (("filename", proj + "SourceArt/Painting/" + name + ".png"), ("destination_path", TEXDIR),
                 ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", True)):
        task.set_editor_property(k, v)
    AT.import_asset_tasks([task])
    t = unreal.load_asset(TEXDIR + "/" + name)
    t.set_editor_property("srgb", srgb)
    t.set_editor_property("address_x", ax); t.set_editor_property("address_y", ay)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT if srgb else unreal.TextureCompressionSettings.TC_MASKS)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EAL.save_asset(t.get_path_name())
    tex[name] = t
rep["textures"] = sorted(tex)


# ---------- material ----------
def X(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def C(a, b, bi, ao=""):
    MEL.connect_material_expressions(a, ao, b, bi)


def sp(m, n, v, x, y):
    return X(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)


def custom(m, x, y, desc, code, ins, out):
    e = X(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("code", code); e.set_editor_property("output_type", out); e.set_editor_property("description", desc)
    lst = []
    for n in ins:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); lst.append(ci)
    e.set_editor_property("inputs", lst)
    return e


p = MATDIR + "/M_Hiat_PaintingPortal"
if EAL.does_asset_exist(p):
    m = unreal.load_asset(p); MEL.delete_all_material_expressions(m)
else:
    m = AT.create_asset("M_Hiat_PaintingPortal", MATDIR, unreal.Material, unreal.MaterialFactoryNew())
uv = X(m, unreal.MaterialExpressionTextureCoordinate, -2200, -400, coordinate_index=0)
cam = X(m, unreal.MaterialExpressionCameraVectorWS, -2400, -250)
tv = X(m, unreal.MaterialExpressionTransform, -2200, -250, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
       transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
C(cam, tv, "Input")
rest = X(m, unreal.MaterialExpressionVectorParameter, -2200, -120, parameter_name="RestView", default_value=unreal.LinearColor(0.0, 0.45, 0.0, 0.0))
g = {n: sp(m, n, v, -2200, 0 + 80 * i) for i, (n, v) in enumerate((
    ("PortalDepth", 1.0), ("CanvasW", 300.0), ("CanvasH", 256.0), ("VerticalScale", 0.6), ("MaxTilt", 0.7),
    ("SignU", 1.0), ("SignV", 1.0), ("FlipU", 0.0), ("FlipV", 0.0)))}
UVCODE = """float2 u = UV;
u.x = lerp(u.x, 1.0 - u.x, FU); u.y = lerp(u.y, 1.0 - u.y, FV);
float2 t = V.xy / max(V.z, 0.15);
t = float2(t.x * SU, t.y * SV) - Rest.xy;
t.y *= VS;
t = clamp(t, -MT, MT);
return (u - 0.5) * Zoom + 0.5 - t * Depth * PD / float2(CW, CH);"""
samples = []
for i, (lname, depth, zoom) in enumerate((("L0Sky", 200.0, 0.62), ("L1Hills", 110.0, 0.75), ("L2Tree", 45.0, 0.86), ("L3Fore", 6.0, 0.97))):
    y0 = -600 + 330 * i
    dp = sp(m, "Depth" + lname[:2], depth, -1600, y0); zp = sp(m, "Zoom" + lname[:2], zoom, -1600, y0 + 80)
    cu = custom(m, -1300, y0, "LayerUV " + lname, UVCODE, ["UV", "V", "Rest", "Zoom", "Depth", "PD", "CW", "CH", "VS", "MT", "SU", "SV", "FU", "FV"], F2)
    for src, pin, out in ((uv, "UV", ""), (tv, "V", ""), (rest, "Rest", ""), (zp, "Zoom", ""), (dp, "Depth", ""), (g["PortalDepth"], "PD", ""),
                          (g["CanvasW"], "CW", ""), (g["CanvasH"], "CH", ""), (g["VerticalScale"], "VS", ""), (g["MaxTilt"], "MT", ""),
                          (g["SignU"], "SU", ""), (g["SignV"], "SV", ""), (g["FlipU"], "FU", ""), (g["FlipV"], "FV", "")):
        C(src, cu, pin, out)
    ts = X(m, unreal.MaterialExpressionTextureSampleParameter2D, -1000, y0, parameter_name=lname,
           texture=tex[LAYERS[i][0]], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    C(cu, ts, "UVs")
    samples.append(ts)
tile = sp(m, "SurfaceTile", 6.0, -1600, 800)
mul = X(m, unreal.MaterialExpressionMultiply, -1300, 760); C(uv, mul, "A"); C(tile, mul, "B")
s1 = X(m, unreal.MaterialExpressionTextureSampleParameter2D, -1000, 760, parameter_name="Surface", texture=tex["T_Painting_Surface"],
       sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
C(mul, s1, "UVs")
s2 = X(m, unreal.MaterialExpressionTextureSampleParameter2D, -1000, 1000, parameter_name="Surface", texture=tex["T_Painting_Surface"],
       sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
C(uv, s2, "UVs")
bright = sp(m, "Brightness", 1.0, -700, 1100); glowp = sp(m, "MoonGlow", 3.0, -700, 1180)
varn = X(m, unreal.MaterialExpressionVectorParameter, -700, 1260, parameter_name="VarnishTint", default_value=unreal.LinearColor(1.0, 0.9, 0.74, 1.0))
COMP = """float3 col = C0.rgb;
col = lerp(col, C1.rgb, C1.a);
col = lerp(col, C2.rgb, C2.a);
col = lerp(col, C3.rgb, C3.a);
return col * S1.r * S2.g * Bright * Varnish.rgb;"""
EMIS = """float l0 = dot(C0.rgb, float3(0.3, 0.59, 0.11));
float moon = saturate((l0 - 0.62) * 5.0);
float vis = (1.0 - C1.a) * (1.0 - C2.a) * (1.0 - C3.a);
return C0.rgb * moon * vis * Glow * S2.g;"""
ROUGH = "return 0.38 + 0.30 * (1.0 - S1.r);"
comp = custom(m, -500, -300, "PortalComposite", COMP, ["C0", "C1", "C2", "C3", "S1", "S2", "Bright", "Varnish"], F3)
emis = custom(m, -500, 200, "MoonGlow", EMIS, ["C0", "C1", "C2", "C3", "S2", "Glow"], F3)
rough = custom(m, -500, 600, "VarnishRough", ROUGH, ["S1"], F1)
for i, ts in enumerate(samples):
    C(ts, comp, "C%d" % i, "RGBA"); C(ts, emis, "C%d" % i, "RGBA")
C(s1, comp, "S1", "RGBA"); C(s2, comp, "S2", "RGBA"); C(bright, comp, "Bright"); C(varn, comp, "Varnish")
C(s2, emis, "S2", "RGBA"); C(glowp, emis, "Glow")
C(s1, rough, "S1", "RGBA")
spec = X(m, unreal.MaterialExpressionConstant, -500, 800, r=0.35)
MEL.connect_material_property(comp, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_asset(p); rep["material"] = p
ip = MATDIR + "/MI_Hiat_PaintingPortal"
mi = unreal.load_asset(ip) if EAL.does_asset_exist(ip) else AT.create_asset("MI_Hiat_PaintingPortal", MATDIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
MEL.set_material_instance_parent(mi, m)
cfgp = unreal.Paths.project_saved_dir() + "hiat_painting_params.json"     # optional tuning overrides
try:
    for k, v in json.load(open(cfgp)).items():
        if isinstance(v, list):
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 0.0))
        else:
            MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    rep["overrides"] = cfgp
except FileNotFoundError:
    pass
EAL.save_asset(ip, only_if_is_dirty=False); rep["mi"] = ip

# ---------- put it on the painting ----------
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
gilt = unreal.load_asset(MATDIR + "/MI_Hiat_GiltAged")
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "Painting_Canvas":
        c = a.get_component_by_class(unreal.StaticMeshComponent); a.modify(); c.modify()
        c.set_material(0, mi); rep["canvas"] = str(a.get_actor_location())
    elif lab == "Painting_Frame" and gilt:
        c = a.get_component_by_class(unreal.StaticMeshComponent); a.modify(); c.modify()
        for i in range(c.get_num_materials()):
            c.set_material(i, gilt)
        rep["frame_slots"] = c.get_num_materials()
print("HIAT_PAINTING " + json.dumps(rep))
