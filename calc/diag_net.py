"""探索：天井の網目は、先に横64Nをかけると何mm動くか（線形・はり要素、節は固い）。3列×7か所を切り出し、真ん中の1か所を押す。"""
import math, sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, net_shape as S
F = 64.
def build(tips, cells=S.CELL):
    key, X, el = {}, [], set()
    def nid(p):
        k = tuple(np.round(np.asarray(p)*2e3).astype(int))
        for d in np.ndindex(3, 3, 3):
            q = (k[0]+d[0]-1, k[1]+d[1]-1, k[2]+d[2]-1)
            if q in key: return key[q]
        key[k] = len(X); X.append(np.array(p, float)); return key[k]
    for x, y in tips:
        for a, b, _ in cells: i, j = nid(a+[x, y, 0]), nid(b+[x, y, 0]); el.add((min(i, j), max(i, j)))
    X = np.array(X); out = set()
    from scipy.spatial import cKDTree
    T = cKDTree(X)
    for i, j in el:                                     # 途中に節がある線は分ける
        if i == j: continue
        a, d = X[i], X[j]-X[i]; l = np.linalg.norm(d); c = [k for k in T.query_ball_point(a+d/2, l/2) if k not in (i, j)]; on = sorted([((X[k]-a)@d/l/l, k) for k in c if np.linalg.norm(np.cross(X[k]-a, d))/l < 1e-3]); q = [i]+[k for _, k in on]+[j]
        out |= {(min(u, v), max(u, v)) for u, v in zip(q, q[1:])}
    return X, sorted(out)
def solve(X, el, E, dia, fixed, loads, nu=.3):
    A = math.pi*dia**2/4; I = math.pi*dia**4/64; J = 2*I; G = E/(2*(1+nu)); r, c, v, st = [], [], [], []
    for i, j in el:
        l = np.linalg.norm(X[j]-X[i]); x = (X[j]-X[i])/l; e = np.array([0, 0, 1.]) if abs(x[2]) < .9 else np.array([1., 0, 0]); y = np.cross(e, x); y /= np.linalg.norm(y); T = np.kron(np.eye(4), np.array([x, y, np.cross(x, y)])); k = np.zeros((12, 12)); a, t, b = E*A/l, G*J/l, E*I/l**3
        for p, s in ((0, a), (3, t)): k[p, p] = k[p+6, p+6] = s; k[p, p+6] = k[p+6, p] = -s
        for p, q, s in ((1, 5, 1), (2, 4, -1)): ix = [p, q, p+6, q+6]; k[np.ix_(ix, ix)] += b*np.array([[12, s*6*l, -12, s*6*l], [s*6*l, 4*l*l, -s*6*l, 2*l*l], [-12, -s*6*l, 12, -s*6*l], [s*6*l, 2*l*l, -s*6*l, 4*l*l]])
        d = np.r_[6*i:6*i+6, 6*j:6*j+6]; K = T.T@k@T; r.append(np.repeat(d, 12)); c.append(np.tile(d, 12)); v.append(K.ravel()); st.append((d, k@T))
    N = 6*len(X); K = sp.csc_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), (N, N)); fr = np.setdiff1d(np.arange(N), [6*i+q for i in fixed for q in range(6)]); U = np.zeros((N, loads.shape[1])); U[fr] = sl.splu(K[fr][:, fr]).solve(loads[fr]); ax, sg = 0, 0
    for d, kt in st:
        f = kt@U[d]; ax = max(ax, np.abs(f[6]).max())
        for o in (0, 6): sg = max(sg, (np.abs(f[o])/A+np.hypot(f[o+4], f[o+5])*dia/2/I).max())
    return U, ax, sg/1e6
if __name__ == "__main__":
    # 確かめ：片持ちばり
    X = np.array([[0, 0, -.02*k] for k in range(21)]); f = np.zeros((126, 1)); f[120] = 1; U = solve(X, [(k, k+1) for k in range(20)], 30e9, .005, [0], f)[0]; print("公式との比", U[120, 0]/(.4**3/(3*30e9*math.pi*.005**4/64)))
    one = sum(np.linalg.norm(b-a) for a, b, _ in S.CELL)
    for part, tips, tgt in (("両側の列", [(x, y) for x, y in S.TIPS if 7.5 < x < 11.5], (None, .75)), ("真ん中の列", [(x, y) for x, y in S.TIPS if 7.5 < x < 11.5], (None, 1.4))):
        c = min((t for t in tips if t[1] == tgt[1]), key=lambda t: abs(t[0]-9.5)); X, el = build(tips); top = [i for i, p in enumerate(X) if p[2] > S.ZT-1e-6]
        hx = np.array([[t[0]+p[0], t[1]+p[1]] for t in tips for p in S.HEX[1::2]]); fixed = [i for i in top if np.min(np.linalg.norm(hx-X[i, :2], axis=1)) < 1e-3]
        low = [i for i, p in enumerate(X) if abs(p[2]-1.5) < 1e-6 and np.linalg.norm(p[:2]-c) < .06]; near = {h: [i for i, p in enumerate(X) if abs(p[2]-h) < 1e-6 and np.linalg.norm(p[:2]-c) < .12] for h in (1.5, 1.62, 1.74)}
        for nm, E, dia in (("傘の骨 3mm（ガラス繊維 30GPa）", 30e9, .003), ("同 4mm", 30e9, .004), ("同 5mm", 30e9, .005), ("鋼 3mm", 200e9, .003), ("鋼 4mm", 200e9, .004)):
            r = []
            for h, ids in near.items():
                f = np.zeros((6*len(X), 4))
                for k in range(4):
                    for i in ids: f[6*i, k] = F*math.cos(k*math.pi/4)/len(ids); f[6*i+1, k] = F*math.sin(k*math.pi/4)/len(ids)
                U, ax, sg = solve(X, el, E, dia, fixed, f); r.append((h, max(np.hypot(U[[6*i for i in ids], k].mean(), U[[6*i+1 for i in ids], k].mean()) for k in range(4))*1000, ax, sg))
            print(part, nm, "節", len(X), "｜".join(f"高さ{h:.2f}m 動き{u:.1f}mm 棒の力{a:.0f}N 応力{s:.0f}MPa" for h, u, a, s in r), flush=True)
    L = one*110; print(f"線の長さ 1か所 {one:.1f}m（境目は2重に数えている）、1両 {L:.0f}m、傘（8本×60cm=4.8m）なら {L/4.8:.0f}本")
    for d, ro in ((.003, 1900), (.004, 1900), (.004, 7850)): print(f"太さ{d*1000:.0f}mm 密度{ro}：1両 {L*math.pi*d*d/4*ro:.0f}kg")
