"""探索：ひねって平らに畳める筒（クレスリング折り）の骨組みの持ち手。畳める寸法と、伸ばした時の揺れにくさ。
辺の長さを変えずに、高さ h・ねじれ t1 の形と、高さ0・ねじれ t2 の平らな形の両方を取れる条件：t2 = 180°−360°/n − t1、h² = 2R²(cos t1 − cos t2)。"""
import math, numpy as np, diag_lattice as g
def size(n, R, t1):
    t2 = math.pi-2*math.pi/n-t1; return R*math.sqrt(2*(math.cos(t1)-math.cos(t2))), t2
def build(n, R, t1, m, flat=False, alt=True):
    """段ごとにねじる向きを交互にする。flat なら畳んだ形（見やすいよう1段6mmの厚み）。"""
    h, t2 = size(n, R, t1); X, el, kind, a = [], [], [], 0.0
    for k in range(m+1):
        s = 1 if (k % 2 == 0 or not alt) else -1
        X += [[R*math.cos(a+2*math.pi*i/n), R*math.sin(a+2*math.pi*i/n), -(0.006 if flat else h)*k] for i in range(n)]
        el += [(k*n+i, k*n+(i+1) % n) for i in range(n)]; kind += ["輪"]*n
        if k < m:
            for i in range(n): el += [(k*n+i, (k+1)*n+i), (k*n+i, (k+1)*n+(i+s) % n)]; kind += ["山", "谷"]
        a += s*(t2 if flat else t1)
    return np.array(X), el, kind, h
def sway(X, el, R, mass=.2, n=6):
    top = -X[:, 2].min(); free = [i for i in range(len(X)) if X[i, 2] < -1e-9]; fixed = [i for i in range(len(X)) if X[i, 2] >= -1e-9]; P, W = [], []
    for z in (1.50, 1.55, 1.60, 1.65, 1.70, 1.75):
        for th in np.arange(0, 2*math.pi, math.pi/6):
            c = np.array([R*math.cos(th), R*math.sin(th), z-g.PIPE]); d = np.linalg.norm(X[free]-c, axis=1); near = [free[i] for i in np.where(d <= .04)[0]] or [free[int(d.argmin())]]
            for ph in np.arange(0, math.pi, math.pi/4):
                f = np.zeros(6*len(X)); q = np.array([math.cos(ph), math.sin(ph), 0])
                for i in near: f[6*i:6*i+3] += g.F*q/len(near)
                P.append(f); W.append((near, q))
    U, dia, sig = g.solve(X, el, mass, np.array(P).T, fixed); v = [np.mean([U[6*i:6*i+3, k]@q for i in near]) for k, (near, q) in enumerate(W)]
    return 1000*np.mean(v), 1000*np.max(v), dia
def hinge(X, el, mass=.2):
    """節が自由に回る（折り目のまま）とした時の硬さ：下の輪に横64N・下向き100N。動きやすい形が残っていないかも見る。"""
    ln = np.array([np.linalg.norm(X[j]-X[i]) for i, j in el]); A = mass/(g.RHO*ln.sum()); K = np.zeros((3*len(X),)*2)
    for (i, j), l in zip(el, ln):
        x = (X[j]-X[i])/l; b = np.r_[-x, x]; q = np.r_[3*i:3*i+3, 3*j:3*j+3]; K[np.ix_(q, q)] += g.E*A/l*np.outer(b, b)
    fr = np.array([3*i+c for i in range(len(X)) if X[i, 2] < -1e-9 for c in range(3)]); w = np.linalg.eigvalsh(K[np.ix_(fr, fr)])
    low = [i for i in range(len(X)) if X[i, 2] < X[:, 2].min()+1e-6]; out = []
    for d, f in ((0, 64), (2, -100)):
        F = np.zeros(3*len(X)); F[[3*i+d for i in low]] = f/len(low); u = np.zeros_like(F)
        u[fr] = np.linalg.lstsq(K[np.ix_(fr, fr)], F[fr], rcond=None)[0]; out.append(1000*abs(np.mean(u[[3*i+d for i in low]])))
    return w[0]/w[-1], out
if __name__ == "__main__":
    for n in (4, 5, 6, 8):
        for deg in (10, 20, 30):
            t1 = math.radians(deg); h, t2 = size(n, .05, t1)
            if t2 <= t1: continue
            m = round(g.L/h); X, el, _, h = build(n, .05, t1, m); F, _, _, _ = build(n, .05, t1, m, True); F0 = F.copy(); F0[:, 2] = 0
            same = max(abs(np.linalg.norm(X[j]-X[i])-np.linalg.norm(F0[j]-F0[i])) for i, j in el); a, b, c = (np.linalg.norm(X[j]-X[i]) for i, j in (el[0], el[n], el[n+1])); s = (a+b+c)/2; r = 2*math.sqrt((s-a)*(s-b)*(s-c)/s)
            mv = sway(X, el, .05); e, hg = hinge(X, el)
            print(f"{n}角 ねじれ{deg}° 1段{h*100:.1f}cm×{m}段＝{h*m*100:.0f}cm 辺の長さのずれ {same*1000:.4f}mm 穴 {r*100:.1f}cm ｜ 動き（節が固い）平均 {mv[0]:.2f} 最大 {mv[1]:.2f} mm 線 {mv[2]:.1f}mm ｜ 節が自由：最小/最大の固有値 {e:.1e} 横64N {hg[0]:.2f} mm 下100N {hg[1]:.2f} mm")
