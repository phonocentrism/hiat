# Hiat P1 lighting pass. Re-runnable: inherited lights are set to absolute spots, HIAT_LIGHT spawns are rebuilt.
# Call modify() before moving an existing actor from Python: set_actor_location alone does not dirty its
# external package, so the save skips it and the old spot comes back on reload (17 Dec: the candle flame did).
import unreal, json
TAG = "HIAT_LIGHT"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
log = {}
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
def V(x, y, z): return unreal.Vector(x, y, z)
def R(roll, pitch, yaw): return unreal.Rotator(roll, pitch, yaw)
def tagit(a, label, folder):
    a.set_actor_label(label); a.tags = [unreal.Name(TAG)]; a.set_folder_path(folder); return a

# stray default spotlight left at the world origin
sp = by.get("SpotLight")
if sp and sp.get_actor_location().length() < 1.0:
    log["stray_spot_deleted"] = eas.destroy_actor(sp)

# window sky fills: onto the three new south windows (centres X 560/1040/1520, sill 70, head 640), just outside the glass
for i, x in enumerate((560.0, 1040.0, 1520.0), start=1):
    a = by.get("Key_WindowSky_%d" % i)
    if a:
        a.modify()
        a.set_actor_location_and_rotation(V(x, 1600.0, 355.0), R(0, 0, -90), False, False)
        c = a.get_component_by_class(unreal.RectLightComponent)
        c.set_editor_property("source_width", 220.0); c.set_editor_property("source_height", 560.0)
        log["window_%d" % i] = x

# candlestick on the wolf-leg table carrying the hero flame (gaze candle) and its practical light
TOP, CX, CY, S = 80.8, 1005.0, 905.0, 13.0
cs = unreal.load_asset("/Game/Project/Props/Candlestick/Meshes/SM_22_obj1")
bb = cs.get_bounding_box()
stick = eas.spawn_actor_from_object(cs, V(CX, CY, TOP - bb.min.z * S), R(0, 0, 0))
stick.set_actor_scale3d(V(S, S, S)); tagit(stick, "Table_Candlestick", "Props/Table")
tip = TOP + (bb.max.z - bb.min.z) * S
fl = by.get("FX_CandleFlame_Hero")
if fl:
    fl.modify()
    fl.set_actor_location(V(CX, CY, tip + 1.0), False, False)
    for comp in fl.get_components_by_class(unreal.StaticMeshComponent):
        if comp.get_name() == "GlowCard":  # the glow shell read as a glass egg around the flame, even scaled down:
            comp.modify()                  # hidden; the flame card, the practical light and bloom carry the candle
            comp.set_visibility(False)
pl = by.get("Practical_TableCandles")
if pl:
    pl.modify(); pl.set_actor_location(V(CX, CY, tip + 4.0), False, False)
log["candle_tip"] = round(tip, 1)

# embers into the fireplace on the east wall (hiat_p1_fireplace.py: wall plane X 1878, front X ~1831, centred Y 895)
em = by.get("Practical_FireplaceEmbers")
if em:
    em.modify(); em.set_actor_location(V(1856.0, 895.0, 24.0), False, False)

# sunbeam glints and room motes read as stars; old fog puffs and floor mist doubled the haze. Hide them (component visibility, saved).
for lab in ("FX_SunbeamDust_1", "FX_SunbeamDust_2", "FX_SunbeamDust_3", "FX_RoomFogPuffs", "FX_FloorMist", "FX_RoomDustMotes"):
    a = by.get(lab)
    if a:
        nc = a.get_component_by_class(unreal.NiagaraComponent)
        nc.set_visibility(False, True); a.modify()
        log.setdefault("hidden_fx", []).append(lab)

# picture light on the portal painting (north wall, canvas X 890-1190, Z 222-477, Y 254)
spot = eas.spawn_actor_from_class(unreal.SpotLight, V(1040.0, 700.0, 880.0), R(0, -50.0, -90.0))
tagit(spot, "Key_Painting", "Lighting/Bedroom/Key_Painting")
c = spot.get_component_by_class(unreal.SpotLightComponent)
c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
c.set_editor_property("intensity", 45000.0)
c.set_editor_property("inner_cone_angle", 14.0); c.set_editor_property("outer_cone_angle", 24.0)
c.set_editor_property("use_temperature", True); c.set_editor_property("temperature", 3400.0)
c.set_editor_property("attenuation_radius", 1500.0); c.set_editor_property("source_radius", 4.0)

# noir grade on top of the inherited post (which the atmosphere director drives at runtime)
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, V(1040.0, 895.0, 450.0), R(0, 0, 0))
tagit(ppv, "PP_Hiat_Noir", "Lighting/Bedroom/Post")
ppv.set_editor_property("unbound", True); ppv.set_editor_property("priority", 10.0)
s = ppv.get_editor_property("settings")
for k, v in (("color_saturation", unreal.Vector4(0.82, 0.82, 0.82, 1.0)), ("color_contrast", unreal.Vector4(1.12, 1.12, 1.12, 1.0)),
             ("color_gain_shadows", unreal.Vector4(0.82, 0.82, 0.86, 1.0)), ("vignette_intensity", 0.55),
             ("film_grain_intensity", 0.08), ("bloom_intensity", 0.6), ("auto_exposure_bias", -0.4)):
    try:
        s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
    except Exception as e:
        log.setdefault("pp_err", []).append("%s: %s" % (k, e))
ppv.set_editor_property("settings", s)
# The inherited FirstPersonMap PostProcessVolume carries M_PP_VisualAura, which paints a spinning ornament disc on screen
# (it read as a round glow at the bed's foot). Weight 0 in L_Hiat only; the /Game/Project asset and the old map are untouched.
old_pp = by.get("PostProcessVolume")
if old_pp:
    ps = old_pp.get_editor_property("settings")
    wb = ps.get_editor_property("weighted_blendables")
    arr = list(wb.get_editor_property("array"))
    for e in arr:
        o = e.get_editor_property("object")
        if o and "VisualAura" in o.get_name():
            e.set_editor_property("weight", 0.0); log["visual_aura_weight"] = 0.0
    wb.set_editor_property("array", arr); ps.set_editor_property("weighted_blendables", wb); old_pp.set_editor_property("settings", ps)
print("HIAT_LIGHTPASS " + json.dumps(log))

# Sun and moon cast shadow maps, not ray-traced shadows, so the haze shows light shafts (see hiat_p2_sunshafts.py).
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + "Python/hiat_p2_sunshafts.py").read())
