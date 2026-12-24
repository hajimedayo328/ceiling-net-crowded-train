"""海綿の持ち手の取り付け寸法（左：車両の断面、右：真横から）。出力 fig_section.png"""
import math, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
import diag_lattice as g
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo"]
INK, SUB, BLUE, NAVY = "#1f2328", "#667085", "#2a78d6", "#17406f"; PIPE, LOW, R, N = 1.905, 1.45, .05, 6
M = round((PIPE-LOW)/(2*math.pi*R/N)); UV, EL = g.mesh("海綿", N, M)
def tube(ax, c):
    for i, j in EL:
        (a, b), (p, q) = UV[i], UV[j]; dv = (p-a+N/2) % N-N/2; um = 2*math.pi*(a+dv/2)/N+.3
        if math.sin(um) > .1: continue
        t = [k/6 for k in range(7)]; ax.plot([c+R*math.cos(2*math.pi*(a+dv*k)/N+.3) for k in t], [PIPE-(PIPE-LOW)*(b+(q-b)*k)/M for k in t], color=BLUE if abs(dv) > 1e-6 and abs(q-b) > 1e-6 else NAVY, lw=1.5, zorder=4)
def man(ax, c, h, color, tc):
    s = h/1.7; kw = dict(solid_capstyle="round", zorder=3); sh = 1.4*s; e = 1 if tc > c else -1; z = min(max(.99*h, LOW), 1.85)
    for d in (-.08, .08): ax.plot([c+d*s]*2, [.06, .85*s], color="#4a5361", lw=11, **kw)
    ax.add_patch(FancyBboxPatch((c-.15*s, .82*s), .30*s, sh-.82*s-.02, boxstyle="round,pad=.03", fc=color, ec="none", zorder=3)); ax.add_patch(Circle((c, h-.115*s), .1*s, fc="#3a322d", ec="none", zorder=3))
    ax.plot([c-e*.19*s, c-e*.23*s], [sh-.06, .85*s], color=color, lw=8, **kw); ax.plot([c+e*.18*s, c+e*.24*s, tc], [sh-.06, (sh+z)/2-.07, z], color=color, lw=8, solid_capstyle="round", zorder=5, solid_joinstyle="round")
    ax.add_patch(Circle((tc, z), .035, fc="#eec3a4", ec="none", zorder=6)); ax.text(c, -.10, f"{h*100:.0f}cm", ha="center", va="top", fontsize=12.5, color=INK)
def dim(ax, a, b, t, at, ha="center", va="center"):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=SUB, lw=1.3)); ax.text(*at, t, fontsize=12.5, color=INK, ha=ha, va=va, bbox=dict(fc="white", ec="none", pad=1.5), zorder=8)
fig, (A, B) = plt.subplots(1, 2, figsize=(15, 8.4), dpi=130, gridspec_kw=dict(width_ratios=(1.12, 1), wspace=.04, left=.02, right=.985, top=.86, bottom=.07))
A.add_patch(Rectangle((0, 0), 2.8, 2.28, fc="#f7f9fb", ec="#98a2b3", lw=3, zorder=0))
for s, x in ((1, 0), (-1, 2.8)):
    A.add_patch(Rectangle((min(x, x+s*.45), .3), .45, .13, fc="#4fb39b", ec="none")); A.add_patch(Rectangle((min(x, x+s*.1), .43), .1, .5, fc="#3f9c86", ec="none")); A.add_patch(Rectangle((min(x, x+s*.3), 1.78), .3, .03, fc="#9aa4b1", ec="none"))
for y in (.75, 1.4, 2.05): A.plot([y, y], [PIPE, 2.28], color="#a3acb8", lw=3); A.add_patch(Circle((y, PIPE+.016), .022, fc="#667085", ec="none", zorder=5)); tube(A, y)
man(A, 1.10, 1.53, "#d9826b", 1.4); man(A, 1.72, 1.81, "#3f5f8a", 1.4)
dim(A, (2.50, 0), (2.50, LOW), "床から下の端\n145cm", (2.50, .95)); dim(A, (2.17, LOW), (2.17, PIPE), "45cm", (2.22, 1.60), "left")
A.plot([2.0, 2.56], [LOW, LOW], color=SUB, lw=.8, ls=":"); dim(A, (.75, 2.10), (1.4, 2.10), "65cm", (1.075, 2.10)); dim(A, (1.4, 2.10), (2.05, 2.10), "65cm", (1.725, 2.10))
dim(A, (.70, 1.39), (.80, 1.39), "", (0, 0)); A.text(.75, 1.33, "太さ10cm", ha="center", va="top", fontsize=12.5, color=INK)
A.set_xlim(-.08, 2.88); A.set_title("正面から見た断面（3列）", fontsize=15, color=INK, weight="bold", loc="left")
B.plot([0, 2.6], [0, 0], color="#98a2b3", lw=3); B.plot([0, 2.6], [2.28, 2.28], color="#98a2b3", lw=3); B.plot([0, 2.6], [PIPE+.016]*2, color="#8f99a6", lw=6, zorder=2)
for x in (.25, .95, 1.65, 2.35): tube(B, x)
for x in (.6, 2.0): B.plot([x, x], [PIPE, 2.28], color="#a3acb8", lw=3)
man(B, .62, 1.65, "#b98bb0", .95); man(B, 1.28, 1.72, "#8b9f5e", .95); man(B, 2.0, 1.58, "#c8a552", 1.65)
dim(B, (.95, 2.08), (1.65, 2.08), "70cmおき", (1.3, 2.08)); B.set_xlim(-.03, 2.63); B.set_title("横から見た図（進む向き）", fontsize=15, color=INK, weight="bold", loc="left")
for ax in (A, B): ax.set_ylim(-.26, 2.36); ax.set_aspect("equal"); ax.axis("off")
fig.text(.02, .945, "海綿の網目の持ち手を、今のつり革のパイプに付ける（1両84本、今のつり革は110本）", fontsize=19, color=INK, weight="bold")
fig.text(.02, .02, "寸法は計算に使った車両モデルの値（幅2.8m・長さ19.5m）。真ん中のパイプは新しく足す。持つ高さは身長の99%。", fontsize=11, color=SUB)
fig.savefig("fig_section.png")
