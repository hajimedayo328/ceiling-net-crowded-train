"""探索：急ブレーキでも上の骨が持つように、限界を超える骨だけ束ねる（最大3本、どの網も同じ束ね方）。
場面：(a) 全か所が同じ向きに引かれる（車両全体の急ブレーキ・横揺れ、8方向） (b) 真ん中の1か所だけ。1か所に3人、1人112N（80kg×1.4m/s²）。いつもは1人64N。
目標（仮）：応力 ≤ 350MPa（グラスファイバー棒の強さ700MPaの半分、強さは未確認）、力÷限界（固い）≤ 0.6。束ねた骨は1本ずつ同じだけ力を持つとする（接着で一体になる効果は入れない＝控えめ）。"""
import json, math, numpy as np, net_shape as S, diag_double2 as Q, diag_netpattern as P, diag_hang as H
SIG_MAX, BUCK_MAX, BRK, NOW = 350., .6, 112., 64.
def prep():
    g = Q.setup(); tips, X, el, ph, sig = g; n0 = len(X); XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]
    R0 = [[i for i in range(n0) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
    dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]; f = np.zeros((6*len(XX), 2*len(dirs)+len(mid)*len(dirs)))
    c = 0
    for cx, cy in dirs:
        for ids in R0:
            for i in ids: f[6*i, c] += 3*cx/len(ids); f[6*i+1, c] += 3*cy/len(ids)
        c += 1
    for k in mid:
        for cx, cy in dirs:
            for i in R0[k]: f[6*i, c] += 3*cx/len(R0[k]); f[6*i+1, c] += 3*cy/len(R0[k])
            c += 1
    look = [e for e, (a, b) in enumerate(el) if 9.0 <= (X[a][0]+X[b][0])/2 < 10.5]
    return g, XX, hg, f[:, :c], look
def solve(num, per=BRK):
    tips, X, el, ph, sig = g; n0 = len(X); ns = [num.get(s, 1) for s in sig]
    pr = [(Q.E*Q.A*n, Q.E*Q.I*n, Q.E/2.6*2*Q.I*n) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    U = P.solve(XX, el+hg, pr, range(n0, len(XX)), F*per); E2, l, k, T = H.kloc(XX, el+hg, pr); st, bk = {}, {}
    for c in range(U.shape[1]):
        ue = np.concatenate([U[6*E2[look, 0][:, None]+np.arange(6), c], U[6*E2[look, 1][:, None]+np.arange(6), c]], 1); Fe = np.einsum("nij,nj->ni", k[look], np.einsum("nij,nj->ni", T[look], ue))
        for j, e in enumerate(look):
            n = ns[e]; N = -Fe[j, 0]; M = max(math.hypot(Fe[j, 4], Fe[j, 5]), math.hypot(Fe[j, 10], Fe[j, 11])); s = (abs(N)/n/Q.A+M/n*Q.d/2/Q.I)/1e6; b = (-N/n/(math.pi**2*Q.E*Q.I/l[e]**2)/4) if N < 0 else 0
            st[sig[e]] = max(st.get(sig[e], 0), s); bk[sig[e]] = max(bk.get(sig[e], 0), b)
    return st, bk
def report(nm, num):
    sb, bb = solve(num); sn, bn = solve(num, NOW); mv, _, L, Ln = Q.solve(g, num); hi = lambda d: max(d.values())
    up = lambda d: max(v for s, v in d.items() if max(s[0][2], s[1][2]) > 1.80+1e-6); lo = lambda d: max(v for s, v in d.items() if max(s[0][2], s[1][2]) <= 1.80+1e-6)
    print(f"{nm}\n  急ブレーキ：応力 上 {up(sb):.0f}・下 {lo(sb):.0f}MPa、力÷限界 {hi(bb):.2f} ／ いつも：応力 {hi(sn):.0f}MPa、力÷限界 {hi(bn):.2f}\n  動き {mv:.2f}mm ／ 骨 {L:.1f}m/か所（束ねた所 {Ln:.1f}m、3本の所 {sum(1 for v in num.values() if v == 3)}種類）→ 傘 {L*110/4.8:.0f}本/両", flush=True)
g, XX, hg, F, look = prep()
if __name__ == "__main__":
    base = {tuple(tuple(p) for p in s): 2 for s in json.load(open("net_double.json"))}
    report("今の形（上の4種類を2本）", base); num = dict(base)
    for it in range(15):
        sb, bb = solve(num); w = [s for s in sb if (sb[s] > SIG_MAX or bb[s] > BUCK_MAX) and num.get(s, 1) < 3]
        if not w: break
        num = {**num, **{s: num.get(s, 1)+1 for s in w}}
    over = [s for s in sb if sb[s] > SIG_MAX or bb[s] > BUCK_MAX]
    report(f"急ブレーキでも目標に入るまで束ねる（{len(num)}種類、{it}回）", num); print(f"  3本でも目標を超える骨 {len(over)}種類", [f"{s[0][2]}〜{s[1][2]}m {sb[s]:.0f}MPa {bb[s]:.2f}" for s in over][:6])
    json.dump([[list(map(list, s)), v] for s, v in num.items()], open("net_double_brake.json", "w"))
