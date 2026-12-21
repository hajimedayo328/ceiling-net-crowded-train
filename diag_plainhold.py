"""探索：網と「普通の揺れない持ち手」を比べる。位置（110か所）・高さ（下の端155cm）・乱数（H63/H64 と同じ種80000〜80011）は同じで、持ち手1か所の固さ K だけ変える。
confirm_tip.job の中では、持ち手1か所の固さは「全か所を同時に64Nで引いた時の動き」から K、人ごとには 1/(1/腕の固さ + つかまる人数/K)。網の「力の分け合い」は入っていない（全か所同時の固さを使う＝急ブレーキの場面）。
比べる固さ：網（今の形、1.219mm）、鋼のパイプ 直径25mm・厚さ2mm を天井から73cm下ろした棒（片持ち 3EI/L³、天井の取り付けは完全に固いと仮定）、それより柔らかい 5000・2000 N/m。
あわせて、網の1か所だけを引いた時の固さ（周りが助ける分）を出す。値はモデルの値（未検証）。"""
import sys, json, math, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, confirm_tip as T62, confirm_hang as G
from confirm_grip import ci
from resume_pool import load
from pathlib import Path
E, D, T, L = 200e9, .025, .002, 2.28-1.55
I = math.pi/64*(D**4-(D-2*T)**4); KT = 3*E*I/L**3; MT = 7850*math.pi/4*(D**2-(D-2*T)**2)*L
KS = {"網（今の形）": 64/.001219, "鋼のパイプ25mm": KT, "柔らかい5000": 5000., "柔らかい2000": 2000.}
def job(a):
    name, r, s = a; T62.K = KS[name]; return T62.job(["N155", r, s])
def share():
    import net_shape as S, diag_upper as U, diag_netpattern as P
    g, XX, hg, F, look = U.g, U.XX, U.hg, U.F, U.look; tips, X, el, ph, sig = g; n0 = len(X); num = {tuple(tuple(p) for p in s): v for s, v in json.load(open(S._f))}; ns = [num.get(s, 1) for s in sig]
    import diag_double2 as Q
    pr = [(Q.E*Q.A*n, Q.E*Q.I*n, Q.E/2.6*2*Q.I*n) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    Uu = P.solve(XX, el+hg, pr, range(n0, len(XX)), F*(64/3)); mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
    R0 = [[i for i in range(n0) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]
    mv = lambda k, c: 1000*math.hypot(np.mean([Uu[6*i, c] for i in R0[k]]), np.mean([Uu[6*i+1, c] for i in R0[k]]))
    allm = max(mv(k, c) for k in mid for c in range(8)); one = max(mv(k, 8+j*8+c) for j, k in enumerate(mid) for c in range(8))
    return allm, one
if __name__ == "__main__":
    print(f"人の腕の固さ {G.KARM:.0f} N/m（confirm_hang.KARM）")
    print(f"鋼のパイプ 直径25mm・厚さ2mm・長さ{L*100:.0f}cm：固さ {KT:,.0f} N/m、1本 {MT:.2f}kg、110本 {110*MT:.0f}kg")
    a, o = share(); print(f"網の先の動き（64N）：全か所同時 {a:.3f}mm ／ 1か所だけ {o:.3f}mm → 1か所だけなら {a/o:.1f}倍固い（周りが助ける分）")
    for nm, k in KS.items():
        print(f"  {nm}：K {k:,.0f} N/m → 3人がつかまった時の1人あたりの固さ {1/(1/G.KARM+3/k):,.0f} N/m（腕だけなら {G.KARM:.0f}）")
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(n, r, s) for n in KS for r in RS for s in SEEDS]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {k: o for k, o in zip(jobs, R)}; OLD = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}
    print("\n押される力（今のつり革との差、12回の平均と95%の幅）・つかまれない人")
    for r in RS:
        now = lambda k: St.mean(OLD["NOW", r, s][k] for s in SEEDS); print(f" {round(r*d.CAP)}人（今のつり革：つかまれない {now('unheld'):.1f}%）")
        for nm in KS:
            row = []
            for k in ("press", "top"):
                c = [100*x/now(k) for x in ci([M[nm, r, s][k]-OLD["NOW", r, s][k] for s in SEEDS])]; row.append(f"{c[0]:+.1f}%（{c[1]:+.1f}〜{c[2]:+.1f}）")
            dn = ci([M[nm, r, s]["top"]-M["網（今の形）", r, s]["top"] for s in SEEDS]); base = St.mean(M["網（今の形）", r, s]["top"] for s in SEEDS)
            print(f"  {nm}：平均 {row[0]}、上位1割 {row[1]}、つかまれない {St.mean(M[nm, r, s]['unheld'] for s in SEEDS):.1f}% ／ 上位1割の網との差 {100*dn[0]/base:+.1f}%（{100*dn[1]/base:+.1f}〜{100*dn[2]/base:+.1f}）", flush=True)
    json.dump({f"{n}_{r}_{s}": o for (n, r, s), o in M.items()}, open("EXPLORE_plainhold.json", "w"))
