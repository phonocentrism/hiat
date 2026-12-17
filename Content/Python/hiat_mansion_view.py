# Hiat House blockout view modes for shots, from Saved/hiat_mansion_view.txt: all | gf | ff | shell
# Uses temporary editor hiding only, so nothing is dirtied or saved.
import unreal
mode = open(unreal.Paths.project_saved_dir() + "hiat_mansion_view.txt").read().strip()
HIDE = {"all": set(), "shell": {"label"}, "gf": {"FF", "roof", "ceiling"}, "ff": {"roof", "ceiling", "GF_label"}}[mode]
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
n = 0
for a in eas.get_all_level_actors():
    if not a.actor_has_tag("HIAT_MANSION"):
        continue
    tags = set(str(t) for t in a.tags)
    keys = set(tags)
    if "label" in tags and "GF" in tags:
        keys.add("GF_label")
    hide = bool(keys & HIDE)
    a.set_is_temporarily_hidden_in_editor(hide)
    n += hide
print("HIAT_MANSION_VIEW", mode, "hidden", n)
