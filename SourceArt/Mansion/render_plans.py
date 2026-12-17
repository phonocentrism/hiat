# Render the Hiat House floor plans from mansion_plan.json (matplotlib). Usage: render_plans.py plan.json out_dir
import json, sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

ZONE = {"chamber": "#7a1f2b", "public": "#dccaa6", "family": "#b9c6d8", "service": "#c4d1b4",
        "circ": "#ebe7df", "stair": "#d8d1c4", "tower": "#cbbbd8", "glass": "#d2e6e8"}
NAMES = {"chamber": "The chamber (Hiat bedroom)", "public": "Reception rooms", "family": "Family and guest rooms",
         "service": "Service", "circ": "Halls and corridors", "stair": "Stairs", "tower": "Tower", "glass": "Conservatory"}
CUT = {"GF": 120, "FF": 570}
TITLE = {"GF": "Hiat House: ground floor", "FF": "Hiat House: first floor"}

def render(d, level, path):
    fig, ax = plt.subplots(figsize=(18, 11), dpi=110)
    ax.set_facecolor("#f6f4ef"); fig.patch.set_facecolor("#f6f4ef")
    zc = CUT[level]
    # site hints
    for b in d["boxes"]:
        if b["f"] == "Site" and b["n"] in ("Terrace", "Forecourt", "KitchenYard"):
            x0, y0, _ = b["min"]; x1, y1, _ = b["max"]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#e4dfd3" if b["n"] == "Terrace" else "#e9e6df", ec="none", zorder=0))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2 + (250 if b["n"] == "Terrace" else (650 if b["n"] == "Forecourt" else 0)), {"Terrace": "GARDEN TERRACE, steps down 1.1 m to the garden and the tree", "Forecourt": "ENTRANCE FORECOURT", "KitchenYard": "KITCHEN\nYARD"}[b["n"]],
                    ha="center", va="center", fontsize=8, color="#8a8478", zorder=1)
    # rooms at this level
    for r in d["rooms"]:
        x0, y0, x1, y1 = r["r"]
        if r["lv"] == level:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=ZONE[r["zone"]], ec="none", zorder=1))
        elif level == "FF" and r["double"]:
            a0, b0, a1, b1 = r["double"]
            ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, fc="#f6f4ef", ec="#b9b2a6", hatch="//", lw=0, zorder=1))
            ax.text((a0 + a1) / 2, (b0 + b1) / 2, ("THE CHAMBER\nopen to 9 m ceiling" if r["n"] == "Hiat Chamber" else ("open\nto\nbelow" if a1 - a0 < 500 else r["n"].upper() + "\nopen to below")),
                    ha="center", va="center", fontsize=8 if r["n"] != "Hiat Chamber" else 13, color="#7a1f2b" if r["n"] == "Hiat Chamber" else "#6b655b", zorder=6, fontweight="bold" if r["n"] == "Hiat Chamber" else None)
    # walls cut at zc
    for b in d["boxes"]:
        if not b["f"].startswith("Mansion/%s/Walls" % level) and not (b["f"].startswith("Mansion/Tower") and False):
            continue
        if b["min"][2] <= zc <= b["max"][2]:
            x0, y0, _ = b["min"]; x1, y1, _ = b["max"]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#3a1016" if b["m"] == "chamber" else "#2b2b2b", ec="none", zorder=4))
    # windows
    for o in d["openings"]:
        if o["lv"] != level or o["kind"] != "window" or not (o["zlo"] <= zc + 300 and o["zhi"] >= zc): continue
        t = o["t"]
        if o["ax"] == "h":
            ax.add_patch(Rectangle((o["lo"], o["ln"] - t / 2), o["hi"] - o["lo"], t, fc="#ffffff", ec="#4b7f99", lw=0.8, zorder=5))
            ax.plot([o["lo"], o["hi"]], [o["ln"], o["ln"]], color="#4b7f99", lw=0.8, zorder=5)
        else:
            ax.add_patch(Rectangle((o["ln"] - t / 2, o["lo"]), t, o["hi"] - o["lo"], fc="#ffffff", ec="#4b7f99", lw=0.8, zorder=5))
            ax.plot([o["ln"], o["ln"]], [o["lo"], o["hi"]], color="#4b7f99", lw=0.8, zorder=5)
    # balustrades
    for b in d["boxes"]:
        if b["f"] == "Mansion/%s/Balustrades" % level:
            x0, y0, _ = b["min"]; x1, y1, _ = b["max"]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#6b6b6b", ec="none", zorder=4))
    # stairs (step outlines)
    for b in d["boxes"]:
        if b["f"] != "Mansion/Stairs": continue
        top = b["max"][2]
        if level == "GF" and top > 260 and b["min"][2] > 100: continue
        if level == "FF" and top < 200: continue
        x0, y0, _ = b["min"]; x1, y1, _ = b["max"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#efe9dd", ec="#7d766a", lw=0.5, zorder=3))
    # labels
    for L in d["labels"]:
        if L["lv"] != level: continue
        txt = L["text"].replace("<br>", "\n")
        name, dims = txt.rsplit("\n", 1)
        chamber = name.startswith("THE CHAMBER")
        fs = 13 if chamber else (8.5 if L["size"] >= 55 else (7.5 if L["size"] >= 40 else 6.3))
        ax.text(L["pos"][0], L["pos"][1], name + "\n" + dims.replace(" x ", " × "), ha="center", va="center", fontsize=fs,
                rotation=90 if L.get("rot") else 0, color="white" if chamber else "#1d1d1d", fontweight="bold" if chamber else None, zorder=7, linespacing=1.15)
    # frame, scale, north
    ax.set_xlim(-300, 8900); ax.set_ylim(2650, -2700)   # north (-Y) up
    ax.set_aspect("equal"); ax.axis("off")
    sx, sy = 300, 2450
    for i in range(2):
        ax.add_patch(Rectangle((sx + i * 500, sy), 500, 40, fc="#2b2b2b" if i == 0 else "#f6f4ef", ec="#2b2b2b", lw=0.8, zorder=8))
    ax.text(sx, sy - 60, "0", fontsize=8, ha="center"); ax.text(sx + 500, sy - 60, "5", fontsize=8, ha="center"); ax.text(sx + 1000, sy - 60, "10 m", fontsize=8, ha="center")
    ax.add_patch(Polygon([[8550, -2350], [8480, -2150], [8620, -2150]], fc="#2b2b2b", zorder=8)); ax.text(8550, -2450, "N", ha="center", fontsize=11, fontweight="bold")
    ax.text(-250, -2550, TITLE[level], fontsize=17, fontweight="bold", color="#1d1d1d", va="top")
    sub = ("Storey 4.5 m floor to floor. The chamber rises through both floors to its 9 m ceiling; its door opens off the west end of the picture gallery."
           if level == "GF" else "Bedrooms with dressing rooms on the garden front; nurseries and the tower room to the north; servants over the service wing.")
    ax.text(-250, -2330, sub, fontsize=9.5, color="#4a463f", va="top")
    # legend
    lx, ly = 6700, 700
    for i, (k, nm) in enumerate(NAMES.items()):
        xx = lx; yy = ly + i * 215
        ax.add_patch(Rectangle((xx, yy), 160, 160, fc=ZONE[k], ec="#2b2b2b", lw=0.4, zorder=8))
        ax.text(xx + 220, yy + 80, nm, fontsize=8.5, va="center", zorder=8)
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for lv in ("GF", "FF"):
        render(d, lv, os.path.join(out, "hiat-house-plan-%s.png" % ("ground" if lv == "GF" else "first")))
    print("ok")
