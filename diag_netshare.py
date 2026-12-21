"""探索：網の力の分け合い（ばねの網＝電気の回路、有効抵抗）を群衆の計算に入れる。
今までは「全部の先に3人ずつ、同じ向きに64N」のときの先の動き（1.219mm）から1か所の固さ K を一つ決め、人ごとの柔らかさ＝腕＋（その先の人数）/K としていた。
ここでは網の骨組み（net_shape.py の今の形・疲労対応の束ね）から、先 j を 1N 引いたときの先 i の動き C[i,j]（前後・左右それぞれ）を全部求め、
人ごとの柔らかさ＝腕 1/KARM ＋ Σ_j C[i,j]×（先 j の人数）× 1 人あたりの力の割合（今までと同じく1人 64/3 N を基準にし、人数でそのまま比例）とする。
つまり「その場でつかまっている人の並び」で、混んだ先は空いた隣に助けてもらう。全員が同じ向きに同じ力で引く仮定は今までと同じ。
位置・人・乱数（種80000〜80011）は H62/H64 と同じ。比べる相手は EXPLORE_plainhold.json の「網（今の形）」（K 52,502）と「鋼のパイプ25mm」。"""
import sys, json, math, random, statistics as St
from collections import Counter
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_hang as G, confirm_height as H, diag_tube_count as T, net_shape as NS, confirm_tip as T62
from confirm_fatigue3 import GAPS
from confirm_grip import ci
CF = "EXPLORE_netshare_C.npz"
def build():
    import diag_upper as U, diag_netpattern as P, diag_double2 as Q
    tips, X, el, ph, sig = U.g; XX, hg = U.XX, U.hg; n0 = len(X)
    num = {tuple(tuple(p) for p in s): v for s, v in json.load(open(NS._f))}; ns = [num.get(s, 1) for s in sig]
    pr = [(Q.E*Q.A*n, Q.E*Q.I*n, Q.E/2.6*2*Q.I*n) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    R0 = [[i for i in range(n0) if abs(X[i][2]-NS.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < NS.LO[0][1]+.02] for t in tips]
    nt = len(tips); f = np.zeros((6*len(XX), 2*nt))
    for j, ids in enumerate(R0):
        for i in ids: f[6*i, j] += 1/len(ids); f[6*i+1, nt+j] += 1/len(ids)
    Uu = P.solve(XX, el+hg, pr, range(n0, len(XX)), f)
    Cx = np.array([[np.mean([Uu[6*i, j] for i in R0[k]]) for j in range(nt)] for k in range(nt)])
    Cy = np.array([[np.mean([Uu[6*i+1, nt+j] for i in R0[k]]) for j in range(nt)] for k in range(nt)])
    # 骨組みの計算は車両の一部（先26か所、x 7.6〜11.9m）だけなので、1両110か所の表は「同じ列・同じずれ」の値を真ん中の先から写して作る。
    # 1か所を引いたときの周りの動きは 0.5m 先で3〜4%、2m先でほぼ0（EXPLORE_netshare.txt の前の行）なので、範囲の外は0とする。
    T = np.array(tips); A = NS.A; key = lambda p, q: (round(2*(q[0]-p[0])/A), round(p[1], 2), round(q[1], 2))
    ref = {}
    for y in sorted(set(round(t[1], 2) for t in tips)):
        k = min((k for k in range(nt) if round(tips[k][1], 2) == y), key=lambda k: abs(tips[k][0]-9.75)); ref[y] = k
    tab = {}
    for y, k in ref.items():
        for j in range(nt): tab[key(tips[k], tips[j])] = (Cx[j, k], Cy[j, k])     # 先 k を引いたときの先 j の動き
    N = len(NS.TIPS); FX, FY = np.zeros((N, N)), np.zeros((N, N)); miss = 0
    for j, p in enumerate(NS.TIPS):
        for i, q in enumerate(NS.TIPS):
            v = tab.get(key(p, q))
            if v is None: miss += 1; continue
            FX[i, j], FY[i, j] = v
    print(f"写した表：抜け（2m より遠い組）{miss} 組 ／ 全 {N*N} 組", flush=True)
    Cx, Cy = FX, FY
    np.savez(CF, Cx=Cx, Cy=Cy); return Cx, Cy
def load():
    z = np.load(CF); return z["Cx"], z["Cy"]
def job(a):
    r, seed = a; Cx, Cy = load(); sys.setrecursionlimit(20000); pos = H.board(r, seed); tall = H.people(len(pos), seed, .5)
    tips = [replace(T.S0, a=p, cap=3) for p in NS.TIPS]; facs = tips+T.POLE; n = len(tips); low = [155.]*n+[None]*len(T.POLE)
    hold = T62.match(pos, tall, facs, low); net = [0 <= k < n for k in hold]; cnt = Counter(k for k, q in zip(hold, net) if q); c = np.array([cnt[k] for k in range(n)], float)
    sx, sy = Cx@c, Cy@c                                    # 先 i の、1人1Nあたりの動き（並び全体から）
    law = lambda k: ((1/(1/G.KARM+sx[k]), G.INF, 1.0), (1/(1/G.KARM+sy[k]), G.INF, 1.0))
    o = sd.simulate(pos, hold, d.Layout("N155", facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=[None if k < 0 else 1.0 if q else H.BARK for k, q in zip(hold, net)], hang=[law(k) if q else None for k, q in zip(hold, net)])
    used = [k for k in range(n) if cnt[k]]
    kp = [1/(1/G.KARM+sx[k]) for k in used]; kold = [1/(1/G.KARM+cnt[k]/(64/.001219)) for k in used]
    return {**T62.out(o["pp"]["press"], hold, tall), "kp": St.mean(kp), "kold": St.mean(kold), "kmin": min(kp), "cnt": dict(Counter(int(cnt[k]) for k in range(n)))}
if __name__ == "__main__":
    Cx, Cy = build(); n = len(Cx); three = 3*np.ones(n)
    mid = [k for k, t in enumerate(NS.TIPS) if abs(t[0]-9.75) < .6]
    print(f"確かめ：全部の先に3人・1人64/3N のときの先の動き（真ん中あたり）前後 {1000*64/3*(Cx@three)[mid].max():.3f}mm・左右 {1000*64/3*(Cy@three)[mid].max():.3f}mm（今までの値 1.219mm は8方向の最大）")
    print(f"1か所だけ64N：前後 {1000*64*np.diag(Cx)[mid].max():.3f}mm・左右 {1000*64*np.diag(Cy)[mid].max():.3f}mm（今までの値 0.898mm）")
    print(f"隣の先への伝わり（前後）：1か所を引いたとき、隣の先は自分の {100*np.median([Cx[k, k+1]/Cx[k, k] for k in range(n-1) if abs(NS.TIPS[k][1]-NS.TIPS[k+1][1]) < 1e-6]):.0f}% 動く", flush=True)
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(r, s) for r in RS for s in SEEDS]
    with Pool(4) as p: R = p.map(job, jobs)
    M = dict(zip(jobs, R)); json.dump({f"{r}_{s}": o for (r, s), o in M.items()}, open("EXPLORE_netshare.json", "w"))
    PH = json.load(open("EXPLORE_plainhold.json")); from resume_pool import load as ld; from pathlib import Path
    OLD = {tuple(json.loads(k)): v for k, v in ld(Path("RESULTS_tip_part.jsonl")).items()}
    print("\n押される力（今のつり革との差、12回の平均と95%の幅）")
    for r in RS:
        now = lambda k: St.mean(OLD["NOW", r, s][k] for s in SEEDS)
        print(f" {round(r*d.CAP)}人：つかまった人の固さの平均 今までの計算 {St.mean(M[r, s]['kold'] for s in SEEDS):.0f} → 分け合いあり {St.mean(M[r, s]['kp'] for s in SEEDS):.0f} N/m（一番柔らかい先 {min(M[r, s]['kmin'] for s in SEEDS):.0f}）／ 先の人数 {M[r, SEEDS[0]]['cnt']}")
        for nm, get in (("網（今までの計算）", lambda s: PH[f"網（今の形）_{r}_{s}"]), ("網（分け合いあり）", lambda s: M[r, s]), ("鋼のパイプ", lambda s: PH[f"鋼のパイプ25mm_{r}_{s}"])):
            row = []
            for k in ("press", "top"):
                c = [100*x/now(k) for x in ci([get(s)[k]-OLD["NOW", r, s][k] for s in SEEDS])]; row.append(f"{c[0]:+.1f}%（{c[1]:+.1f}〜{c[2]:+.1f}）")
            print(f"  {nm}：平均 {row[0]}、上位1割 {row[1]}", flush=True)
        for k in ("press", "top"):
            c = [100*x/now(k) for x in ci([M[r, s][k]-PH[f"網（今の形）_{r}_{s}"][k] for s in SEEDS])]
            print(f"  分け合いあり−今まで（{k}）：{c[0]:+.2f}%（{c[1]:+.2f}〜{c[2]:+.2f}）")
