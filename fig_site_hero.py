"""ホームページの先頭の絵に空気を足す。3枚を重ねる：hero-back.webp（車内と荷棚と網）、hero-air.svg（空気の流れ、動く）、hero-front.webp（立つ人、背景は透明）。
deep-flow.svg は、同じ画面の網の線画の後ろに敷く空気の流れ（横から入り、上へ抜ける）。
青＝荷棚の下・座席の下・ドアの前の天井から出る空気、赤＝天井で吸う空気。向きだけを描いた絵で、速さや量は表さない。
実行: python -X utf8 fig_site_hero.py 出力フォルダ"""
import sys, io
from pathlib import Path
from PIL import Image
import poster_figs as F
from poster_figs import *
DST = Path(sys.argv[1]); WPX, HPX, HMM, K = 1800, 571, 128, 53
PX = WPX/W; FULL, CROP = round(HMM*PX), 7               # 上の余白だけ落とす
X = lambda x: x*K*PX; Y = lambda z: (HMM-5-z*K)*PX-CROP
DOOR, L = 5.62, W/K
RACKS = ((-.2, DOOR-.90), (DOOR+.90, L+.2))
BLUE_AIR, RED_AIR = "#0ea5e9", "#e2583e"; SKY_AIR, WARM_AIR = "#38a3e8", "#f3c6b9"


def layers():
    """hero() をそのまま描かせ、立つ人だけを別に取り出す"""
    got, front = [], []; save, person = F.save, F.person
    def grab(ax, *a, **k): old = set(ax.get_children()); person(ax, *a, **k); front.extend(q for q in ax.get_children() if q not in old)
    F.save, F.person = lambda fig, name: got.append(fig), grab
    try: F.hero()
    finally: F.save, F.person = save, person
    return got[0], front


def equip(ax):
    v = View(0, 5, K)
    for a, b in RACKS:
        rect(ax, v, a, 1.56, b-a, .13, "#7cc9f3", 2.2); rect(ax, v, a, 1.69, b-a, .045, "#64748b", 2.4)
        rect(ax, v, a, .16, b-a, .06, "#7cc9f3", 2.3)
    rect(ax, v, DOOR-.62, S.ZC-.055, 1.24, .055, BLUE_AIR, 8)


def put(fig, name, **kw):
    b = io.BytesIO(); fig.savefig(b, **kw); b.seek(0); im = Image.open(b).convert("RGBA").resize((WPX, FULL), Image.LANCZOS).crop((0, CROP, WPX, HPX+CROP))
    (im if kw.get("transparent") else im.convert("RGB")).save(DST/name, quality=84, method=6)


def air():
    P = []; add = lambda c, d, tip: P.append(f'<path class="{c}" style="animation-delay:-{len(P)*.7%2.8:.1f}s" d="{d}{tip}"/>')
    head = lambda x, y, s: f"M{x-11:.0f} {y-13*s:.0f}L{x:.0f} {y:.0f}L{x+11:.0f} {y-13*s:.0f}"
    wave = lambda x, y0, y1, a: f"M{x:.0f} {y0:.0f}C{x+a:.0f} {y0+(y1-y0)*.33:.0f} {x-a:.0f} {y0+(y1-y0)*.66:.0f} {x:.0f} {y1:.0f}"
    P += [f'<rect x="{X(a):.0f}" y="{Y(1.56):.0f}" width="{X(b)-X(a):.0f}" height="{Y(.98)-Y(1.56):.0f}" fill="url(#g)"/>' for a, b in RACKS]
    tips = [.05+S.A*k for k in range(15)]; heads = [.33+.5295*i for i in range(14)]
    for i, x in enumerate(tips):                         # 網の先のすぐ下＝人と人の間
        if abs(x-DOOR) > .95: add("in", wave(X(x), Y(1.47), Y(1.16), 16*(-1)**i), head(X(x), Y(1.14), 1))
    for i, x in enumerate(heads):                        # 頭の真上＝網と網の間
        if abs(x-DOOR) > .7: add("out", wave(X(x), Y(1.93), Y(2.17), 12*(-1)**i), head(X(x), Y(2.19), -1))
        else: add("in", wave(X(x), Y(2.17), Y(1.95), 12*(-1)**i), head(X(x), Y(1.92), 1))
    css = ('path{fill:none;stroke-width:8;stroke-linecap:round;stroke-linejoin:round;animation:2.8s ease-in-out infinite}'
           f'.in{{stroke:{BLUE_AIR};animation-name:d}}.out{{stroke:{RED_AIR};animation-name:u}}'
           '@keyframes d{0%,100%{opacity:.45;transform:translateY(-7px)}50%{opacity:1;transform:translateY(7px)}}'
           '@keyframes u{0%,100%{opacity:.45;transform:translateY(7px)}50%{opacity:1;transform:translateY(-5px)}}'
           '@media (prefers-reduced-motion:reduce){path{animation:none!important}}')
    (DST/"hero-air.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WPX} {HPX}" width="{WPX}" height="{HPX}"><style>{css}</style><linearGradient id="g" x2="0" y2="1"><stop stop-color="{BLUE_AIR}" stop-opacity=".34"/><stop offset="1" stop-color="{BLUE_AIR}" stop-opacity="0"/></linearGradient>{"".join(P)}</svg>\n', encoding="utf-8", newline="\n")



def flow():
    """網の線画（deep-sponge.svg、620×1080）と同じ枠に、横から網を抜けて上へ吸われる空気を描く"""
    def curve(p):                                        # 点をなめらかに結ぶ（Catmull-Rom → 3次ベジエ）
        q = [p[0], *p, p[-1]]; d = f"M{p[0][0]:.0f} {p[0][1]:.0f}"
        for a, b, c, e in zip(q, q[1:], q[2:], q[3:]): d += "C"+" ".join(f"{v:.0f}" for v in (b[0]+(c[0]-a[0])/6, b[1]+(c[1]-a[1])/6, c[0]-(e[0]-b[0])/6, c[1]-(e[1]-b[1])/6, *c))
        return d
    thin, run = [], []
    for k, (side, y, top) in enumerate(((-1, 590, .08), (1, 540, .14), (-1, 450, .24), (1, 390, .30), (-1, 310, .42), (1, 250, .47))):
        for j in range(5):
            w = (j-2)*9; X0 = lambda u: 330+side*u; end = 235*top
            d = curve([(X0(345), y+34+w*1.5), (X0(235), y+20+w*1.3), (X0(140), y-22+w), (X0(end+38+w*.5), y-105+w*.5), (X0(end+w*.9), y-215), (X0(end+8+w*1.3), min(y-330, 30)), (X0(end+w*1.6), -60)])
            thin.append(f'<path d="{d}"/>')
            if j % 2 == 0: run.append(f'<path class="m" pathLength="100" style="animation-delay:-{(k*1.7+j*.9)%7:.1f}s" d="{d}"/>')
    grad = f'<linearGradient id="G" gradientUnits="userSpaceOnUse" x1="0" y1="600" x2="0" y2="60"><stop stop-color="{SKY_AIR}"/><stop offset=".6" stop-color="{SKY_AIR}"/><stop offset="1" stop-color="{WARM_AIR}"/></linearGradient>'
    css = ('path{fill:none;stroke-linecap:round;stroke-width:1.6;opacity:.6;stroke:url(#G)}'
           '.m{stroke-width:4;opacity:1;stroke-dasharray:9 91;animation:f 7s linear infinite}@keyframes f{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}'
           '@media (prefers-reduced-motion:reduce){.m{animation:none;stroke-dashoffset:45}}')
    (DST/"deep-flow.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 1080" width="620" height="1080"><style>{css}</style>{grad}{"".join(thin+run)}</svg>\n', encoding="utf-8", newline="\n")


if __name__ == "__main__":
    fig, front = layers(); ax = fig.axes[0]
    for q in front: q.set_visible(False)
    equip(ax); put(fig, "hero-back.webp", facecolor="white")
    for q in ax.get_children(): q.set_visible(q in front)
    put(fig, "hero-front.webp", transparent=True); plt.close(fig); air(); flow()
