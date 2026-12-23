"""ホームページの空気の図2枚（探索）：air-door.webp＝ドアの所の断面、air-top.webp＝1両を真上から見た口の並び。並べ方と割合は air/EXPLORE_spacing.txt。
実行: python -X utf8 fig_site_air.py 出力フォルダ"""
import sys, io
from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from PIL import Image
import poster_figs as F
from poster_figs import *
import tokyo_car as tc, car_holding as ch
DST = Path(sys.argv[1]); BLUE2, SKY2 = "#1b4bc4", "#38a3e8"


def put(fig, name, w, h, **kw):
    b = io.BytesIO(); fig.savefig(b, facecolor="white", **kw); plt.close(fig); b.seek(0)
    Image.open(b).convert("RGB").resize((w, h), Image.LANCZOS).save(DST/name, quality=88, method=6); F.MINPT.clear()


def door():
    H, w, k = 130, 191, 54; fig, ax = sheet(w, H); v = View((w-2.8*k)/2, 3, k); L = lambda y, z: v(y, z)
    rect(ax, v, 0, 0, 2.8, S.ZC, "#f4f7fb", 0)
    for z in (0, S.ZC): ax.plot([L(0, z)[0], L(2.8, z)[0]], [L(0, z)[1]]*2, color=LINE, lw=5, zorder=6)
    for y in (0, 2.8):
        ax.plot([L(y, 0)[0]]*2, [L(0, 0)[1], L(0, S.ZC)[1]], color=NAVY, lw=7, zorder=7); s = .05 if y == 0 else -.05
        a, b = L(y+s, .02), L(y+s, 1.88); ax.plot([a[0], b[0]], [a[1], b[1]], color="#b6c9e6", lw=9, solid_capstyle="butt", zorder=6)
    for y0 in (.28, 2.12):
        rect(ax, v, y0, S.ZC-.05, .40, .05, SKY, 8)
        for d in (.08, .32): arrow(ax, L(y0+d, 2.20), L(y0+d, 1.86), SKY, 7, 34, 28)
    for y, h, look, c in ((.36, 1.60, "右", 3), (.88, 1.66, "左", 0), (1.40, 1.74, "後", 2), (1.92, 1.58, "右", 1), (2.44, 1.64, "左", 6)): person(ax, v, y, h, TOPS[c], None, look, z=12)
    for y in (1.28, 1.52): arrow(ax, L(y, 1.90), L(y, 2.25), RED, 7, 34, 28)
    put(fig, "air-door.webp", 1000, 681)


def top():
    W, Lc = ch.CAR_W, ch.CAR_L; fig = plt.figure(figsize=(18, 2.9)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-.18, Lc+.18); ax.set_ylim(W/2-(Lc+.36)*2.9/36, W/2+(Lc+.36)*2.9/36); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), Lc, W, fc="#f4f7fb", ec="#93a5c0", lw=2)); ax.add_patch(Rectangle((.25, W/2-.13), Lc-.5, .26, fc="#f3c6b9"))
    for a, b in tc.tokyo_seats():
        for lo in (True, False):
            y = lambda q: q if lo else W-q
            ax.add_patch(Rectangle((a, min(y(0), y(.45))), b-a, .45, fc="#d6e0ee")); ax.add_patch(Rectangle((a+.04, min(y(.33), y(.45))), b-a-.08, .12, fc=BLUE2, zorder=5))
            n = max(2, round((b-a)/.8))
            for i in range(n):
                x = a+(i+.5)*(b-a)/n; ax.annotate("", xy=(x, y(1.02)), xytext=(x, y(.50)), arrowprops=dict(arrowstyle="-|>", color=BLUE2, lw=2.6, mutation_scale=18), zorder=6)
    for d in ch.DOORS:
        for lo in (True, False):
            y = 0 if lo else W; ax.plot([d-.65, d+.65], [y, y], color="#0b1f42", lw=9, solid_capstyle="butt", zorder=7)
            ax.add_patch(FancyBboxPatch((d-.65, .30 if lo else W-.62), 1.3, .32, boxstyle="round,pad=0,rounding_size=.08", fc=SKY2, ec="none", zorder=5))
    put(fig, "air-top.webp", 1800, 290, dpi=200)


if __name__ == "__main__": door(); top()
