"""探索：ドアの前の先（H65 の D1W）の骨組み。ドアの先は網とは別に、自分の六角の角6つから天井へ支える（網とはつながない＝控えめ）。
形は net_shape.door_cell（天井側を内側へ4cm寄せる）。骨は3mm、束ね方は普通の1か所と同じ（net_shape.TWO）から始め、
目標（diag_fatigue2 と同じ）：急ブレーキ（1か所3人×112N、8方向）で応力 ≤ 188MPa・力÷限界 ≤ 0.6 を超える骨だけ1本ずつ足す（最大3本）。
見る数：先の固さ（64Nで引いたときの動き）。H65 では「ドアの先が1/4の固さ（K 13,125 N/m）でも効果が残る」を確かめてある。"""
import math, json, numpy as np, net_shape as S, diag_net as D, diag_double2 as Q, diag_netpattern as P, diag_hang as H
SIG, BUCK, BRK, NOW = 188., .6, 112., 64.
x0, y0 = 7.3, S.DOOR_Y; cell = S.door_cell(y0)
X, el = D.build([(x0, y0)], cells=cell); el = [tuple(e) for e in el]; n0 = len(X)
def owner(i, j):                                         # 分けた線が、もとの1か所の何番目の線か
    m = (X[i]+X[j])/2-[x0, y0, 0]
    for k, (a, b, _) in enumerate(cell):
        e = b-a; t = np.clip((m-a)@e/(e@e), 0, 1)
        if np.linalg.norm(a+t*e-m) < 1e-3: return k
    return None
own = [owner(i, j) for i, j in el]; assert None not in own
top = [i for i in range(n0) if X[i][2] > S.ZT-1e-6]; ph = []
for a, _ in S.door_hang(x0, y0):
    i = min(top, key=lambda i: np.linalg.norm(X[i][:2]-np.array(a[:2]))); ph.append(i) if i not in ph else None
XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]
R0 = [i for i in range(n0) if abs(X[i][2]-S.LO[0][0]) < 1e-4]
dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]; F = np.zeros((6*len(XX), len(dirs)))
for c, (cx, cy) in enumerate(dirs):
    for i in R0: F[6*i, c] += 3*cx/len(R0); F[6*i+1, c] += 3*cy/len(R0)
def run(ns, per):
    pr = [(Q.E*Q.A*n, Q.E*Q.I*n, Q.E/2.6*2*Q.I*n) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    U = P.solve(XX, el+hg, pr, range(n0, len(XX)), F*per); E2, l, k, T = H.kloc(XX, el+hg, pr); st, bk = np.zeros(len(el)), np.zeros(len(el))
    for c in range(U.shape[1]):
        ue = np.concatenate([U[6*E2[:len(el), 0][:, None]+np.arange(6), c], U[6*E2[:len(el), 1][:, None]+np.arange(6), c]], 1); Fe = np.einsum("nij,nj->ni", k[:len(el)], np.einsum("nij,nj->ni", T[:len(el)], ue))
        for e in range(len(el)):
            n = ns[e]; N = -Fe[e, 0]; M = max(math.hypot(Fe[e, 4], Fe[e, 5]), math.hypot(Fe[e, 10], Fe[e, 11]))
            st[e] = max(st[e], (abs(N)/n/Q.A+M/n*Q.d/2/Q.I)/1e6); bk[e] = max(bk[e], (-N/n/(math.pi**2*Q.E*Q.I/l[e]**2)/4) if N < 0 else 0)
    mv = max(1000*math.hypot(np.mean([U[6*i, c] for i in R0]), np.mean([U[6*i+1, c] for i in R0])) for c in range(U.shape[1]))
    return st, bk, mv
ns0 = [max(1, S.TWO[k]) for k in own]; ns = list(ns0)
for it in range(40):
    st, bk, mv = run(ns, BRK); bad = [e for e in range(len(el)) if (st[e] > SIG or bk[e] > BUCK) and ns[e] < 3]
    if it == 0: st0, bk0, mv0 = st.copy(), bk.copy(), mv
    if not bad: break
    grp = {own[e] for e in bad}; ns = [n+1 if own[e] in grp and n < 3 else n for e, n in enumerate(ns)]
_, _, mvn = run(ns, NOW); _, _, mvn0 = run(ns0, NOW)
L = lambda nn: sum(np.linalg.norm(X[i]-X[j])*n for (i, j), n in zip(el, nn))
print(f"ドアの先（網とつながず、自分の6本で天井へ）：節 {n0}、線 {len(el)}、天井への棒 {len(hg)}")
print(f"普通の束ね方のまま：急ブレーキ 応力の最大 {st0.max():.0f}MPa・力÷限界 {bk0.max():.2f}、64Nで先の動き {mvn0:.3f}mm → 固さ {64/mvn0*1000:,.0f} N/m")
print(f"足した後（{it}回）：急ブレーキ 応力の最大 {st.max():.0f}MPa・力÷限界 {bk.max():.2f}、64Nで先の動き {mvn:.3f}mm → 固さ {64/mvn*1000:,.0f} N/m ／ 限界を超えて残る線 {sum((st > SIG) | (bk > BUCK))}")
print(f"骨の長さ：{L(ns0):.1f} → {L(ns):.1f} m（1か所）。網の中の1か所の固さ：全か所同時 {64/1.219*1000:,.0f}・1か所だけ {64/.898*1000:,.0f} N/m、H65 で確かめた柔らかさ 13,125 N/m")
per = 110*24.48/561; print(f"傘の本数（EXPLORE_fatigue2 と同じ換算、傘1本あたり {per:.2f}m）：ドアの先1か所 {L(ns)/per:.1f} 本 × 8か所 ＝ {8*L(ns)/per:.0f} 本 → 1両 561＋{8*L(ns)/per:.0f} ＝ {561+8*L(ns)/per:.0f} 本", flush=True)
json.dump({"ns": ns, "own": own, "st": st.tolist(), "bk": bk.tolist(), "mv64": mvn, "len": L(ns)}, open("EXPLORE_doorframe.json", "w"))
