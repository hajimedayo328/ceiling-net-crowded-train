"""PREREGISTER_pattern.md の H61。1か所を切り出し（六角の角を鋼の棒で天井へ）、模様の組み方を総当たり。実行: python -X utf8 diag_netpattern.py"""
import json, math, sys, time, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from multiprocessing import Pool
from scipy.spatial import cKDTree
import net_shape as S, diag_lattice as g, diag_net as D
KINDS = ["四角", "四角＋全部に×", "海綿", "三角", "かごめ", "ハチの巣", "ひし形（らせん）"]; ZB = 1.80
Z0, R0 = zip(*[(1.50, .045), (1.57, .051), (1.64, .060), (1.72, .074), (1.80, .094), (1.96, .165)]); rad = lambda z: float(np.interp(z, Z0, R0)); VOL = 27.3*math.pi*.003**2/4
def rings(n, m, lo):
    t = np.arange(n)*2*math.pi/n; c = lambda z: np.c_[rad(z)*np.cos(t), rad(z)*np.sin(t), np.full(n, z)]
    if lo: return [c(z) for z in np.linspace(1.5, ZB, m+1)]
    out = [c(z) for z in np.linspace(ZB, 1.80+.32*(1-1/m) if m > 1 else ZB, m)] if m != 2 else [c(1.80), c(1.96)]
    return out+[np.c_[S.HEX, np.full(12, S.ZT)]]
def part(kind, n, m, lo):
    uv, el = g.mesh(kind, n, m); RG = rings(n, m, lo); out = []
    def at(u, v): i = min(int(v+1e-9), m-1); s = v-i; k = int(math.floor(u+1e-9)); w = u-k; p = lambda R: R[k % n]*(1-w)+R[(k+1) % n]*w; return p(RG[i])*(1-s)+p(RG[i+1])*s
    for a, b in el: (u0, v0), (u1, v1) = uv[a], uv[b]; du = (u1-u0+n/2) % n-n/2; out.append((at(u0, v0), at((u0+du) % n, v1), None))
    return out
def hole(seg, dia):
    P = np.array([a*(1-t)+b*t for a, b, _ in seg for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b-a)/.002)))]); T = cKDTree(P); th = np.arange(0, 2*math.pi, math.pi/90); r = []
    for lo in (1.5, 1.6, 1.7): r.append(max(T.query(np.c_[rad(z)*np.cos(th), rad(z)*np.sin(th), np.full(len(th), z)])[0].max() for z in np.linspace(lo, lo+.1, 26)))
    return 200*(min(r)-dia/2)
def frame(seg, sub=.025):
    X, el = D.build([(0, 0)], seg); X = list(X); out = []
    for i, j in el:
        k = max(1, math.ceil(np.linalg.norm(X[i]-X[j])/sub)); q = [i]
        for t in range(1, k): X.append(X[i]*(1-t/k)+X[j]*t/k); q.append(len(X)-1)
        q.append(j); out += list(zip(q, q[1:]))
    return np.array(X), out
def solve(X, el, pr, fixed, f):
    el = np.array(el); d = X[el[:, 1]]-X[el[:, 0]]; l = np.linalg.norm(d, axis=1); x = d/l[:, None]; e = np.where((np.abs(x[:, 2]) < .9)[:, None], [0, 0, 1.], [1., 0, 0]); y = np.cross(e, x); y /= np.linalg.norm(y, axis=1)[:, None]; z = np.cross(x, y); n = len(el); T = np.zeros((n, 12, 12))
    for q in range(4): T[:, 3*q:3*q+3, 3*q:3*q+3] = np.stack([x, y, z], 1)
    EA, EI, GJ = np.array(pr).T; k = np.zeros((n, 12, 12)); b = EI/l**3
    for p, s in ((0, EA/l), (3, GJ/l)): k[:, p, p] = k[:, p+6, p+6] = s; k[:, p, p+6] = k[:, p+6, p] = -s
    for p, q, s in ((1, 5, 1), (2, 4, -1)):
        ix = [p, q, p+6, q+6]; o = np.ones(n); B = np.array([[12*o, s*6*l, -12*o, s*6*l], [s*6*l, 4*l*l, -s*6*l, 2*l*l], [-12*o, -s*6*l, 12*o, -s*6*l], [s*6*l, 2*l*l, -s*6*l, 4*l*l]]).transpose(2, 0, 1)*b[:, None, None]
        for a in range(4):
            for c in range(4): k[:, ix[a], ix[c]] += B[:, a, c]
    K = T.transpose(0, 2, 1)@k@T; dof = np.concatenate([6*el[:, :1]+np.arange(6), 6*el[:, 1:]+np.arange(6)], 1); N = 6*len(X); r = np.repeat(dof, 12, 1).ravel(); c = np.tile(dof, (1, 12)).ravel(); K = sp.csc_matrix((K.ravel(), (r, c)), (N, N)); fr = np.setdiff1d(np.arange(N), [6*i+q for i in fixed for q in range(6)]); U = np.zeros((N, f.shape[1])); U[fr] = sl.splu(K[fr][:, fr]).solve(f[fr]); return U
def ev(a):
    kind, n, m, mh = a
    try:
        seg = part(kind, n, m, True)+part(kind, 12, mh, False); X, el = frame(seg); L = sum(np.linalg.norm(X[i]-X[j])*(.5 if X[i][2] > S.ZT-1e-6 and X[j][2] > S.ZT-1e-6 else 1) for i, j in el); dia = math.sqrt(VOL/L*4/math.pi)
        top = [int(np.argmin(np.linalg.norm(X-[*p, S.ZT], axis=1))) for p in S.HEX[1::2]]; n0 = len(X); X = np.vstack([X, [[*X[i][:2], S.ZC] for i in top]]); hg = [(i, n0+k) for k, i in enumerate(top)]; P, W = [], []
        for z in (1.5, 1.6, 1.7):
            for th in np.arange(0, 2*math.pi, math.pi/6):
                ds = np.linalg.norm(X[:n0]-[rad(z)*math.cos(th), rad(z)*math.sin(th), z], axis=1); near = list(np.where(ds <= .04)[0]) or [int(ds.argmin())]
                for ph in np.arange(0, math.pi, math.pi/4):
                    f = np.zeros(6*len(X)); q = np.array([math.cos(ph), math.sin(ph), 0])
                    for i in near: f[6*i:6*i+3] += 64*q/len(near)
                    P.append(f); W.append((near, q))
        mv = []
        for b in (1., .1):
            I = math.pi*dia**4/64; Ih = math.pi*.01**4/64; U = solve(X, el+hg, [(30e9*math.pi*dia**2/4, 30e9*I*b, 30e9/2.6*2*I*b)]*len(el)+[(200e9*math.pi*.01**2/4*.5, 200e9*Ih*.5, 200e9/2.6*Ih)]*6, range(n0, len(X)), np.array(P).T); s = [1000*np.mean([U[6*i:6*i+3, k]@q for i in near]) for k, (near, q) in enumerate(W)]; mv += [float(np.mean(s)), float(np.max(s))]
        return [kind, n, m, mh, float(hole(seg, dia)), mv, float(1000*dia), float(L)]
    except Exception as e: return [kind, n, m, mh, None, repr(e)[:80], 0, 0]
if __name__ == "__main__":
    if sys.argv[1:] == ["smoke"]: t = time.time(); print(ev(["四角", 6, 4, 2]), ev(["ハチの巣", 4, 3, 2]), time.time()-t); sys.exit()
    J = [[k, n, m, mh] for k in KINDS for n in (3, 4, 6, 12) for m in range(2, 9) for mh in (1, 2, 3) if not (k == "海綿" and n == 3)]
    with Pool(4) as p: R = p.map(ev, J, chunksize=2)
    json.dump(R, open("RESULTS_pattern.json", "w", encoding="utf-8"), ensure_ascii=False); bad = [r for r in R if r[4] is None]; print(len(R), "通り、失敗", len(bad), bad[:3]); R = [r for r in R if r[4] is not None]
    for h in (4, 5, 6):
        print(f"\n穴 {h}cm 以上")
        for q, nm in ((0, "節が固い"), (2, "節がゆるい")):
            B = {k: min((r for r in R if r[0] == k and r[4] >= h), key=lambda r: r[5][q], default=None) for k in KINDS}
            for k, r in sorted(B.items(), key=lambda t: t[1][5][q] if t[1] else 9e9): print(f"  {nm} {k:9s}", "なし" if not r else f"動き 平均 {r[5][q]:.2f} 最大 {r[5][q+1]:.2f}mm（海綿の {r[5][q]/B['海綿'][5][q]:.2f}倍） 穴 {r[4]:.1f}cm 周り{r[1]}×{r[2]}段・上{r[3]}段 線 {r[6]:.1f}mm")
