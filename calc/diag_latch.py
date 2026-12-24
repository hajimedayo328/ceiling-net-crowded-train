"""探索：輪は作った硬い部品、谷の骨（1段 n 本）と、山の骨は1段に q 本だけ（カチッと止まる伸び縮みする棒）。
n 本の谷＋止め具1本で、輪どうしの動き6つを全部止められるか（5角なら 5+1＝6本）。節は自由に回る。"""
import math, sys, numpy as np, diag_kresling as K
EA = 30e9*math.pi*.003**2/4; EI = 30e9*math.pi*.003**4/64
def build(n, deg, q, R=.05, Lh=.45, step=2):
    t1 = math.radians(deg); h, t2 = K.size(n, R, t1); m = max(2, 2*round(Lh/h/2)); X, el, kind, _ = K.build(n, R, t1, m); E, k, tag = [], [], []; c = 0
    for (i, j), q_ in zip(el, kind):
        if q_ == "輪": continue
        if q_ == "山":
            lev, pos = i//n, i % n
            if not any(pos == (lev*step+round(r*n/q)) % n for r in range(q)): continue
        E.append((i, j)); tag.append(q_)
    for r in range(m+1):
        for a in range(n):
            for b in range(a+1, n): E.append((r*n+a, r*n+b)); tag.append("輪")
            E.append((r*n+a, len(X)+r)); tag.append("輪")                     # 輪を硬い板にするための仮の点（輪の5cm上）
    X = np.vstack([X, [[0, 0, -h*r+.05] for r in range(m+1)]])
    return X, np.array(E), tag, m, h, t1, t2
def linear(n, deg, q, R=.05, fx=64, fz=0, step=2, kl=None):
    """kl：止め具の硬さ N/m（None なら骨と同じ）。戻り値：横の動き、骨・止め具の押される力の最大、剛体として止まっているか。"""
    X, E, tag, m, h, t1, t2 = build(n, deg, q, R, step=step); d = X[E[:, 1]]-X[E[:, 0]]; l = np.linalg.norm(d, axis=1); u = d/l[:, None]
    k = np.array([EA/L*(20 if t == "輪" else 1) if not (t == "山" and kl) else 1/(L/EA+1/kl) for t, L in zip(tag, l)]); N = 3*len(X); A = np.zeros((len(E), N))
    for r, (i, j) in enumerate(E): A[r, 3*i:3*i+3] = -u[r]; A[r, 3*j:3*j+3] = u[r]
    NR = n*(m+1); top = np.r_[np.arange(n), NR]; fr = np.repeat(~np.isin(np.arange(len(X)), top), 3); KK = (A.T*k)@A; w = np.linalg.eigvalsh(KK[np.ix_(fr, fr)]); low = X[:, 2] < X[:, 2].min()+1e-6; mv, P = [], {"谷": 0, "山": 0}
    if w[0] < 1e-9*w[-1]: return None
    for ph in np.arange(0, 2*math.pi, math.pi/12):
        F = np.zeros((len(X), 3)); F[low] = np.array([fx*math.cos(ph), fx*math.sin(ph), -fz])/low.sum(); U = np.zeros(N); U[fr] = np.linalg.solve(KK[np.ix_(fr, fr)], F.ravel()[fr]); F0 = np.zeros((len(X), 3)); F0[low] = np.array([0, 0, -fz])/low.sum(); U0 = np.zeros(N); U0[fr] = np.linalg.solve(KK[np.ix_(fr, fr)], F0.ravel()[fr])
        mv.append(1000*np.linalg.norm((U-U0).reshape(-1, 3)[low].mean(0)[:2])); f = k*(A@U)
        for t in P: P[t] = max(P[t], max([-v for v, g in zip(f, tag) if g == t] or [0]))
    return m, h, np.mean(mv), max(mv), P, sum(L for L, t in zip(l, tag) if t != "輪"), l[tag.index("谷")], l[tag.index("山")] if "山" in tag else 0
def stroke(n, deg, R=.05):
    """谷の骨の長さを保って畳む時の、山の棒の縮み（mm）。"""
    t1 = math.radians(deg); h, _ = K.size(n, R, t1); w = 2*math.pi/n; b2 = h*h+2*R*R*(1-math.cos(t1+w)); z = np.linspace(0, h, 600); t = np.arccos(np.clip(1-(b2-z*z)/(2*R*R), -1, 1))-w; a = np.sqrt(z*z+2*R*R*(1-np.cos(t))); return 1000*(a[-1]-a.min())
if __name__ == "__main__":
    for n, deg, q in ((5, 10, 0), (5, 10, 1), (5, 10, 2), (5, 10, 3), (5, 10, 5), (4, 10, 3), (6, 10, 3), (3, 10, 3)):
        for R in ((.05, .06) if (n, q) == (5, 1) else (.05,)):
            r = linear(n, deg, q, R)
            if r is None: print(f"{n}角 ねじれ{deg}° 止め具{q}本/段：止まらない（動いてしまう形が残る）"); continue
            m, h, a, b, P, tot, lv, lm = r; eu = [math.pi**2*EI/L**2 for L in (lv, lm)]; s = linear(n, deg, q, R, fz=100)[4]
            print(f"{n}角 ねじれ{deg}° 太さ{R*200:.0f}cm 止め具{q}本/段 {m}段×{h*100:.1f}cm：横の動き 平均 {a:.1f} 最大 {b:.1f}mm ／ 押される力 谷 {P['谷']:.0f}N（曲がる限界 {eu[0]:.0f}）止め具 {P['山']:.0f}N（{eu[1]:.0f}）／ 下100Nつき 谷{s['谷']:.0f} 止め具{s['山']:.0f} ／ 骨 {tot:.2f}m（谷{lv*100:.1f}cm×{n*m}、止め具{lm*100:.1f}cm×{q*m}）／ 止め具の縮み {stroke(n, deg, R):.1f}mm")
