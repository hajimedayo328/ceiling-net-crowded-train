"""上から見た網（118か所）。上＝1両全体、下＝ドア1か所の区間を大きく。形は net_shape.py（ALL＝110＋ドアの前8）。
赤茶＝手と顔が届く下の部分（180cmまで）、薄い色＝天井近くの骨、青い丸＝ドアの前に足した先（H65、RESULTS_doortip.md）。座席・ポール・ドアは car_dyn と同じ位置。出力 fig_top.png"""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Rectangle, Circle
import net_shape as S, car_dyn as d
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
W, L = d.CAR_W, 19.5; SEATS = [(0, 1.38), (3.24, 6.46), (8.14, 11.36), (13.04, 16.26), (18.12, 19.5)]; DOORC = "#1f6fd1"; NEW = "#0e7490"
def base(ax, x0, x1):
    for a, b in SEATS:
        a, b = max(a, x0), min(b, x1)
        if b > a:
            for y0 in (0, W-.45): ax.add_patch(Rectangle((a, y0), b-a, .45, color="#d6d3d1", zorder=0))
    for c in d.DOORS:
        if x0 < c < x1:
            for y in (0, W): ax.plot([c-d.DOOR_HALF, c+d.DOOR_HALF], [y, y], color=DOORC, lw=5, solid_capstyle="butt", zorder=5)
    for a, b in SEATS:
        for e in (a, b):
            if 0 < e < L and x0 <= e <= x1:
                for y in (.55, W-.55): ax.add_patch(Circle((e, y), .025, color="#111827", zorder=6))
    ax.add_patch(Rectangle((x0, 0), x1-x0, W, fill=False, lw=1.2, color="#6b7280", zorder=4))
def segs(ax, x0, x1, detail):
    for (x, y), door in [(t, False) for t in S.TIPS]+[(t, True) for t in S.DOOR]:
        if detail and not (x0-.1 < x < x1+.1): continue
        if not (x0-.4 < x < x1+.4): continue
        cell = S.door_cell(y) if door else S.CELL
        if detail:
            for a, b, _ in cell:
                lo = S.low(a, b); ax.plot([x+a[0], x+b[0]], [y+a[1], y+b[1]], color=("#b04618" if lo else "#e7b48a"), lw=(1.1 if lo else .45), zorder=(3 if lo else 1))
        ax.add_patch(Circle((x, y), .085 if not detail else .075, fill=door, color=NEW if door else "#b04618", lw=(0 if door else 1.4 if detail else 1.0), zorder=7, alpha=(.9 if door else 1)))
fig = plt.figure(figsize=(16, 9.2), dpi=170); g = fig.add_gridspec(2, 1, height_ratios=(1, 1.75), hspace=.28)
ax = fig.add_subplot(g[0]); base(ax, 0, L); segs(ax, 0, L, False)
ax.set_xlim(-.2, L+.2); ax.set_ylim(-.35, W+.35); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("1両全体（上から）：網の先 118か所 ＝ 列3本の110か所（赤茶の輪）＋ ドアの前の8か所（青緑の丸）", fontsize=13, loc="left")
X0, X1 = 4.85, 9.75; bx = fig.add_subplot(g[1]); base(bx, X0, X1); segs(bx, X0, X1, True)
for y, t in ((S.ROWS[0], "列 0.9m"), (S.ROWS[1], "列 1.4m"), (S.ROWS[2], "列 1.9m"), (S.DOOR_Y, "ドアの前 0.3m")):
    bx.text(X1+.06, y, t, va="center", fontsize=11, color=NEW if "ドア" in t else "#374151", zorder=9)
bx.add_patch(Rectangle((X1, -.3), 1.0, W+.5, color="white", zorder=8)); bx.add_patch(Rectangle((X0-1, -.3), 1.0, W+.5, color="white", zorder=8))
bx.set_xlabel("車両の長さの向き（m）\n\n青緑の丸＝ドアの前に足した先（ドアの真ん中・壁から30cm）。ドアの前に立つ人の8割は、今の3本の列には手が届かない（35cm以内に先が無い）。青い太線＝ドア", fontsize=11)
bx.text(5.65, .22, "座席", ha="center", va="center", fontsize=11, color="#57534e")
bx.set_xlim(X0, X1+.75); bx.set_ylim(-.32, W+.08); bx.set_aspect("equal"); bx.set_ylabel("幅の向き（m）", fontsize=11)
bx.set_title("ドア1か所の区間を大きく：赤茶の太い線＝手と顔が届く部分（180cmまで）、薄い線＝天井近くの網、黒い点＝ポール", fontsize=12, loc="left")
fig.savefig("fig_top.png", bbox_inches="tight", facecolor="white"); print("ok")
