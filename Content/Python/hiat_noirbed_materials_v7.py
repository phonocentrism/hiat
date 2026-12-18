# Hiat: material instances for the slots bed v6/v7 adds (Rosewood, Satinwood, Teak, Mirror, Nacre, Obsidian).
# Uses the masters from hiat_noirbed_materials.py (run that once first). Re-runnable; leaves existing instances alone.
import unreal
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Hiat/Materials"
SURF = unreal.load_asset(DIR + "/M_Hiat_Surface")
assert SURF, "run hiat_noirbed_materials.py first (M_Hiat_Surface missing)"

def mi(name, vec, sca):
    p = DIR + "/" + name
    inst = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, SURF)
    for k, v in vec.items(): MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1.0))
    for k, v in sca.items(): MEL.set_material_instance_scalar_parameter_value(inst, k, v)
    MEL.update_material_instance(inst); EAL.save_asset(p)
    return p

# French-polished woods: the master's wood-plank detail texture stands in for figure until real veneer textures exist
done = [
    mi("MI_NoirBed_Rosewood", {"BaseColor": (0.055, 0.017, 0.008), "SheenColor": (0.12, 0.05, 0.025)},
       {"SheenAmount": 0.35, "SheenPower": 4.0, "Roughness": 0.24, "DetailAmount": 0.55, "DetailScale": 2.0}),
    mi("MI_NoirBed_Satinwood", {"BaseColor": (0.42, 0.27, 0.10), "SheenColor": (0.62, 0.46, 0.22)},
       {"SheenAmount": 0.35, "SheenPower": 3.0, "Roughness": 0.28, "DetailAmount": 0.45, "DetailScale": 3.0}),
    mi("MI_NoirBed_Teak", {"BaseColor": (0.12, 0.065, 0.028), "SheenColor": (0.2, 0.12, 0.06)},
       {"SheenAmount": 0.15, "SheenPower": 4.0, "Roughness": 0.45, "DetailAmount": 0.5, "DetailScale": 2.5}),
    mi("MI_NoirBed_Mirror", {"BaseColor": (0.03, 0.03, 0.035), "SheenColor": (0.03, 0.03, 0.035)},
       {"SheenAmount": 0.0, "Roughness": 0.06, "Metallic": 1.0}),
    mi("MI_NoirBed_Nacre", {"BaseColor": (0.62, 0.60, 0.58), "SheenColor": (0.55, 0.65, 0.75)},
       {"SheenAmount": 0.6, "SheenPower": 2.0, "Roughness": 0.15, "Specular": 0.7}),
    mi("MI_NoirBed_Obsidian", {"BaseColor": (0.004, 0.004, 0.005), "SheenColor": (0.03, 0.03, 0.04)},
       {"SheenAmount": 0.3, "SheenPower": 5.0, "Roughness": 0.05, "Specular": 0.8}),
]
print("HIAT_NOIRBED_MATS_V7", done)
