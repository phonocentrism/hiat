# Hiat: world-space UV master material + instances so wall textures tile at real scale on any box.
import unreal
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Materials"
MP = DIR + "/M_Hiat_WorldUV"
if EAL.does_asset_exist(MP):
    mat = unreal.load_asset(MP)
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset("M_Hiat_WorldUV", DIR, unreal.Material, unreal.MaterialFactoryNew())

def E(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)
wp = E(unreal.MaterialExpressionWorldPosition, -1400, 0)
def axis(name, val, y):
    p = E(unreal.MaterialExpressionVectorParameter, -1400, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", unreal.LinearColor(*val))
    m = E(unreal.MaterialExpressionComponentMask, -1200, y)
    m.set_editor_property("r", True); m.set_editor_property("g", True); m.set_editor_property("b", True)
    MEL.connect_material_expressions(p, "", m, "")
    d = E(unreal.MaterialExpressionDotProduct, -1000, y)
    MEL.connect_material_expressions(wp, "", d, "A")
    MEL.connect_material_expressions(m, "", d, "B")
    return d
du = axis("AxisU", (1, 0, 0, 0), 200)
dv = axis("AxisV", (0, 0, -1, 0), 400)
ap = E(unreal.MaterialExpressionAppendVector, -800, 300)
MEL.connect_material_expressions(du, "", ap, "A")
MEL.connect_material_expressions(dv, "", ap, "B")
tile = E(unreal.MaterialExpressionScalarParameter, -800, 500)
tile.set_editor_property("parameter_name", "TileCm"); tile.set_editor_property("default_value", 100.0)
uv = E(unreal.MaterialExpressionDivide, -600, 300)
MEL.connect_material_expressions(ap, "", uv, "A")
MEL.connect_material_expressions(tile, "", uv, "B")

bc = E(unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
bc.set_editor_property("parameter_name", "BaseColorTex")
bc.set_editor_property("texture", unreal.load_asset("/Game/koberec/Untitled/Textures/T_VELVET-GREEN__Budapest_baseColor"))
MEL.connect_material_expressions(uv, "", bc, "UVs")
tint = E(unreal.MaterialExpressionVectorParameter, -400, -200)
tint.set_editor_property("parameter_name", "Tint"); tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
mul = E(unreal.MaterialExpressionMultiply, -150, 0)
MEL.connect_material_expressions(bc, "RGB", mul, "A")
MEL.connect_material_expressions(tint, "", mul, "B")
MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

nm = E(unreal.MaterialExpressionTextureSampleParameter2D, -400, 300)
nm.set_editor_property("parameter_name", "NormalTex")
nm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
nm.set_editor_property("texture", unreal.load_asset("/Game/koberec/Untitled/Textures/T_VELVET-GREEN__Budapest_normal"))
MEL.connect_material_expressions(uv, "", nm, "UVs")
MEL.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)

r = E(unreal.MaterialExpressionScalarParameter, -150, 500)
r.set_editor_property("parameter_name", "Roughness"); r.set_editor_property("default_value", 0.8)
MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(mat)
EAL.save_asset(MP)

def mi(name, tex_bc, tex_n, U, V, tilecm, rough, tint=(1,1,1,1)):
    p = DIR + "/" + name
    inst = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, mat)
    MEL.set_material_instance_texture_parameter_value(inst, "BaseColorTex", unreal.load_asset(tex_bc))
    MEL.set_material_instance_texture_parameter_value(inst, "NormalTex", unreal.load_asset(tex_n))
    MEL.set_material_instance_vector_parameter_value(inst, "AxisU", unreal.LinearColor(*U, 0))
    MEL.set_material_instance_vector_parameter_value(inst, "AxisV", unreal.LinearColor(*V, 0))
    MEL.set_material_instance_vector_parameter_value(inst, "Tint", unreal.LinearColor(*tint))
    MEL.set_material_instance_scalar_parameter_value(inst, "TileCm", tilecm)
    MEL.set_material_instance_scalar_parameter_value(inst, "Roughness", rough)
    MEL.update_material_instance(inst)
    EAL.save_asset(p)

VB = "/Game/koberec/Untitled/Textures/T_VELVET-GREEN__Budapest_baseColor"
VN = "/Game/koberec/Untitled/Textures/T_VELVET-GREEN__Budapest_normal"
WB = "/Game/Megascans/Surfaces/Worn_Wooden_Planks_whnfbg3/T_Worn_Wooden_Planks_whnfbg3_4K_D"
WN = "/Game/Megascans/Surfaces/Worn_Wooden_Planks_whnfbg3/T_Worn_Wooden_Planks_whnfbg3_4K_N"
# The Budapest "velvet" texture is a baked atlas, not a repeating wallpaper. Use the Megascans
# white cloth, tinted deep Victorian green, as a silk wall covering until a real damask is made.
CB = "/Game/Megascans/Surfaces/White_Cloth_sbklx0p0/T_White_Cloth_sbklx0p0_2K_D"
CN = "/Game/Megascans/Surfaces/White_Cloth_sbklx0p0/T_White_Cloth_sbklx0p0_2K_N"
GREEN = (0.055, 0.11, 0.075, 1)
mi("MI_Hiat_Wallpaper_X", CB, CN, (1,0,0), (0,0,-1), 60, 0.7, GREEN)
mi("MI_Hiat_Wallpaper_Y", CB, CN, (0,1,0), (0,0,-1), 60, 0.7, GREEN)
# dado: planks run vertically like tongue-and-groove panelling, darkened
mi("MI_Hiat_Panel_X", WB, WN, (0,0,-1), (1,0,0), 150, 0.55, (0.35,0.22,0.15,1))
mi("MI_Hiat_Panel_Y", WB, WN, (0,0,-1), (0,1,0), 150, 0.55, (0.35,0.22,0.15,1))
print("HIAT_MATS done")
