"""探索：手でつかむ下の部分（床から155〜180cm）だけ骨を2本束ねた時の、固さ・折れ曲がりの余裕・傘の本数。
束ねた骨は、途中では離れていて つなぎ目だけで一緒になると置く（曲げ・伸びとも2倍。控えめ）。全か所を同時に同じ向きへ引く。"""
import math, numpy as np, net_shape as S, diag_net as D, diag_netpattern as P
E, tips = 30e9, [(x, y) for x, y in S.TIPS if 7.4 < x < 12.1]; X, el = D.build(tips); n0 = len(X); ZL = S.LO[-1][0]
lower = np.array([max(X[a][2], X[b][2]) < ZL+1e-4 for a, b in el]); ln = np.array([np.linalg.norm(X[a]-X[b]) for a, b in el]); inn = np.array([9.0 <= (X[a][0]+X[b][0])/2 < 9.0+2*S.A for a, b in el]); LL, LU = ln[inn & lower].sum()/6, ln[inn & ~lower].sum()/6
top = [i for i in range(n0) if X[i][2] > S.ZT-1e-6]; ph = []
for t in tips:
    for p in S.HEX[1::2]:
        q = np.array([t[0]+p[0], t[1]+p[1]]); i = min(top, key=lambda i: np.linalg.norm(X[i][:2]-q))
        if i not in ph: ph.append(i)
XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]; PH = [0, math.pi/4, math.pi/2, 3*math.pi/4]
RG = [[[i for i in range(n0) if abs(X[i][2]-z) < 1e-4 and np.linalg.norm(X[i][:2]-t) < r+.02] for t in tips] for z, r in S.LO[:3]]
def go(dl, nl, du, nu, b=1.):                           # 下の骨の太さ・本数、上の骨の太さ・本数、つなぎ目のゆるさ
    I, A = (lambda d: math.pi*d**4/64), (lambda d: math.pi*d*d/4); p = [((dl, nl) if q else (du, nu)) for q in lower]; pr = [(E*A(d)*n, E*I(d)*n*b, E/2.6*2*I(d)*n*b) for d, n in p]+[(200e9*A(.01), 200e9*I(.01), 200e9/2.6*2*I(.01))]*len(hg); f = np.zeros((6*len(XX), 12)); c = 0
    for R in RG:
        for a in PH:
            for ids in R:
                for i in ids: f[6*i, c] += 64*math.cos(a)/len(ids); f[6*i+1, c] += 64*math.sin(a)/len(ids)
            c += 1
    U = P.solve(XX, el+hg, pr, range(n0, len(XX)), f); mv = max(1000*math.hypot(np.mean([U[6*i, j] for i in RG[0][k]]), np.mean([U[6*i+1, j] for i in RG[0][k]])) for k in mid for j in range(4)); q = {True: 0, False: 0}
    for e, (a, bb) in enumerate(el):
        if 9.0 <= (X[a][0]+X[bb][0])/2 < 10.5: d, n = p[e]; l = ln[e]; N = np.abs(E*A(d)*n/l*((X[bb]-X[a])/l@(U[6*bb:6*bb+3]-U[6*a:6*a+3]))).max(); q[bool(lower[e])] = max(q[bool(lower[e])], N/n/(math.pi**2*E*I(d)/l**2))
    return mv, 3*q[True], 3*q[False]
print(f"1か所の骨の長さ：下 {LL:.1f}m、上 {LU:.1f}m")
for nm, a in (("今（全部1本・3mm）", (.003, 1, .003, 1)), ("下だけ2本", (.003, 2, .003, 1)), ("下だけ4mm", (.004, 1, .003, 1)), ("上だけ2本", (.003, 1, .003, 2)), ("全部2本", (.003, 2, .003, 2))):
    m, l, u = go(*a); ml = go(*a, b=.1)[0]; n = (LL*a[1]+LU*a[3])*110/4.8; print(f"{nm}：64N/人の動き {m:.1f}mm（つなぎ目ゆるい {ml:.1f}） ／ 3人で引いた時の 力÷限界 固い・自由：下 {l/4:.2f}・{l:.2f} 上 {u/4:.2f}・{u:.2f} ／ 傘 {n:.0f}本/両（相鉄1年分 15042本で {15042/n:.0f}両） 重さ {(LL*a[1]*(a[0]**2)+LU*a[3]*(a[2]**2))*math.pi/4*1900*110:.0f}kg", flush=True)
