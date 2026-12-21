"""確かめ用の絵：上から見た網（ドア1か所の区間）。左＝今の列（0.75・1.4・2.05m）、右＝座席に近い列を90cmへ（0.9・1.4・1.9m）。
灰＝天井近くの骨、赤茶＝手と顔が届く下の部分（180cmまで）、点線＝背の高い人の体の中心が入れない円（網から16cm）。座席・ポール・ドアは car_dyn と同じ位置。"""
import json, sys, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
SP = sys.argv[1]; X0, X1, W = 4.85, 9.75, 2.8
fig, axs = plt.subplots(1, 2, figsize=(15, 5.2), dpi=150)
for ax, (f, title) in zip(axs, (("top_now.json", "今：列は壁から 0.75・1.4・2.05m"), ("top_r90.json", "変更案：列は壁から 0.9・1.4・1.9m"))):
    D = json.load(open(f"{SP}/{f}"))
    for a, b, up in D["segs"]:
        if X0-.05 <= (a[0]+b[0])/2 <= X1+.05: ax.plot([a[0], b[0]], [a[1], b[1]], color="#9ca3af" if up else "#b04618", lw=.5 if up else 1.0, zorder=2 if not up else 1)
    for sx0, sx1 in ((X0, 6.46), (8.14, X1)):
        for y0 in (0, W-.45): ax.add_patch(Rectangle((sx0, y0), sx1-sx0, .45, color="#d6d3d1", zorder=0))
    for tx, ty in D["tips"]:
        if X0 <= tx <= X1: ax.add_patch(Circle((tx, ty), .16, fill=False, ls=":", lw=.8, color="#374151", zorder=3))
    for px in (4.85, 6.46, 8.14, 9.75):
        for py in (.55, 2.25): ax.add_patch(Circle((px, py), .02, color="k", zorder=4))
    ax.plot([7.3-.65, 7.3+.65], [0, 0], color="#2563eb", lw=4); ax.plot([7.3-.65, 7.3+.65], [W, W], color="#2563eb", lw=4)
    ax.text(7.3, -.12, "ドア", ha="center", va="top", fontsize=9, color="#2563eb"); ax.text(5.65, .22, "座席", ha="center", va="center", fontsize=9)
    ax.set_xlim(X0, X1); ax.set_ylim(-.3, W+.1); ax.set_aspect("equal"); ax.set_title(title, fontsize=11); ax.set_xlabel("車両の長さの向き（m）"); ax.set_ylabel("幅の向き（m）")
fig.suptitle("上から見た網（ドア1か所の区間）　赤茶＝手と顔の高さの部分、点線＝背の高い人の体の中心が入れない範囲", fontsize=11)
fig.tight_layout(); fig.savefig("fig_row90_top.png")
