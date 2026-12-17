# Hiat chandelier: imports SourceArt/Chandelier/Chandelier.fbx (chandelier.py in Blender) to /Game/Hiat/Props/Chandelier,
# assigns the P3 materials and hangs it from the chamber ceiling (Z 900) over the table at the room centre.
# Re-runnable. Needs hiat_p3_materials.py to have run.
import unreal, json
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(proj + "Content/Python/hiat_fbx.py").read())
CEILING_Z = 900.0
CENTRE = (1040.0, 895.0)
rep = {}
sm = import_fbx(proj + "SourceArt/Chandelier/Chandelier.fbx", "/Game/Hiat/Props/Chandelier")
rep["mesh"] = sm.get_path_name()
rep["missing_slots"] = assign_by_slot(sm, {
    "Iron": "/Game/Hiat/Materials/MI_Hiat_IronBlack", "Brass": "/Game/Hiat/Materials/MI_Hiat_BrassAged",
    "Wax": "/Game/Hiat/Materials/M_Hiat_Wax", "Crystal": "/Game/Hiat/Materials/M_Hiat_Crystal",
    "Plaster": "/Game/Hiat/Materials/MI_Hiat_PlasterAged"})
b = sm.get_bounding_box()
rep["bounds"] = [[round(b.min.x), round(b.min.y), round(b.min.z)], [round(b.max.x), round(b.max.y), round(b.max.z)]]
act = place(sm, "Chandelier", "HIAT_PROPS", "Props", unreal.Vector(CENTRE[0], CENTRE[1], CEILING_Z))
c = act.get_component_by_class(unreal.StaticMeshComponent)
c.set_editor_property("cast_shadow", True)
rep["actor"] = [act.get_actor_label(), str(act.get_actor_location())]
rep["candles"] = len(json.load(open(proj + "SourceArt/Chandelier/Chandelier.json"))["candles"])
print("HIAT_CHANDELIER " + json.dumps(rep))
