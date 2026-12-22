"""探索：天井から下げた筒の網目は、模様で揺れにくさがどれだけ違うか（同じ重さで比べる）。
3次元の骨組み計算（線形・はり要素）。上端は固定、手は片側の4cm以内の節点に横の力。実行: python -X utf8 diag_lattice.py"""
import math, sys
import numpy as np

E, NU, RHO = 2.0e9, .35, 1150.0        # ナイロン程度（仮定）。順位は E によらない
PIPE, LOW = 1.905, 1.45
L = PIPE-LOW
F = 64.0                               # 手にかかる横の力 N（比較用）


def lines(kind, n, m):
    """展開図（u は周方向 0..n で周期、v は下向き 0..m）の線。"""
    S = []
    H = lambda vs: S.extend([((0, v), (n, v)) for v in vs])
    V = lambda: S.extend([((i, 0), (i, m)) for i in range(n)])
    def D(s, cs):                      # v = ±s*u + c
        for c in cs:
            for g in (1, -1):
                S.append(((-c/(g*s), 0), ((m-c)/(g*s), m)))
    if kind == "縦の棒だけ": V()
    if kind == "四角": H(range(1, m)); V()
    if kind == "四角＋全部に×": H(range(1, m)); V(); D(1, range(n))
    # 注意（2026-12-22）：この「海綿」は論文［文83］の市松の模様ではない（斜め2方向の偶奇がそろい、全マスに傾いた長方形が入る）。天井の網はこの形。正しい模様は diag_diamond.py
    if kind == "海綿": H(range(1, m)); V(); t = math.sqrt(2)-1; D(1, [x for k in range(0, n, 2) for x in (k+t, k-t)])
    if kind == "ひし形（らせん）": D(1, range(n))
    if kind == "三角": H(range(1, m)); D(2, range(0, 2*n, 2))
    if kind == "かごめ": H([k+.5 for k in range(m)]); D(2, range(0, 2*n, 2))
    if kind == "ハチの巣":
        for k in range(m):
            for i in range(n):
                a = i+(k % 2)/2
                S += [((a, k), (a+.5, k+1/3)), ((a+1, k), (a+.5, k+1/3)), ((a+.5, k+1/3), (a+.5, k+1))]
    S += [((0, m), (n, m)), ((0, 0), (n, 0))]
    return S


def mesh(kind, n, m):
    """周期の u で線どうしの交点を全部節点にする。"""
    S = lines(kind, n, m); ext = []
    for (a, b) in S:
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        for k in range(math.floor(-hi/n)-1, math.ceil((n-lo)/n)+2):
            p, q = (a[0]+k*n, a[1]), (b[0]+k*n, b[1])
            if max(p[0], q[0]) >= -1e-9 and min(p[0], q[0]) <= n+1e-9: ext.append((p, q))
    key = lambda u, v: (round((u % n)*1e6) % round(n*1e6), round(v*1e6))
    idx, el = {}, set()
    for (p, q) in S:
        d = (q[0]-p[0], q[1]-p[1]); ts = {0.0, 1.0}
        reach = [(a, b, k) for (a, b) in S for k in range(-math.ceil((abs(d[0])+m+n)/n)-2, math.ceil((abs(d[0])+m+n)/n)+3)]
        for a, b, k in reach:
            a, b = (a[0]+k*n, a[1]), (b[0]+k*n, b[1]); e = (b[0]-a[0], b[1]-a[1]); w = (a[0]-p[0], a[1]-p[1])
            det = d[0]*e[1]-d[1]*e[0]
            if abs(det) < 1e-9: continue
            t = (w[0]*e[1]-w[1]*e[0])/det; s = (w[0]*d[1]-w[1]*d[0])/det
            if -1e-7 <= t <= 1+1e-7 and -1e-7 <= s <= 1+1e-7: ts.add(min(1, max(0, t)))
        ts = sorted(ts); ts = [t for i, t in enumerate(ts) if i == 0 or t-ts[i-1] > 1e-6]
        ids = [idx.setdefault(key(p[0]+t*d[0], p[1]+t*d[1]), len(idx)) for t in ts]
        el |= {(min(x, y), max(x, y)) for x, y in zip(ids, ids[1:]) if x != y}
    uv = [None]*len(idx)
    for (u, v), i in idx.items(): uv[i] = (u/1e6, v/1e6)
    return uv, sorted(el)


def solve(X, el, mass, loads, fixed, od=None):
    ln = np.array([np.linalg.norm(X[j]-X[i]) for i, j in el]); A = mass/(RHO*ln.sum())
    if od:  ro = od/2; ri = math.sqrt(ro*ro-A/math.pi); I = math.pi/4*(ro**4-ri**4); c = ro
    else:   c = math.sqrt(A/math.pi); I = A*A/(4*math.pi)
    J, G = 2*I, E/(2*(1+NU)); N = 6*len(X); K = np.zeros((N, N)); store = []
    for (i, j), l in zip(el, ln):
        x = (X[j]-X[i])/l; r = np.array([0, 0, 1.]) if abs(x[2]) < .9 else np.array([1., 0, 0])
        y = np.cross(r, x); y /= np.linalg.norm(y); R = np.array([x, y, np.cross(x, y)]); T = np.kron(np.eye(4), R)
        k = np.zeros((12, 12)); a, t = E*A/l, G*J/l
        k[0, 0] = k[6, 6] = a; k[0, 6] = k[6, 0] = -a; k[3, 3] = k[9, 9] = t; k[3, 9] = k[9, 3] = -t
        b = E*I/l**3
        for (p, q, s) in ((1, 5, 1), (2, 4, -1)):
            ix = [p, q, p+6, q+6]; k[np.ix_(ix, ix)] += b*np.array([[12, s*6*l, -12, s*6*l], [s*6*l, 4*l*l, -s*6*l, 2*l*l], [-12, -s*6*l, 12, -s*6*l], [s*6*l, 2*l*l, -s*6*l, 4*l*l]])
        g = np.r_[6*i:6*i+6, 6*j:6*j+6]; K[np.ix_(g, g)] += T.T@k@T; store.append((g, k@T))
    free = np.setdiff1d(np.arange(N), [6*i+q for i in fixed for q in range(6)])
    U = np.zeros((N, loads.shape[1])); U[free] = np.linalg.solve(K[np.ix_(free, free)], loads[free])
    sig = 0
    for g, kt in store:
        f = kt@U[g]; s = [np.abs(f[o])/A+np.hypot(f[o+4], f[o+5])*c/I for o in (0, 6)]; sig = max(sig, np.max(s))
    return U, 2*c*1000, sig/1e6


def test(kind, mass=.2, R=.05, n=8):
    h = {"三角": .866, "かごめ": .866, "ハチの巣": .866}.get(kind, 1.0)*2*math.pi*R/n
    if kind in ("棒1本（中まで詰まった）", "パイプ1本（太さ32mm）"):
        X = np.array([[0, 0, -L*k/20] for k in range(21)]); el = [(k, k+1) for k in range(20)]; fixed = [0]; od = .032 if "32" in kind else None
    else:
        m = max(2, round(L/h)); uv, el = mesh(kind, n, m); od = None
        X = np.array([[R*math.cos(2*math.pi*u/n), R*math.sin(2*math.pi*u/n), -L*v/m] for u, v in uv]); fixed = [i for i, (u, v) in enumerate(uv) if v < 1e-9]
    free = [i for i in range(len(X)) if i not in fixed]; P, W = [], []
    for z in (1.50, 1.55, 1.60, 1.65, 1.70, 1.75):            # 手の高さ
        for th in np.arange(0, 2*math.pi, math.pi/6):
            g = np.array([0 if od or len(el) == 20 else R*math.cos(th), 0 if od or len(el) == 20 else R*math.sin(th), z-PIPE])
            d = np.linalg.norm(X[free]-g, axis=1); near = [free[i] for i in np.where(d <= .04)[0]] or [free[int(d.argmin())]]
            for ph in np.arange(0, math.pi, math.pi/4):
                f = np.zeros(6*len(X)); q = np.array([math.cos(ph), math.sin(ph), 0])
                for i in near: f[6*i:6*i+3] += F*q/len(near)
                P.append(f); W.append((near, q))
    U, dia, sig = solve(X, el, mass, np.array(P).T, fixed, od)
    s = np.array([np.mean([U[6*i:6*i+3, k]@q for i in near]) for k, (near, q) in enumerate(W)])*1000
    return s.mean(), s.max(), dia, sig, len(X), len(el)


KINDS = ["棒1本（中まで詰まった）", "パイプ1本（太さ32mm）", "縦の棒だけ", "四角", "ハチの巣", "ひし形（らせん）", "三角", "かごめ", "四角＋全部に×", "海綿"]
if __name__ == "__main__":
    # 確かめ：片持ちばりの公式 F l^3/(3EI)
    X = np.array([[0, 0, -L*k/20] for k in range(21)]); f = np.zeros((126, 1)); f[120, 0] = F
    U, dia, _ = solve(X, [(k, k+1) for k in range(20)], .2, f, [0]); I = math.pi*(dia/2000)**4/4
    print("確かめ（公式との比）", U[120, 0]/(F*L**3/(3*E*I)))
    pend = [F*(PIPE-z)/100*1000 for z in (1.50, 1.55, 1.60, 1.65, 1.70, 1.75)]
    print(f"参考：ひも1本（ぶら下がる力100N）の振れ 平均 {sum(pend)/6:.0f} mm")
    for mass, R, n in ((.2, .05, 8), (.1, .05, 8), (.4, .05, 8), (.2, .03, 8), (.2, .08, 8), (.2, .05, 6), (.2, .05, 12)):
        print(f"\n重さ{mass*1000:.0f}g 筒の半径{R*100:.0f}cm 周り{n}マス（横の力{F:.0f}N、E={E/1e9}GPa）")
        for k in KINDS:
            a, b, dia, sig, nx, ne = test(k, mass, R, n)
            print(f"  {k:14s} 動き 平均 {a:8.2f} mm 最大 {b:8.2f} mm ｜ 線の太さ {dia:4.1f} mm 最大応力 {sig:6.1f} MPa（節点{nx} 部材{ne}）", flush=True)
