"""ポスター8枚の図（紙の上の実寸、1目盛り＝1mm、幅396mm＝A3横の内側）。出力 figures/poster_*.png
数字の出どころ：3割減・2割減 網は RESULTS_doortip.json（H65、150%）、今のつり革は EXPLORE_realnow.json（150個・158〜180cm）／よろけ EXPLORE_brake.txt（SUDDEN、網110か所）／5倍以上 EXPLORE_diamond.txt（5.7倍、穴5cm以上・節が固い時）
／持ち上げ EXPLORE_doorlift.txt ／ 楽につかめる高さ 身長の90〜105%（文60）"""
import json, math, random, statistics, sys
from matplotlib.patches import FancyArrowPatch
from poster_draw import *
import car_dyn as d
OUT, W, RED = "figures/poster_", 396, "#e2583e"
def arrow(ax, a, b, c=BLUE, lw=5, ms=34, z=25): ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=c, lw=lw, shrinkA=0, shrinkB=0, zorder=z))
def rbox(ax, x, y, w, h, fc, r=4, **k): ax.add_patch(FancyBboxPatch((x+r, y+r), w-2*r, h-2*r, boxstyle=f"round,pad={r},rounding_size={r}", fc=fc, **{"ec": "none", "zorder": 1, **k}))
def rect(ax, v, x, z, w, h, c, zo=1): a = v(x, z); ax.add_patch(Rectangle(a, w*v.k, h*v.k, fc=c, ec="none", zorder=zo))


def hero():
    """A：乗ったらこう見える。長いすの側を通路から見た1両の一部"""
    H = 128; fig, ax = sheet(W, H); v = View(0, 5, 53); L = W/53
    rect(ax, v, 0, 0, L, S.ZC, "#f4f7fb", 0); rect(ax, v, 0, 0, L, .06, "#d5dce6"); ax.plot([0, W], [v(0, S.ZC)[1]]*2, color=LINE, lw=5, zorder=6)
    dx = 5.62                                              # ドアの真ん中
    for a, b in ((-.2, dx-.85), (dx+.85, L+.2)):
        rect(ax, v, a, .45, b-a, .50, "#c9d8ee"); rect(ax, v, a, .12, b-a, .33, "#b6c9e6")
        n = max(1, round((b-a)/1.55)); w = (b-a)/n
        for i in range(n): rect(ax, v, a+i*w+.06, 1.0, w-.12, .80, "#d8e8f7")
    rect(ax, v, dx-.65, .06, 1.3, 1.82, "#c3ccd8")
    for e in (-.60, .04): rect(ax, v, dx+e, .85, .56, .85, "#d8e8f7", 2)
    ax.plot([v(dx, 0)[0]]*2, [v(0, .06)[1], v(0, 1.88)[1]], color="#7b8798", lw=2, zorder=2)
    T = [.05+S.A*k for k in range(-1, 16)]; net(ax, v, T, z=5)
    rng = random.Random(5)
    for i, x in enumerate((.28, .75, 1.22, 1.69, 2.16, 2.63, 3.10, 3.57, 4.04, 4.50, 6.75, 7.22)): seated(ax, v, x, ("#c3cfde", "#d0d9e4", "#b7c6d9")[i % 3], hair="#8b8683", z=3, pants="#a3b1c6")
    C = [(.33, 1.62, "後"), (.85, 1.76, "後"), (1.40, 1.52, "右"), (1.93, 1.70, "後"), (2.45, 1.84, "左"), (2.98, 1.58, "後"), (3.50, 1.72, "前"), (4.03, 1.66, "後"), (4.58, 1.78, "右"), (5.10, 1.55, "後"), (5.62, 1.73, "後"), (6.15, 1.64, "左"), (6.67, 1.80, "後"), (7.20, 1.60, "後")]
    for i, (x, h, look) in enumerate(C):
        t = min(T, key=lambda q: abs(q-(x+(.26 if i % 2 else -.26)))); person(ax, v, x, h, TOPS[(i*3) % 7], grip(t, h, x), look, rng.choice(["#2a2320", "#1d1b1a", "#4a382f"]), z=12)
    save(fig, OUT+"A.png")


def car_top(ax, v, x0, x1, detail):
    SE = [(0, 1.38), (3.24, 6.46), (8.14, 11.36), (13.04, 16.26), (18.12, 19.5)]; Wd = d.CAR_W
    a = v(x0, 0); ax.add_patch(Rectangle(a, (x1-x0)*v.k, Wd*v.k, fc="#f8fafc", ec=LINE, lw=2, zorder=0))
    for p, q in SE:
        p, q = max(p, x0), min(q, x1)
        if q > p:
            for y in (0, Wd-.45): rect(ax, v, p, y, q-p, .45, "#d9e2ee")
    for c in d.DOORS:
        if x0 < c < x1:
            for y in (0, Wd): a, b = v(c-d.DOOR_HALF, y), v(c+d.DOOR_HALF, y); ax.plot([a[0], b[0]], [a[1], b[1]], color=NAVY, lw=12 if detail else 8, solid_capstyle="butt", zorder=8)
    for (x, y), door in [(t, False) for t in S.TIPS]+[(t, True) for t in S.DOOR]:
        if not x0+.05 < x < x1-.05: continue
        if detail:
            cell = S.door_cell(y) if door else S.CELL
            for lo, c, lw in ((False, PALE, .9), (True, BLUE, 2.0)):
                L = [v.pts([(x+a[0], y+a[1]), (x+b[0], y+b[1])]) for a, b, _ in cell if S.low(a, b) == lo]; L = [s for s in L if all(v(x0, 0)[0] <= p[0] <= v(x1, 0)[0] for p in s)]
                ax.add_collection(LineCollection(L, colors=c, linewidths=lw, zorder=3 if lo else 2))
        ax.add_patch(Circle(v(x, y), .085*v.k, fc=SKY if door else (BLUE if not detail else "none"), ec=SKY if door else BLUE, lw=2, zorder=6))


def plan():
    """B：並び（上から）と高さ（横から）"""
    H = 226; fig, ax = sheet(W, H); k = W/19.62; v = View(.06*k, 155, k)
    text(ax, 0, 219, "1両を上から見る", 34, ha="left"); ax.add_patch(Circle((262, 219), 2.4, color=BLUE)); text(ax, 267, 219, "3列", 32, BLUE, ha="left"); ax.add_patch(Circle((301, 219), 2.4, color=SKY)); text(ax, 306, 219, "ドアの前にも", 32, "#0284c7", ha="left")
    car_top(ax, v, 0, 19.5, False)
    x0, x1 = 4.87, 9.73; a = v(x0, -.12); ax.add_patch(Rectangle(a, (x1-x0)*k, 3.04*k, fill=False, ec=NAVY, lw=3, ls=(0, (4, 2)), zorder=9))
    u = View(2-x0*42, 5, 42); text(ax, 0, 134, "ドアの前を大きく", 34, ha="left"); car_top(ax, u, x0, x1, True)
    for y in (.225, 2.575): text(ax, *u(5.7, y), "座席", 32, SUB); 
    # 横から（幅の向き）
    w = View(224, 5, 49); rect(ax, w, 0, 0, 2.8, S.ZC, "#f4f7fb", 0); text(ax, 224, 134, "ドアの所を横から見る", 34, ha="left")
    ax.plot([w(0, 0)[0], w(2.8, 0)[0]], [w(0, S.ZC)[1]]*2, color=LINE, lw=5, zorder=6); ax.plot([w(0, 0)[0], w(2.8, 0)[0]], [w(0, 0)[1]]*2, color=LINE, lw=5, zorder=6)
    for y in (0, 2.8): ax.plot([w(y, 0)[0]]*2, [w(0, 0)[1], w(0, 1.87)[1]], color=NAVY, lw=10, solid_capstyle="butt", zorder=8)
    net(ax, w, [.9, 1.4, 1.9], axis=1, z=4); net(ax, w, [S.DOOR_Y, 2.8-S.DOOR_Y], axis=1, z=4)
    for x, h, t, look, c in ((.60, 1.60, .30, "左", 0), (1.15, 1.84, .90, "後", 2), (1.65, 1.50, 1.40, "前", 3), (2.20, 1.72, 1.90, "右", 5)): person(ax, w, x, h, TOPS[c], grip(t, h, x), look, z=12)
    a = w(2.8, 1.55); ax.plot([a[0]-10, a[0]+6], [a[1]]*2, color=BLUE, lw=3, zorder=20); text(ax, a[0]+7, a[1], "155", 34, BLUE, ha="left"); text(ax, a[0]+7, a[1]-12, "cm", 32, BLUE, ha="left")
    save(fig, OUT+"B.png")


def problem():
    """C：つかまれずに押される"""
    H = 112; Wc = 176; fig, ax = sheet(Wc, H); v = View(0, 3, 47); L = Wc/47
    rect(ax, v, 0, 0, L, 2.25, "#eef1f5", 0); ax.plot([0, Wc], [v(0, 2.25)[1]]*2, color=LINE, lw=5); ax.plot([0, Wc], [v(0, 1.95)[1]]*2, color=SUB, lw=5, zorder=5)
    for x in (.42, 1.00, 2.76, 3.33): a = v(x, 1.95); b = v(x, 1.70); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=3.5, zorder=5); ax.add_patch(Circle(v(x, 1.63), .065*47, fill=False, ec=SUB, lw=4.5, zorder=16))
    G = ("#9aa5b4", "#b3bcc8", "#8b97a8", "#a7b1be")
    for x, h, t, look, c, ln in ((.17, 1.70, .42, "右", 0, .05), (.70, 1.62, .98, "後", 3, .08), (1.24, 1.78, 1.02, "右", 1, .15), (2.50, 1.76, 2.74, "左", 2, -.15), (3.04, 1.60, 2.80, "後", 0, -.08), (3.56, 1.68, 3.33, "左", 3, -.05)): person(ax, v, x, h, G[c], (t, 1.58), look, z=10, lean=ln, pants="#6b7789", hair="#55606f", skin="#dcd3cc")
    person(ax, v, 1.86, 1.58, BLUE, None, "前", z=13)
    for a, b in ((1.18, 1.66), (2.56, 2.08)): arrow(ax, v(a, 1.08), v(b, 1.08), "white", 17, 66, 24); arrow(ax, v(a+(.02 if b > a else -.02), 1.08), v(b-(.03 if b > a else -.03), 1.08), RED, 10, 48)
    save(fig, OUT+"C.png")


def why():
    """D：海綿（論文の市松の模様） → 天井の網（海綿をヒントに並べ替えた模様） ＋ 傘の骨"""
    H = 164; fig, ax = sheet(W, H); X = (62, 198, 334); cy = 85
    # 海綿
    R = lambda y: (.55+.18*np.sin(1.3*(y+.2))-.36*(y < -.6)*(y+.6)**2)*52; Y = lambda y: cy+y*50
    ys, th = np.linspace(-1.05, 1.05, 12), np.linspace(-np.pi/2, np.pi/2, 9); P = lambda t, y: (X[0]+R(y)*np.sin(t), Y(y)+3.5*np.cos(t))
    for t in th: ax.plot(*P(t, np.linspace(ys[0], ys[-1], 90)), color=BLUE, lw=3)
    for y in ys: ax.plot(*P(np.linspace(-np.pi/2, np.pi/2, 60), y), color=BLUE, lw=3)
    n8, n11, tt = 8, 11, 1/(2+math.sqrt(2))                  # 文83の模様：傾き＋は偶数±t、傾き－は奇数±t → 斜めが交わるマスと空いたマスが市松（1マス＝角度・高さの1目盛り）
    for g in (1, -1):
        for m in range(-20+(g < 0), 22, 2):
            for c in (m+tt, m-tt):
                a = np.linspace(0, n8, 400); b = g*a+c; a, b = a[(b >= 0) & (b <= n11)], b[(b >= 0) & (b <= n11)]
                if len(a) > 1: ax.plot(*P(-np.pi/2+a*np.pi/n8, ys[0]+b*(ys[-1]-ys[0])/n11), color=BLUE, lw=1.7)
    ax.add_patch(Ellipse((X[0], 30), 92, 9, color="#d9e2ee", zorder=0))
    # 天井の網の模様（diag_lattice の「海綿」＝計算と全部の絵で使う形。論文の海綿そのものではない）
    n, s = 5, 21.; x0, y0 = X[1]-n*s/2, cy-n*s/2; clip = Rectangle((x0, y0), n*s, n*s, fc=LIGHT, ec="none", zorder=0); ax.add_patch(clip); t = math.sqrt(2)-1
    for i in range(n+1): ax.plot([x0+i*s]*2, [y0, y0+n*s], color=BLUE, lw=5, solid_capstyle="round"); ax.plot([x0, x0+n*s], [y0+i*s]*2, color=BLUE, lw=5, solid_capstyle="round")
    for g in (1, -1):
        for m in range(-12, 14, 2):
            for c in (m+t, m-t): u = np.array([-1, n+1]); ln = ax.plot(x0+u*s, y0+(g*u+c)*s, color=BLUE, lw=2.6)[0]; ln.set_clip_path(clip)
    # 傘
    b, Rr, Hd = cy+2, 56, 44; q = np.linspace(0, np.pi, 80); ax.fill(X[2]+Rr*np.cos(q), b+Hd*np.sin(q), color="#e3ebf5"); ph = np.linspace(0, np.pi/2, 40)
    for a in np.linspace(0, np.pi, 7): ax.plot(X[2]+Rr*np.cos(a)*np.sin(ph), b+Hd*np.cos(ph), color=BLUE, lw=6, solid_capstyle="round")
    ax.plot([X[2]]*2, [b+Hd+7, b-48], color=SUB, lw=7, solid_capstyle="round"); hk = np.linspace(0, -np.pi, 30); ax.plot(X[2]-7+7*np.cos(hk), b-48+7*np.sin(hk), color=SUB, lw=7, solid_capstyle="round")
    arrow(ax, (112, cy), (137, cy), BLUE, 9, 50); text(ax, 266, cy, "＋", 72, BLUE)
    for x, a, c in zip(X, ("深海の海綿", "天井の網", "忘れ物の傘"), ("細いガラスの骨のかご", "四角の中に斜めの骨", "戻らない傘の骨を使う")): text(ax, x, 155, a, 46); text(ax, x, 10, c, 33, SUB)
    save(fig, OUT+"D.png")


def result():
    """E：今のつり革を100としたとき"""
    f = json.load(open("RESULTS_doortip.json"))["force"]; m = lambda c, k: statistics.mean(v[k] for kk, v in f.items() if kk.startswith(c+"_1.5_")); e = json.load(open("EXPLORE_realnow.json")); r = lambda k: 100*m("D1W", k)/statistics.mean(v[k] for q, v in e.items() if q.startswith("REAL_1.5_"))
    rows = (("押される力", "みんなの平均", r("press"), "3割減"), ("押される力", "一番押される1割の人", r("top"), "2割減"), ("急ブレーキで", "よろける人", 100*7.3/23.3, "3分の1")); print([round(q[2], 1) for q in rows])
    H = 196; fig, ax = sheet(W, H); x0, K = 142, 2.42
    for i, (a, b, val, word) in enumerate(rows):
        y = H-32-i*66; text(ax, 0, y+8, a, 40, ha="left"); text(ax, 0, y-9, b, 38, SUB if i < 2 else NAVY, ha="left")
        ax.add_patch(Rectangle((x0, y+2), 100*K, 23, color=GRAY)); ax.add_patch(Rectangle((x0, y-25), val*K, 23, color=BLUE)); text(ax, x0+5, y+13.5, "今のつり革", 34, SUB, ha="left"); text(ax, x0+5, y-13.5, "天井の網", 34, "white", ha="left"); text(ax, x0+val*K+5, y-14, word, 72 if i == 0 else 56, BLUE, ha="left")
    save(fig, OUT+"E.png")


def lift():
    """F：駅に止まっている間だけ持ち上げる"""
    H = 172; fig, ax = sheet(W, H); k = 60; n = 191/k
    for x0, up, t in ((0, 0., "走っている時"), (205, .18, "駅に止まっている時")):
        v = View(x0, 17, k); rect(ax, v, 0, 0, n, S.ZC, "#f4f7fb", 0)
        for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=5, zorder=6)
        T = [.24+S.A*i for i in range(6)]; net(ax, v, T, lift=up, z=5); text(ax, x0, 164, t, 42, ha="left")
        if not up:
            for x, h, j, look, c in ((.50, 1.66, 0, "左", 0), (1.03, 1.78, 1, "後", 2), (1.56, 1.54, 2, "前", 3), (2.09, 1.72, 3, "後", 5), (2.62, 1.62, 4, "右", 4)): person(ax, v, x, h, TOPS[c], grip(T[j], h, x), look, z=12)
        else:
            for x, h, c in ((.42, 1.66, 0), (1.17, 1.72, 2), (1.92, 1.54, 3)): person(ax, v, x, h, TOPS[c], None, "右", z=12, walk=True, lean=.03)
            arrow(ax, v(2.35, .95), v(2.98, .95), NAVY, 11, 58)
            for j in (0, 2, 4): arrow(ax, v(T[j]+.265, 1.80), v(T[j]+.265, 2.10), RED, 7, 40)
        text(ax, x0+95, 6.8, "先の高さ 155cm" if not up else "先の高さ 173cm", 34, BLUE)
    save(fig, OUT+"F.png")


def reach():
    """G：つり革は高さが1つ、網は155cmから上に続く"""
    H = 176; fig, ax = sheet(W, H); k = 57; n = 191/k; HS = (1.50, 1.60, 1.72, 1.86)
    for x0, new, t in ((0, False, "今のつり革：多くは163cm"), (205, True, "網：高さが続いている")):
        v = View(x0, 28, k); rect(ax, v, 0, 0, n, S.ZC, "#f4f7fb", 0); text(ax, x0, 169, t, 40, ha="left")
        for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=5, zorder=6)
        T = [S.A*i for i in range(7)] if new else []
        old = list(ax.lines)+list(ax.collections)
        if new: net(ax, v, T, z=5); clip = Rectangle((x0, 0), 191, H, transform=ax.transData); [q.set_clip_path(clip) for q in list(ax.lines)+list(ax.collections) if q.get_zorder() in (4, 5, 6, 7) and q not in old]
        else: a, b = v(0, 1.95), v(n, 1.95); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=6, zorder=5)
        for i, h in enumerate(HS):
            x = (.36, 1.22, 1.98, 2.87)[i]; good = True
            if new: tp = min(T, key=lambda q: abs(abs(q-x)-.24)); g = grip(tp, h, x)
            else:
                sx = x+.27 if i < 3 else x-.27; good = .90*h <= 1.63 <= 1.05*h; a, b = v(sx, 1.95), v(sx, 1.70); ax.plot([a[0], b[0]], [a[1], b[1]], color=SUB, lw=4, zorder=5); ax.add_patch(Circle(v(sx, 1.64), .065*k, fill=False, ec=SUB, lw=5, zorder=18)); g = (sx, 1.59)
            person(ax, v, x, h, (BLUE if good else "#9aa5b4"), g, "前", z=12); q = v(x, 0)[0]
            text(ax, q, 21, f"{round(h*100)}cm", 32, NAVY); ax.add_patch(Circle((q, 7.5), 5.2, fill=False, ec=BLUE, lw=6)) if good else text(ax, q, 7.5, "高すぎ" if h < 1.6 else "低すぎ", 36, RED)
    save(fig, OUT+"G.png")


def world():
    """H：網は同じで、先の高さだけ国に合わせる。割合は EXPLORE_world.txt（身長は文114、楽につかめる高さは文60）"""
    H = 114; Ws, k = 122, 41.; fig, ax = sheet(W, H); n = Ws/k
    for x0, t, up, P in ((0, "日本 155cm", 0., ((.42, 1.72, "左"), (1.08, 1.58, "後"), (1.74, 1.66, "前"), (2.44, 1.54, "右"))),
                         (134, "バングラデシュ 150cm", -.05, ((.42, 1.64, "後"), (1.08, 1.51, "左"), (1.74, 1.57, "右"), (2.44, 1.46, "前")))):
        v = View(x0, 4, k); rect(ax, v, 0, 0, n, S.ZC, "#f4f7fb", 0); text(ax, x0, 107, t, 34, NAVY if not up else BLUE, ha="left"); T = [.18+S.A*i for i in range(6)]
        old = list(ax.lines)+list(ax.collections); net(ax, v, T, lift=up, z=5); clip = Rectangle((x0, 0), Ws, H, transform=ax.transData); [q.set_clip_path(clip) for q in list(ax.lines)+list(ax.collections) if q not in old]
        for z in (0, S.ZC): a, b = v(0, z), v(n, z); ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=5, zorder=6)
        for i, (x, h, look) in enumerate(P): t_ = min(T, key=lambda q: abs(abs(q-x)-.24)); person(ax, v, x, h, TOPS[(i*2+(3 if up else 0)) % 7], grip(t_, h, x, up), look, z=12)
        a = v(0, 1.55+up); ax.plot([a[0], a[0]+Ws], [a[1]]*2, color=RED, lw=2.6, ls=(0, (4, 3)), zorder=9)
    x = 272; text(ax, x, 107, "高すぎて届きにくい", 34, ha="left"); text(ax, x, 92, "バングラデシュの女性", 34, ha="left")
    text(ax, x, 64, "つり革\n163cm", 32, SUB, ha="left", linespacing=1.15); text(ax, W-1, 64, "8割", 62, SUB, ha="right")
    text(ax, x, 21, "網\n150cm", 32, BLUE, ha="left", linespacing=1.15); text(ax, W-1, 21, "1割未満", 62, BLUE, ha="right"); arrow(ax, (W-20, 51), (W-20, 35), BLUE, 9, 46)
    save(fig, OUT+"H.png")


def mark():
    """A：D のマーク（題の絵 fig_title.py と同じ形・同じ網の模様）"""
    from matplotlib.path import Path as MP
    from matplotlib.patches import PathPatch
    w, h, th, g = 96, 114, 27, 9.5; fig, ax = sheet(w, h)
    def D(x, y, hh, ww): r = hh/2; t = np.linspace(-np.pi/2, np.pi/2, 80); sx = x+ww-r; return [(x, y), (sx, y)]+[(sx+r*np.cos(a), y+r+r*np.sin(a)) for a in t]+[(x, y+hh)]
    o, i = D(1.5, 1.5, h-3, w-3), D(1.5+th, 1.5+th, h-3-2*th, w-3-2*th)[::-1]; c = lambda q: [MP.MOVETO]+[MP.LINETO]*(len(q)-1)+[MP.CLOSEPOLY]
    P = MP(o+o[:1]+i+i[:1], c(o)+c(i)); clip = PathPatch(P, fc=LIGHT, ec="none"); ax.add_patch(clip); L = []
    for k in np.arange(1.5, h+w, g): L += [([k, k], [0, h]), ([0, w], [k, k])]
    D2 = [([1.5-g, 1.5+13*g], [1.5+(e*u+m+q)*g for u in (-1, 13)]) for e in (1, -1) for m in range(-28, 30, 2) for q in (2**.5-1, 1-2**.5)]
    for q, lw in ((L, 3.2), (D2, 1.8)):
        for x, y in q: ax.plot(x, y, color=BLUE, lw=lw)[0].set_clip_path(clip)
    ax.add_patch(PathPatch(P, fc="none", ec=BLUE, lw=6)); save(fig, OUT+"mark.png")


if __name__ == "__main__":
    F = {"mark": mark, "A": hero, "B": plan, "C": problem, "D": why, "E": result, "F": lift, "G": reach, "H": world}
    for k in (sys.argv[1:] or F): F[k]()
