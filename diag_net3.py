"""探索：全か所を同じ向きに押した時の固さ。天井から支える鋼の棒（長さ18cm）のたわみも入れる。網は傘の骨 3mm・30GPa。
節のゆるさの目安として、網の曲げ・ねじりの硬さだけ 1/10 にした場合も見る。横64N/人、下の端の高さ。"""
import math, sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, net_shape as S, diag_net as D
def solve(X, el, pr, fixed, f):
    r, c, v = [], [], []
    for (i, j), (EA, EI, GJ) in zip(el, pr):
        l = np.linalg.norm(X[j]-X[i]); x = (X[j]-X[i])/l; e = np.array([0, 0, 1.]) if abs(x[2]) < .9 else np.array([1., 0, 0]); y = np.cross(e, x); y /= np.linalg.norm(y); T = np.kron(np.eye(4), np.array([x, y, np.cross(x, y)])); k = np.zeros((12, 12)); b = EI/l**3
        for p, s in ((0, EA/l), (3, GJ/l)): k[p, p] = k[p+6, p+6] = s; k[p, p+6] = k[p+6, p] = -s
        for p, q, s in ((1, 5, 1), (2, 4, -1)): ix = [p, q, p+6, q+6]; k[np.ix_(ix, ix)] += b*np.array([[12, s*6*l, -12, s*6*l], [s*6*l, 4*l*l, -s*6*l, 2*l*l], [-12, -s*6*l, 12, -s*6*l], [s*6*l, 2*l*l, -s*6*l, 4*l*l]])
        d = np.r_[6*i:6*i+6, 6*j:6*j+6]; r.append(np.repeat(d, 12)); c.append(np.tile(d, 12)); v.append((T.T@k@T).ravel())
    N = 6*len(X); K = sp.csc_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), (N, N)); fr = np.setdiff1d(np.arange(N), [6*i+q for i in fixed for q in range(6)]); U = np.zeros((N, f.shape[1])); U[fr] = sl.splu(K[fr][:, fr]).solve(f[fr]); return U
def pr(E, dia, b=1.): I = math.pi*dia**4/64; return (E*math.pi*dia**2/4, E*I*b, E/2.6*2*I*b)
tips = [(x, y) for x, y in S.TIPS if 7.4 < x < 12.1]; X, el = D.build(tips); hx = {tuple(np.round([t[0]+p[0], t[1]+p[1]], 4)) for t in tips for p in S.HEX[1::2]}
ph = []
for q in hx:
    if not any(np.hypot(q[0]-a[0], q[1]-a[1]) < 2e-3 for a in ph): ph.append(q)
top = [int(np.argmin(np.linalg.norm(X-[*q, S.ZT], axis=1))) for q in ph]; n0 = len(X); X = np.vstack([X, [[*X[i][:2], S.ZC] for i in top]]); hg = [(i, n0+k) for k, i in enumerate(top)]; fixed = list(range(n0, len(X)))
low = [[i for i in range(n0) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < .06] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
print("切り出し", len(tips), "か所、支える棒", len(ph), "本（1両ではおよそ", round(len(ph)/len(tips)*110), "本）")
f = np.zeros((6*len(X), 4))
for k, ids in enumerate(low):
    for i in ids: f[6*i, 0] += 64/len(ids); f[6*i+1, 1] += 64/len(ids)
    if k == mid[0]:
        for i in ids: f[6*i, 2] += 64/len(ids); f[6*i+1, 3] += 64/len(ids)
for dia in (.006, .010, .014):
    for b in (1., .1):
        U = solve(X, el+hg, [pr(30e9, .003, b)]*len(el)+[pr(200e9, dia)]*len(hg), fixed, f); g = lambda q, k: 1000*np.mean(U[[6*i+q for i in low[k]], q+(0)])
        a = [max(g(q, k) for k in mid) for q in (0, 1)]; o = [1000*np.mean(U[[6*i+q for i in low[mid[0]]], q+2]) for q in (0, 1)]
        print(f"支える棒 鋼{dia*1000:.0f}mm 節{'固い' if b == 1 else 'ゆるい(1/10)'}：全か所を同時に押す 前後 {a[0]:.1f} 左右 {a[1]:.1f}mm ／ 1か所だけ 前後 {o[0]:.1f} 左右 {o[1]:.1f}mm", flush=True)
