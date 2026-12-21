"""探索：布を巻いて固めた下の部分の固さを入れて、巻いた所の境目（180cm）で骨に力が集まるかを見る。最終形（net_shape.py、急ブレーキ対応の束ね方）。
布＋接着剤の固さ Ew は未確認なので 0.5・2・5GPa を並べる。巻いた所は「骨＋布の筒」を1本の棒とみなす（骨と布はずれない）。
場面は diag_upper.py と同じ（急ブレーキ：全か所同時8方向＋真ん中の1か所8方向、1人112N。いつも：1人64N）。"""
import json, math, numpy as np, net_shape as S, diag_double2 as Q, diag_netpattern as P, diag_hang as H, diag_upper as U
E, d, A, I = Q.E, Q.d, Q.A, Q.I
num = {tuple(tuple(p) for p in s): v for s, v in json.load(open("net_double_brake.json"))}
g, XX, hg, F, look = U.prep(); tips, X, el, ph, sig = g; n0 = len(X); ns = [num.get(s, 1) for s in sig]
ZB = S.LO[-1][0]; zlo = lambda e: min(X[el[e][0]][2], X[el[e][1]][2]); zhi = lambda e: max(X[el[e][0]][2], X[el[e][1]][2])
def wrapd(e, plan):                                      # その骨の巻いた後の太さ（m）。0 は巻かない
    for top, Dm in plan:
        if zhi(e) <= top+1e-6: return Dm
    return 0.
def run(Ew, plan, per):
    pr, info = [], []
    for e in range(len(el)):
        n = ns[e]; Dm = wrapd(e, plan) if Ew > 0 else 0.
        Aw, Iw = (math.pi/4*(Dm**2-d**2), math.pi/64*(Dm**4-d**4)) if Dm else (0., 0.)
        EA, EI = E*A*n+Ew*Aw, E*I*n+Ew*Iw; pr.append((EA, EI, EI/1.3)); info.append((EA, EI, Dm))
    pr += [(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    Uu = P.solve(XX, el+hg, pr, range(n0, len(XX)), F*per); E2, l, k, T = H.kloc(XX, el+hg, pr); out = {}
    for c in range(Uu.shape[1]):
        ue = np.concatenate([Uu[6*E2[look, 0][:, None]+np.arange(6), c], Uu[6*E2[look, 1][:, None]+np.arange(6), c]], 1); Fe = np.einsum("nij,nj->ni", k[look], np.einsum("nij,nj->ni", T[look], ue))
        for j, e in enumerate(look):
            EA, EI, Dm = info[e]; N = -Fe[j, 0]; M = max(math.hypot(Fe[j, 4], Fe[j, 5]), math.hypot(Fe[j, 10], Fe[j, 11]))
            rib = E*(abs(N)/EA+M*d/2/EI)/1e6                 # 骨（芯の位置）の応力。束ねた骨は1本ずつ同じ
            buck = (-N*(E*A/EA if Dm else 1/ns[e])/(math.pi**2*E*I/l[e]**2)/4) if (N < 0 and not Dm) else 0
            grp = "巻いた所" if Dm else ("境目の上（180cmにつく骨）" if abs(zlo(e)-ZB) < 1e-6 else ("上（その他）" if zlo(e) > ZB-1e-6 else "下（巻かない）"))
            o = out.setdefault(grp, [0, 0]); o[0] = max(o[0], rib); o[1] = max(o[1], buck)
            if Dm: w = out.setdefault("布の外側のひずみ(%)", [0, 0]); w[0] = max(w[0], 100*(abs(N)/EA+M*Dm/2/EI))
    return out
PLANS = {"10mmで180cmまで（今の形）": [(ZB, .010)], "端を細く：172cmまで10mm、180cmまで6mm": [(S.LO[2][0], .010), (ZB, .006)], "端を延ばす：180cmまで10mm、189cmまで6mm": [(ZB, .010), (1.894, .006)]}
if __name__ == "__main__":
    base = run(0, [(ZB, .010)], U.BRK); print("急ブレーキ（1人112N）。値は 骨の応力MPa／力÷限界（固い）")
    show = lambda o: " ／ ".join(f"{k} {v[0]:.0f}" + (f"・{v[1]:.2f}" if v[1] else "") for k, v in sorted(o.items()))
    print("布の固さを入れない（今までの計算）：", show(base), flush=True)
    for nm, plan in PLANS.items():
        for Ew in (.5e9, 2e9, 5e9):
            print(f"{nm}・布{Ew/1e9:.1f}GPa：", show(run(Ew, plan, U.BRK)), flush=True)
    print("\nいつも（1人64N）、布2GPa")
    for nm, plan in PLANS.items(): print(f"{nm}：", show(run(2e9, plan, U.NOW)), flush=True)
