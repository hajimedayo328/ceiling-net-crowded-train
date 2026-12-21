"""探索：上の広がる部分で、限界に近い骨だけを2本束ねる。骨は全部3mm。形の対称（どの網も同じ束ね方）を守る。"""
import math, sys, numpy as np, net_shape as S, diag_net as D, diag_netpattern as P
E, d = 30e9, .003; I, A = math.pi*d**4/64, math.pi*d*d/4
def setup():
    tips = [(x, y) for x, y in S.TIPS if 7.4 < x < 12.1]; X, el = D.build(tips); n0 = len(X); top = [i for i in range(n0) if X[i][2] > S.ZT-1e-6]; ph = []
    for t in tips:
        for p in S.HEX[1::2]:
            q = np.array([t[0]+p[0], t[1]+p[1]]); i = min(top, key=lambda i: np.linalg.norm(X[i][:2]-q))
            if i not in ph: ph.append(i)
    T = np.array(tips); sig = []
    for a, b in el:                                      # 一番近い先から見た位置で、同じ役目の骨をまとめる（上下・左右の対称も）
        m = (X[a]+X[b])/2; t = T[np.argmin(np.linalg.norm(T-m[:2], axis=1))]; k = [tuple(np.round(np.abs(X[i][:2]-t), 3))+(round(X[i][2], 3),) for i in (a, b)]; sig.append(tuple(sorted(k)))
    return tips, X, el, ph, sig
def solve(g, num, b=1.):
    tips, X, el, ph, sig = g; n0 = len(X); XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]; f = np.zeros((6*len(XX), 12)); c = 0; RG = [[[i for i in range(n0) if abs(X[i][2]-z) < 1e-4 and np.linalg.norm(X[i][:2]-t) < r+.02] for t in tips] for z, r in S.LO[:3]]
    for R in RG:
        for a in (0, math.pi/4, math.pi/2, 3*math.pi/4):
            for ids in R:
                for i in ids: f[6*i, c] += 64*math.cos(a)/len(ids); f[6*i+1, c] += 64*math.sin(a)/len(ids)
            c += 1
    ns = [num.get(s, 1) for s in sig]; pr = [(E*A*n, E*I*n*b, E/2.6*2*I*n*b) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg); U = P.solve(XX, el+hg, pr, range(n0, len(XX)), f); mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
    mv = max(1000*math.hypot(np.mean([U[6*i, j] for i in RG[0][k]]), np.mean([U[6*i+1, j] for i in RG[0][k]])) for k in mid for j in range(4)); rat, L, Ln = {}, 0, 0
    for e, (a, bb) in enumerate(el):
        mx = (X[a][0]+X[bb][0])/2; l = np.linalg.norm(X[a]-X[bb])
        if 9.0 <= mx < 9.0+2*S.A: L += l*ns[e]/6; Ln += l*(ns[e] > 1)/6
        if 9.0 <= mx < 10.5: N = np.abs(E*A*ns[e]/l*((X[bb]-X[a])/l@(U[6*bb:6*bb+3]-U[6*a:6*a+3]))).max(); q = 3*N/ns[e]/(math.pi**2*E*I/l**2); rat[sig[e]] = max(rat.get(sig[e], (0, 0))[0], q), l
    return mv, rat, L, Ln
def show(nm, g, num):
    mv, rat, L, Ln = solve(g, num); ml = solve(g, num, .1)[0]; m = max(r for r, _ in rat.values()); print(f"{nm}：動き {mv:.1f}mm（ゆるい {ml:.1f}） 力÷限界 固い {m/4:.2f}・自由 {m:.2f} ／ 骨 {L:.1f}m/か所（2本の所 {Ln:.1f}m）→ 傘 {L*110/4.8:.0f}本/両・相鉄1年分で {15042/(L*110/4.8):.0f}両", flush=True); return rat
if __name__ == "__main__":
    g = setup(); rat = show("今の形", g, {}); print("限界に近い骨（力÷限界・固い、長さcm、端の高さ）"); [print(f"   {r/4:.2f}  {100*l:.1f}cm  {s[0][2]}〜{s[1][2]}m") for s, (r, l) in sorted(rat.items(), key=lambda t: -t[1][0])[:8]]
    for lim in (.8, .6, .5):
        num = {}
        for _ in range(12):
            r = solve(g, num)[1]; w = [s for s, (q, _) in r.items() if q/4 > lim and num.get(s, 1) < 3]
            if not w: break
            num = {**num, **{s: num.get(s, 1)+1 for s in w}}
        show(f"0.{int(lim*10)}以下になるまで束ねる（{len(num)}種類、最大{max(num.values(), default=1)}本）", g, num)
    hi = S.HI
    for nm, h in (("上を3段にする", [hi[0], (1.91, .134), (2.01, .203)]), ("上を3段（別の高さ）", [hi[0], (1.90, .132), (1.99, .188)])): S.HI = h; S.CELL = S.cell(); D.build.__defaults__ = (S.CELL,); show(nm, setup(), {})
