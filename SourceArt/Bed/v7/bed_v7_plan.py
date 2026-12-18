# Top-down plan of L_Hiat (cm, +X east, +Y south) with bed v7 on the west wall. Run: python bed_v7_plan.py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrow, Circle
import os

X0, X1, Y0, Y1 = 200, 1880, 250, 1540            # interior, from hiat_p1_room.py
WIN_C, WW = (560, 1040, 1520), 240                  # south windows
FP_Y = 895                                          # fireplace centre on the east wall
TABLE = (1040, 900)                                 # wolf-leg table under the chandelier
START = (930, 510)                                  # PlayerStart, facing west
BED_Y = 895                                         # bed v7: back on the west wall, centred on the room axis
BED_W, BED_D, STEP = 296, 196, 46                   # platform length along the wall, depth, step deck

fig, ax = plt.subplots(figsize=(11, 8.6), dpi=150)
ax.add_patch(Rectangle((X0 - 40, Y0 - 40), X1 - X0 + 80, Y1 - Y0 + 80, fc="#2b2b2b", ec="none"))
ax.add_patch(Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fc="#f3eee6", ec="none"))
for c in WIN_C:
    ax.add_patch(Rectangle((c - WW / 2, Y1 - 4), WW, 48, fc="#9cc3e6", ec="#3a6d99"))
    ax.text(c, Y1 + 70, "window", ha="center", va="center", fontsize=8, color="#3a6d99")
ax.add_patch(Rectangle((X1 - 70, FP_Y - 110), 70, 220, fc="#c9a27a", ec="#6b4a2b"))
ax.text(X1 - 90, FP_Y, "fireplace", ha="right", va="center", fontsize=9, color="#6b4a2b")
ax.add_patch(Rectangle((TABLE[0] - 80, TABLE[1] - 40), 160, 80, fc="#b38b62", ec="#5a3e24"))
ax.add_patch(Circle(TABLE, 75, fill=False, ls="--", ec="#8a6d3b"))
ax.text(TABLE[0], TABLE[1] + 105, "table + chandelier", ha="center", fontsize=8, color="#5a3e24")
# bed: platform, step, canopy outline, walk-in gate
bx = X0 + 9.5
ax.add_patch(Rectangle((bx, BED_Y - BED_W / 2), BED_D, BED_W, fc="#5b2a1a", ec="#2a120a", lw=1.5))
ax.add_patch(Rectangle((bx + BED_D, BED_Y - BED_W / 2), STEP, BED_W, fc="#8a4a2a", ec="#2a120a"))
ax.add_patch(Rectangle((bx - 3, BED_Y - 161), 207, 322, fill=False, ec="#c8a24a", ls=":", lw=1.2))
ax.add_patch(Rectangle((bx + BED_D - 6, BED_Y - 40), 12, 80, fc="#e8c86a", ec="none"))
ax.text(bx + BED_D / 2, BED_Y, "bed v7\n2.96 x 1.96 m\n+ step 0.46", ha="center", va="center", fontsize=8, color="white")
ax.text(bx + BED_D + STEP + 12, BED_Y - 60, "walk-in gate 0.80 m", fontsize=7, color="#7a5a10")
# axis and routes
ax.plot([bx + BED_D + STEP, X1 - 70], [BED_Y, BED_Y], color="#b04030", lw=1, ls="-.")
ax.text(1250, BED_Y - 18, "room axis: gate - table - fire", fontsize=8, color="#b04030")
ax.add_patch(FancyArrow(START[0], START[1], -60, 0, width=8, head_width=30, head_length=25, color="#2d6a3e"))
ax.text(START[0] + 10, START[1] - 30, "player start (faces west)", fontsize=8, color="#2d6a3e")
ax.plot([START[0], 620, bx + BED_D + STEP + 40], [START[1], 700, BED_Y], color="#2d6a3e", lw=1.5, ls="--")
ax.text(640, 640, "approach ~5 m, clear", fontsize=8, color="#2d6a3e")
# clearances
def dim(x0, y0, x1, y1, label):
    ax.annotate("", (x0, y0), (x1, y1), arrowprops=dict(arrowstyle="<->", color="#444"))
    ax.text((x0 + x1) / 2 + 8, (y0 + y1) / 2, label, fontsize=7, color="#444")
dim(bx + BED_D + STEP, 1180, TABLE[0] - 80, 1180, "5.1 m to the table")
dim(330, Y0, 330, BED_Y - 161, "4.8 m")
dim(330, BED_Y + 161, 330, Y1, "4.8 m")
ax.set_xlim(X0 - 80, X1 + 80); ax.set_ylim(Y1 + 110, Y0 - 80)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("L_Hiat plan: bed v7 on the west wall (north up, cm grid from hiat_p1_room.py)", fontsize=11)
ax.text(X0 - 60, Y0 - 55, "N", fontsize=12, weight="bold")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bed_v7_plan.png")
fig.savefig(out, bbox_inches="tight", facecolor="white"); print(out)
