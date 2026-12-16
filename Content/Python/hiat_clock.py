"""HIAT hour switcher: EDITOR PREVIEW ONLY, not the runtime game clock.

Unreal Python console:
    import hiat_clock as h
    h.setup()                     # create MPC_HIAT once
    h.hour(3)                     # preview loop hour 1..12
    h.hour(9, reduce_motion=True)
    h.next_hour()
    h.restore()                   # put the sky back before saving the level
"""
import csv
import os
import unreal

CSV_PATH = os.path.join(os.path.dirname(__file__), "hiat_hours.dat")
MPC_DIR = "/Game/Project/Core/HIAT"
MPC_NAME = "MPC_HIAT"
MPC_PATH = MPC_DIR + "/" + MPC_NAME
PARAMS = ("HourIndex", "PatternIntensity", "ReduceMotion")
TIME_PROP = "Time of Day"  # Ultra Dynamic Sky, 0..2400

_current = 0
_original_time = None


def _rows():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return {int(r["Hour"]): r for r in csv.DictReader(f)}


def _uds_time(clock):
    hh, mm = clock.split("-")[0].split(":")
    return int(hh) * 100.0 + int(mm) * 100.0 / 60.0


def setup():
    """Create the Material Parameter Collection and add any missing parameter."""
    if unreal.EditorAssetLibrary.does_asset_exist(MPC_PATH):
        mpc = unreal.EditorAssetLibrary.load_asset(MPC_PATH)
    else:
        mpc = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            MPC_NAME, MPC_DIR, unreal.MaterialParameterCollection,
            unreal.MaterialParameterCollectionFactoryNew())
    params = list(mpc.get_editor_property("scalar_parameters"))
    have = {str(p.get_editor_property("parameter_name")) for p in params}
    missing = [n for n in PARAMS if n not in have]
    for name in missing:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        params.append(p)
    if missing:
        mpc.set_editor_property("scalar_parameters", params)
        unreal.EditorAssetLibrary.save_asset(MPC_PATH, only_if_is_dirty=False)
    unreal.log("HIAT: %s ready" % MPC_PATH)
    return mpc


def _set_mpc(values):
    mpc = setup()
    params = list(mpc.get_editor_property("scalar_parameters"))
    for p in params:  # edit existing entries so their IDs stay the same
        name = str(p.get_editor_property("parameter_name"))
        if name in values:
            p.set_editor_property("default_value", float(values[name]))
    mpc.set_editor_property("scalar_parameters", params)


def _sky():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    found = [a for a in actors if a.get_class().get_name() == "Ultra_Dynamic_Sky_C"]
    if len(found) != 1:
        unreal.log_warning("HIAT: expected 1 loaded Ultra Dynamic Sky, found %d; sky unchanged" % len(found))
        return None
    return found[0]


def hour(n, reduce_motion=False):
    """Preview loop hour n (1 = 18:00 ... 12 = 05:00)."""
    global _current, _original_time
    rows = _rows()
    if n not in rows:
        raise ValueError("hour must be 1..12, got %r" % (n,))
    row = rows[n]
    _set_mpc({"HourIndex": n,
              "PatternIntensity": row["PatternIntensity"],
              "ReduceMotion": 1.0 if reduce_motion else 0.0})
    sky = _sky()
    if sky:
        if _original_time is None:
            _original_time = sky.get_editor_property(TIME_PROP)
        sky.set_editor_property(TIME_PROP, _uds_time(row["Clock"]))
    _current = n
    unreal.log("HIAT hour %d  %s | light: %s | palette: %s | deformation: %s | creature: %s | scale: %s" % (
        n, row["Clock"], row["KeyLight"], row["Palette"],
        row["Deformation"], row["CreatureNature"], row["Scale"]))


def next_hour(reduce_motion=False):
    hour(_current % 12 + 1, reduce_motion)


def restore():
    """Return the sky to the time it had before the first preview."""
    global _original_time
    sky = _sky()
    if sky and _original_time is not None:
        sky.set_editor_property(TIME_PROP, _original_time)
        _original_time = None
        unreal.log("HIAT: sky time restored")
