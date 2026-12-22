"""海綿の網目の持ち手の図（左：形、右：同じ重さで比べた横の動き）。出力 fig_sponge.png"""
import math, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, diag_lattice as g
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo"]
INK, SUB, BLUE, GRAY = "#1f2328", "#667085", "#2a78d6", "#b8bec7"
fig = plt.figure(figsize=(13, 7.2), dpi=150, facecolor="white"); R, n = .05, 6
m = max(2, round(g.L/(2*math.pi*R/n))); uv, el = g.mesh("海綿", n, m)
ax = fig.add_axes([.02, .05, .16, .78]); t = np.linspace(0, 1, 12); per = n
for i, j in sorted(el, key=lambda e: math.sin(2*math.pi*uv[e[0]][0]/n)*-1):
    (a, b), (c, d) = uv[i], uv[j]; dv = (c-a+per/2) % per-per/2
    u = 2*math.pi*(a+dv*t)/n+.2; v = -(b+(d-b)*t)*g.L/m; front = math.sin(u.mean()) < 0
    ax.plot(R*np.cos(u), v+.012*np.sin(u), color=((BLUE if abs(dv) > 1e-6 and abs(d-b) > 1e-6 else INK) if front else "#d5dbe4"), lw=4.2 if front else 2.4, solid_capstyle="round", zorder=3 if front else 1)
ax.plot([-.09, .09], [0.004, .004], color=INK, lw=7, solid_capstyle="butt"); ax.set_aspect("equal"); ax.axis("off")
ax2 = fig.add_axes([.21, .12, .24, .62])
for a, b in g.lines("海綿", 4, 4):
    diag = abs(a[0]-b[0]) > 1e-9 and abs(a[1]-b[1]) > 1e-9
    for k in (-8, -4, 0, 4, 8): ax2.plot([a[0]+k, b[0]+k], [-a[1], -b[1]], color=BLUE if diag else INK, lw=3 if diag else 4.5, solid_capstyle="round")
for s in (0, 4): ax2.plot([s, s], [0, -4], color=INK, lw=4.5)
ax2.set_xlim(-.05, 4.05); ax2.set_ylim(-4.05, .05); ax2.set_aspect("equal"); ax2.axis("off")
fig.text(.10, .86, "持ち手の形", ha="center", fontsize=14, color=INK, weight="bold"); fig.text(.33, .86, "網目を平らに開いた図", ha="center", fontsize=14, color=INK, weight="bold")
fig.text(.33, .78, "四角の格子に、2本1組の斜め線（青）", ha="center", fontsize=11.5, color=SUB)
D = [("棒1本（中まで詰まった）", "棒1本（中まで詰まった）", 6), ("ハチの巣", "ハチの巣（穴5.2cm）", 6), ("四角", "四角だけ（穴5.2cm）", 6), ("三角", "三角（穴6.0cm）", 3), ("かごめ", "かごめ（穴5.4cm）", 5), ("海綿", "天井の網（穴5.2cm）", 6)]
val = [g.test(k, .2, R, c)[0] for k, _, c in D]
ax3 = fig.add_axes([.655, .14, .30, .64]); y = range(len(D))[::-1]
ax3.barh(list(y), val, height=.56, color=[BLUE if k == "海綿" else GRAY for k, *_ in D])
for q, v, (k, nm, _) in zip(y, val, D):
    ax3.text(v+.5, q, f"{v:.1f} mm", va="center", fontsize=12.5, color=INK, weight="bold" if k == "海綿" else "normal"); print(nm, round(v, 2), "海綿の", round(v/val[-1], 2), "倍")
ax3.set_yticks(list(y)); ax3.set_yticklabels([nm for _, nm, _ in D], fontsize=12.5, color=INK); ax3.set_xlim(0, 31); ax3.set_xticks([]); ax3.tick_params(length=0)
for s in ("top", "right", "bottom"): ax3.spines[s].set_visible(False)
ax3.spines["left"].set_color("#d0d5dd")
fig.text(.53, .86, "横に引いた時の動き（短いほど揺れにくい）", fontsize=14, color=INK, weight="bold")
fig.text(.53, .045, "計算値。全部200g・長さ45.5cm、横の力64N、材料はナイロン程度（E＝2GPa）と仮定。\n持つ高さと向きを変えた平均。手が入る5〜6cmの穴でそろえた。三角は穴4.5cmなら3.3mm。", fontsize=10, color=SUB)
fig.text(.02, .94, "海綿をもとに並べ替えた天井の網の模様は、手が入る大きな穴があっても揺れにくい", fontsize=19, color=INK, weight="bold")
fig.savefig("fig_sponge.png")
