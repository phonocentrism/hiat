# Hiat P1: single-level 9 m Victorian bedroom shell in L_Hiat, real materials. Re-runnable (tag HIAT_ROOM).
import unreal
TAG = "HIAT_ROOM"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)

CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
def M(p):
    m = unreal.load_asset(p)
    if not m: unreal.log_warning("HIAT missing material " + p)
    return m
FLOOR  = M("/Game/Project/Architecture/Room/Materials/MI_Floor_WornPlanks")
PLASTER= M("/Game/Project/Architecture/Room/Materials/M_DarkPlaster")
PAPER  = M("/Game/koberec/Untitled/Materials/MI_mat_VELVET_GREEN__Budapest_TwoSided")
WOOD   = M("/Game/Megascans/Surfaces/Worn_Wooden_Planks_whnfbg3/MI_Worn_Wooden_Planks_whnfbg3_4K")
MARBLE = M("/Game/Megascans/Surfaces/Marble_skcxeejc/MI_Marble_skcxeejc_2K_Inst")
PAPER_X=M("/Game/Hiat/Materials/MI_Hiat_Wallpaper_X")
PAPER_Y=M("/Game/Hiat/Materials/MI_Hiat_Wallpaper_Y")
PANEL_X=M("/Game/Hiat/Materials/MI_Hiat_Panel_X")
PANEL_Y=M("/Game/Hiat/Materials/MI_Hiat_Panel_Y")
GLASS  = M("/Game/Project/Architecture/Window/Materials/MI_WindowGlass_RainReflection")

n = [0]
def box(name, mn, mx, mat, folder="Room/Shell"):
    c = [(mn[i]+mx[i])/2.0 for i in range(3)]
    s = [max(abs(mx[i]-mn[i]),0.5)/100.0 for i in range(3)]
    a = eas.spawn_actor_from_object(CUBE, unreal.Vector(*c))
    a.set_actor_scale3d(unreal.Vector(*s))
    a.set_actor_label(name)
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path(folder)
    smc = a.static_mesh_component
    if mat: smc.set_material(0, mat)
    n[0] += 1
    return a

# Interior: X 200..1880, Y 250..1540, Z 0..900. Walls 40 cm thick outside that.
X0, X1, Y0, Y1, H, T = 200, 1880, 250, 1540, 900, 40
box("Floor",   (X0-T, Y0-T, -20), (X1+T, Y1+T, 0), FLOOR)
box("Ceiling", (X0-T, Y0-T, H), (X1+T, Y1+T, H+30), PLASTER)

def plain_wall(label, mn, mx, axis):
    # bands: dado panelling 0-120, wallpaper 120-600, plaster 600-900
    P, W = (PAPER_X, PANEL_X) if axis == "x" else (PAPER_Y, PANEL_Y)
    for nm, z0, z1, mat in (("Dado",0,120,W),("Paper",120,600,P),("Frieze",600,H,PLASTER)):
        box(f"{label}_{nm}", (mn[0],mn[1],z0), (mx[0],mx[1],z1), mat)
box_w = plain_wall
box_w("Wall_N", (X0-T, Y0-T), (X1+T, Y0), "x")
box_w("Wall_W", (X0-T, Y0), (X0, Y1), "y")
box_w("Wall_E", (X1, Y0), (X1+T, Y1), "y")

# Trim: picture rail at 600, cornice 860-900, skirting proud 2 cm
D = 4
for nm, z0, z1, d in (("Skirting",0,22,3),("DadoRail",116,124,4),("PictureRail",596,606,4),("Cornice",860,H,14)):
    box(f"N_{nm}", (X0, Y0, z0), (X1, Y0+d, z1), WOOD, "Room/Trim")
    box(f"W_{nm}", (X0, Y0, z0), (X0+d, Y1, z1), WOOD, "Room/Trim")
    box(f"E_{nm}", (X1-d, Y0, z0), (X1, Y1, z1), WOOD, "Room/Trim")

# South window wall: three tall windows (W 240, sill 70, head 640) facing the landscape and tree.
WIN_C = (560, 1040, 1520); WW, SILL, HEAD = 240, 70, 640
ys0, ys1 = Y1, Y1+T
xs = [X0-T]
for c in WIN_C: xs += [c-WW/2, c+WW/2]
xs.append(X1+T)
for i in range(0, len(xs), 2):  # piers between windows
    box(f"Wall_S_Pier{i//2}_Dado", (xs[i], ys0, 0), (xs[i+1], ys1, 120), PANEL_X)
    box(f"Wall_S_Pier{i//2}_Paper", (xs[i], ys0, 120), (xs[i+1], ys1, 600), PAPER_X)
    box(f"Wall_S_Pier{i//2}_Frieze", (xs[i], ys0, 600), (xs[i+1], ys1, H), PLASTER)
for k, c in enumerate(WIN_C):
    a, b = c-WW/2, c+WW/2
    box(f"Wall_S_Sill{k}", (a, ys0, 0), (b, ys1, SILL), WOOD)
    box(f"Wall_S_Head{k}", (a, ys0, HEAD), (b, ys1, H), PLASTER)
    # frame, mullion, transom, glass
    f = "Room/Windows"
    box(f"Win{k}_Glass", (a, ys0+18, SILL), (b, ys0+20, HEAD), GLASS, f)
    box(f"Win{k}_FrameL", (a, ys0+10, SILL), (a+10, ys0+28, HEAD), WOOD, f)
    box(f"Win{k}_FrameR", (b-10, ys0+10, SILL), (b, ys0+28, HEAD), WOOD, f)
    box(f"Win{k}_Mullion", (c-4, ys0+12, SILL), (c+4, ys0+26, HEAD), WOOD, f)
    box(f"Win{k}_Transom", (a, ys0+12, 470), (b, ys0+26, 480), WOOD, f)
    box(f"Win{k}_SillBoard", (a-10, ys0-14, SILL-4), (b+10, ys0+20, SILL), MARBLE, f)
# south trim on piers
for nm, z0, z1, d in (("Skirting",0,22,3),("PictureRail",596,606,4),("Cornice",860,H,14)):
    box(f"S_{nm}", (X0, Y1-d, z0), (X1, Y1, z1), WOOD, "Room/Trim") if nm != "Skirting" else None
for i in range(0, len(xs), 2):
    box(f"S_Skirting{i//2}", (max(xs[i],X0), Y1-3, 0), (min(xs[i+1],X1), Y1, 22), WOOD, "Room/Trim")

# Fireplace on the east wall, centred on the room's depth, at the old level's full scale (x100: 3.3 m wide, 4.9 m tall).
# Mesh is in metres; its front faces local +X and local X=0 is the wall plane, so yaw 180 faces it west into the room.
fp = unreal.load_asset("/Game/Project/Architecture/Fireplace/Meshes/SM_spkamindet_obj")
if fp:
    FP_S = 100.0
    bb = fp.get_bounding_box()
    cy = (bb.min.y + bb.max.y) / 2.0 * FP_S          # local Y centre, flips with yaw 180
    a = eas.spawn_actor_from_object(fp, unreal.Vector(X1 - 2, 895 + cy, -bb.min.z * FP_S), unreal.Rotator(0, 0, 180))
    a.set_actor_scale3d(unreal.Vector(FP_S, FP_S, FP_S))
    a.set_actor_label("Fireplace"); a.tags=[unreal.Name(TAG)]; a.set_folder_path("Room/Fireplace"); n[0]+=1

# inherited white smoke puffs read as a blob in the bigger room: hide them
for a in eas.get_all_level_actors():
    if a.get_actor_label() in ("FX_RoomFogPuffs", "FX_FloorMist"):
        nc = a.get_component_by_class(unreal.NiagaraComponent)
        if nc:
            nc.set_editor_property("auto_activate", False); nc.deactivate(); nc.set_visibility(False, True)
        a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
        print("HIAT hid", a.get_actor_label())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("HIAT_ROOM spawned %d" % n[0])
print("HIAT_ROOM spawned %d" % n[0])
