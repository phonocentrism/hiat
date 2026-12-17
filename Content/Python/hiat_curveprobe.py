import unreal
base = "/Game/Project/VFX/Atmosphere/"
lines = []
for n in ("C_MistDensityByTime", "C_GradeHighlightGain", "C_GradeSaturation", "C_GradeShadowGain", "C_MistColorByTime"):
    c = unreal.load_asset(base + n)
    vals = []
    for t in (0, 600, 900, 1100, 1300, 1600, 1800, 2000, 2200):
        try:
            if isinstance(c, unreal.CurveFloat):
                vals.append("%d:%.4f" % (t, c.get_float_value(t)))
            else:
                v = c.get_linear_color_value(t)
                vals.append("%d:(%.3f,%.3f,%.3f,%.3f)" % (t, v.r, v.g, v.b, v.a))
        except Exception as e:
            vals.append("%d:ERR %s" % (t, e))
    lines.append(n + " " + type(c).__name__ + " " + " ".join(vals))
print("CURVES\n" + "\n".join(lines))
