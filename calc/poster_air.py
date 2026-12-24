"""空気の案を入れた版の「押される力が3割減」の1枚（2026-12-23、チームの希望）。出力 figures/poster_*_air.png・poster_air_*.png・poster_lift_small.png・poster_morning_*.png
元の版の図（poster_figs.py の E）は変えない。形の出どころ：air/RESULTS_air.md（顔の近くから出す）、air/RESULTS_ret.md（吸う場所は天井のまま）、air/RESULTS_rack.md（荷棚の下から）"""
import poster_figs as F
from poster_figs import *


def bars():
    f = json.load(open("RESULTS_doortip.json"))["force"]; m = lambda c, k: statistics.mean(v[k] for kk, v in f.items() if kk.startswith(c+"_1.5_")); e = json.load(open("EXPLORE_realnow.json")); r = lambda k: 100*m("D1W", k)/statistics.mean(v[k] for q, v in e.items() if q.startswith("REAL_1.5_"))
    q = {z.split()[0]: float(z.split()[2]) for z in open("air/RESULTS_rackfl.txt", encoding="utf8") if z.startswith(("NOW", "RACKFL"))}
    rows = (("押される力", "みんなの平均", r("press"), "3割減", 1), ("押される力", "一番押される1割", r("top"), "2割減", 1), ("急ブレーキで", "よろける人", 100*7.3/23.3, "3分の1", 1), ("人の息を吸う量", "立つ人の平均", 100*q["RACKFL"]/q["NOW"], "約2割減", 2))
    H = 109; fig, ax = sheet(W, H); x0, K = 128, 2.5
    for i, (a, b, val, word, no) in enumerate((rows[3], *rows[:3])):
        y = H-13-i*27.4; c = BLUE if no == 1 else "#0284c7"; text(ax, 0, y+6, a, 31, ha="left"); text(ax, 0, y-6, b, 31, SUB if a != "急ブレーキで" else NAVY, ha="left")
        ax.add_patch(Rectangle((x0, y+.6), 100*K, 12, color=GRAY)); ax.add_patch(Rectangle((x0, y-12.6), val*K, 12, color=c))
        text(ax, x0+4, y+6.6, "今のつり革" if no == 1 else "今の空調", 28, SUB, ha="left"); text(ax, x0+4, y-6.6, "天井の網" if no == 1 else "顔に届く空気", 28, "white", ha="left"); text(ax, x0+val*K+5, y-6.6, word, 38, c, ha="left")
    save(fig, OUT+"E_air.png")


def reach_small():
    """背の高さの図を、5枚目の下半分に入る大きさで"""
    w, k = 384, 22.5; pw = 188; H = 23+S.ZC*k+13; fig, ax = sheet(w, H); fig.patch.set_facecolor(LIGHT); n = pw/k; HS = (1.50, 1.60, 1.72, 1.86)
    for x0, new, t in ((0, False, "今のつり革：多くは163cm"), (w-pw, True, "網：高さが続いている")):
        v = View(x0, 23, k); rect(ax, v, 0, 0, n, S.ZC, "white", 0); text(ax, x0, H-5.5, t, 32, ha="left")
        for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=4, zorder=6)
        T = [S.A*i for i in range(17)] if new else []; old = list(ax.lines)+list(ax.collections)
        if new: net(ax, v, T, z=5, lw=.6); clip = Rectangle((x0, 0), pw, H, transform=ax.transData); [q.set_clip_path(clip) for q in list(ax.lines)+list(ax.collections) if q.get_zorder() in (4, 5, 6, 7) and q not in old]
        else: a, b = v(0, 1.95), v(n, 1.95); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=4, zorder=5)
        for i, h in enumerate(HS):
            x = n*(i+.5)/4; good = True
            if new: tp = min(T, key=lambda q: abs(abs(q-x)-.24)); g = grip(tp, h, x)
            else:
                sx = x+.27 if i < 3 else x-.27; good = .90*h <= 1.63 <= 1.05*h; a, b = v(sx, 1.95), v(sx, 1.70); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=3, zorder=5); ax.add_patch(Circle(v(sx, 1.64), .065*k, fill=False, ec=SUB, lw=3, zorder=18)); g = (sx, 1.59)
            person(ax, v, x, h, (BLUE if good else "#9aa5b4"), g, "前", z=12); q = v(x, 0)[0]
            text(ax, q, 17, f"{round(h*100)}cm", 28, NAVY); ax.add_patch(Circle((q, 5.5), 4, fill=False, ec=BLUE, lw=5)) if good else text(ax, q, 5.5, "高すぎ" if h < 1.6 else "低すぎ", 30, RED)
    fig.savefig(OUT+"G_air.png", facecolor=LIGHT); plt.close(fig); MINPT.clear(); print("背の高さの図 高さ", round(H, 1))


def side_seated(ax, v, y, d, top):
    """長いすに座る人を横から。d：顔の向き（+1＝右）"""
    k = v.k; P = lambda a, q: v(y+d*a, q); limb = lambda p, r, c, z: ax.plot(*zip(*p), color=c, lw=2*r*k*72/25.4, solid_capstyle="round", solid_joinstyle="round", zorder=z)
    limb([P(.02, .52), P(.36, .52), P(.38, .06)], .065, "#8d9bb3", 7); limb([P(0, .60), P(0, .95)], .115, top, 7); limb([P(.03, .95), P(.12, .70), P(.28, .64)], .04, top, 8)
    limb([P(0, 1.03), P(0, 1.10)], .042, SKIN, 6); c = P(0, 1.19); R = .108*k
    ax.add_patch(Ellipse(c, 1.8*R, 2.08*R, color=SKIN, zorder=8)); ax.add_patch(Wedge((c[0], c[1]+R*.04), R, *((25, 235) if d > 0 else (-55, 155)), color="#6b6461", zorder=9))


def air(kind):
    """車両を横から切った図。now 今（天井から出して天井で吸う）／rack 荷棚の下から／floor 床の近くから、熱は上へ／tip 弱点への案（荷棚・床・真ん中の網の先から。air/RESULTS_tube.md の TUBE_IN）"""
    H, w, k = 130, 191, 54; fig, ax = sheet(w, H); v = View((w-2.8*k)/2, 3, k); top = v(0, S.ZC)[1]; L = lambda y, z: v(y, z)
    rect(ax, v, 0, 0, 2.8, S.ZC, "#f4f7fb", 0); nets = kind == "tip"
    for z in (0, S.ZC): ax.plot([L(0, z)[0], L(2.8, z)[0]], [L(0, z)[1]]*2, color=LINE, lw=5, zorder=6)
    for s in (0, 1):
        q = lambda y: 2.8-y if s else y
        ax.plot([L(q(0), 0)[0]]*2, [L(0, 0)[1], top], color=NAVY, lw=7, zorder=7); rect(ax, v, 2.8-.46 if s else 0, .30, .46, .14, "#b6c9e6", 2)
        side_seated(ax, v, q(.20), -1 if s else 1, TOPS[1 if s else 6])
        a, b = L(q(.02), 1.76), L(q(.40), 1.76); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=9, solid_capstyle="round", zorder=8)
        if kind in ("rack", "tip"):
            ax.add_patch(Circle(L(q(.36), 1.69), 3.2, color=SKY, zorder=29))
            for z1, dx in ((1.63, .27), (1.36, .20)): arrow(ax, L(q(.42), 1.66), L(q(.42+dx), z1), SKY, 7, 34, 28)
        if kind == "tip": ax.add_patch(Circle(L(q(.40), .20), 2.2, color=SKY, zorder=29)); arrow(ax, L(q(.44), .20), L(q(.76), .30), SKY, 4.5, 26, 28)
        if kind == "floor":
            ax.add_patch(Circle(L(q(.30), .17), 3.2, color=SKY, zorder=29)); arrow(ax, L(q(.34), .17), L(q(.74), .17), SKY, 7, 34, 28); arrow(ax, L(q(1.14), .14), L(q(1.14), .62), SKY, 7, 34, 28)
            for y, z in ((.62, 1.30), (1.14, 1.50)): arrow(ax, L(q(y), z), L(q(y), z+.42), "#f08a5d", 7, 34, 9.5)
        if kind == "now": arrow(ax, L(q(.62), 2.24), L(q(.62), 1.86), SKY, 7, 34, 28)
        if not nets: a, b = L(q(.98), 2.24), L(q(.98), 1.72); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=4, zorder=5); ax.add_patch(Circle(L(q(.98), 1.65), .065*k, fill=False, ec=SUB, lw=5, zorder=11))
    if nets:
        net(ax, v, [.9, 1.4, 1.9], axis=1, z=4, faint=True)
        for d in (-1, 1): ax.add_patch(Circle(L(1.4+d*.17, 1.82), 2.6, color=SKY, zorder=29)); arrow(ax, L(1.4+d*.17, 1.80), L(1.4+d*.22, 1.52), SKY, 7, 34, 28)
    for y, h, t, look, c in ((.88, 1.66, .90, "左", 0), (1.40, 1.74, None, "後", 2), (1.92, 1.60, 1.90, "右", 3)):
        g = None if t is None else grip(t, h, y) if nets else ((.98, 1.60) if y < 1.4 else (1.82, 1.60)); person(ax, v, y, h, TOPS[c], g, look, z=12)
    for y in (1.28, 1.52): arrow(ax, L(y, 1.98 if nets else 1.88), L(y, 2.25), RED, 7, 34, 28)
    if kind == "now":                                       # 息のこもり（顔のまわり）
        for y, z, R in ((.62, 1.50, .15), (1.14, 1.52, .13), (1.40, 1.78, .20), (1.66, 1.50, .13), (2.18, 1.47, .15), (.42, 1.22, .12), (2.38, 1.22, .12), (1.14, 1.80, .13), (1.66, 1.80, .13), (.85, 1.72, .12), (1.95, 1.72, .12)):
            ax.add_patch(Circle(L(y, z), R*k, color=RED, alpha=.24, lw=0, zorder=9.5))
    fig.savefig(OUT+f"air_{kind}.png", facecolor="white"); plt.close(fig); MINPT.clear()


def heat():
    """熱を外へ出す効率：天井からの今の方式を100として、床の近くから出す形は40%高い（文129）"""
    w, H = 190, 74; fig, ax = sheet(w, H); K = 1.3
    for i, (a, val, c, tc) in enumerate((("天井から（今）", 100, GRAY, SUB), ("床の近くから", 140, "#0284c7", "white"))):
        y = H-32-i*37; ax.add_patch(Rectangle((0, y), val*K, 29, color=c)); text(ax, 5, y+14.2, a, 36, tc, ha="left")
    fig.savefig(OUT+"air_heat.png", facecolor="white"); plt.close(fig); MINPT.clear()


def lift_small():
    """弱点の1枚に入れる、駅で網を持ち上げる図"""
    w, H, k = 191, 130, 54; fig, ax = sheet(w, H); v = View(0, 3, k); n = w/k; rect(ax, v, 0, 0, n, S.ZC, "#f4f7fb", 0)
    for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=5, zorder=6)
    T = [.24+S.A*i for i in range(7)]; net(ax, v, T, lift=.18, z=5)
    for x, h, c in ((.42, 1.66, 0), (1.22, 1.72, 2), (2.02, 1.54, 3)): person(ax, v, x, h, TOPS[c], None, "右", z=12, walk=True, lean=.03)
    arrow(ax, v(2.55, .95), v(3.25, .95), NAVY, 11, 58)
    for j in (0, 2, 4): arrow(ax, v(T[j]+.265, 1.80), v(T[j]+.265, 2.10), RED, 7, 40)
    fig.savefig(OUT+"lift_small.png", facecolor="white"); plt.close(fig); MINPT.clear()


def morning(new):
    """まとめの1枚：今の朝（押される・息がこもる）と、これからの朝（網につかまる・荷棚と床から空気）"""
    w, H, k = 191, 122, 51; fig, ax = sheet(w, H); v = View(0, 3, k); n = w/k; rect(ax, v, 0, 0, n, S.ZC, "#f4f7fb" if new else "#eef1f5", 0)
    for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=5, zorder=6)
    if new:
        T = [.24+S.A*i for i in range(8)]; net(ax, v, T, z=5); a, b = v(0, 1.80), v(n, 1.80); ax.plot([a[0], b[0]], [a[1], b[1]], color="#c3cfdf", lw=8, zorder=2)
        for x, h, j, look, c in ((.50, 1.66, 0, "左", 0), (1.03, 1.78, 1, "後", 2), (1.56, 1.54, 2, "前", 3), (2.09, 1.72, 3, "後", 5), (2.62, 1.60, 4, "前", 4), (3.15, 1.68, 5, "右", 1)): person(ax, v, x, h, TOPS[c], grip(T[j], h, x), look, z=12)
        for x in (.77, 1.30, 1.83, 2.36, 2.89): arrow(ax, v(x, 1.48), v(x, 1.19), SKY, 7, 34, 28); arrow(ax, v(x, .08), v(x, .42), SKY, 7, 34, 9.5)
    else:
        a, b = v(0, 1.95), v(n, 1.95); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=5, zorder=5)
        for x in (.42, 1.00, 2.76, 3.33): a = v(x, 1.95); b = v(x, 1.70); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=3.5, zorder=5); ax.add_patch(Circle(v(x, 1.63), .065*k, fill=False, ec=SUB, lw=4.5, zorder=16))
        for x, z, R in ((.45, 1.45, .15), (.98, 1.42, .13), (1.55, 1.62, .17), (2.17, 1.62, .17), (1.86, 1.80, .19), (2.78, 1.42, .13), (3.28, 1.45, .15)): ax.add_patch(Circle(v(x, z), R*k, color=RED, alpha=.24, lw=0, zorder=9.5))
        G = ("#9aa5b4", "#b3bcc8", "#8b97a8", "#a7b1be")
        for x, h, tt, look, c, ln in ((.17, 1.70, .42, "右", 0, .05), (.70, 1.62, .98, "後", 3, .08), (1.24, 1.78, 1.02, "右", 1, .15), (2.50, 1.76, 2.74, "左", 2, -.15), (3.04, 1.60, 2.80, "後", 0, -.08), (3.56, 1.68, 3.33, "左", 3, -.05)): person(ax, v, x, h, G[c], (tt, 1.58), look, z=10, lean=ln, pants="#6b7789", hair="#55606f", skin="#dcd3cc")
        person(ax, v, 1.86, 1.58, BLUE, None, "前", z=13)
        for a, b in ((1.18, 1.66), (2.56, 2.08)): arrow(ax, v(a, 1.08), v(b, 1.08), "white", 17, 66, 24); arrow(ax, v(a+(.02 if b > a else -.02), 1.08), v(b-(.03 if b > a else -.03), 1.08), RED, 10, 48)
    fig.savefig(OUT+f"morning_{'new' if new else 'now'}.png", facecolor="white"); plt.close(fig); MINPT.clear()


if __name__ == "__main__":
    bars(); reach_small(); lift_small(); heat(); morning(False); morning(True)
    for q in ("now", "rack", "floor", "tip"): air(q)
