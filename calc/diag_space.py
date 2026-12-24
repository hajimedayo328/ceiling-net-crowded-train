"""探索：網の下の部分が顔の高さで場所を取ることで、同じ押し合いの強さで何人乗れるか。あわせて、顔と顔の間に網が入る割合。
人は半径18cmの円（car_dyn と同じ）。頭は半径8cm（仮定）で体の真ん中にあり、頭の上が網の下の端（155cm）より高い人は、網の軸から「網の半径＋頭の半径」より近くに立てない。
押し合いの強さ＝car_dyn.relax と同じ押し広げを400回した後に残る、人どうしの重なりの平均（cm／人）。網のあり・なしで同じ手順。値はモデルの値（未検証）。"""
import math, random, sys, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, confirm_tako_feet as tf, confirm_height as H, net_shape as S
RHEAD = .08; TIPS = np.array(S.TIPS)
def rcone(z):                                             # 高さ z での網の外側の半径（骨の太さ・巻いたゴム込み）
    if z < S.LO[0][0]: return 0.
    zs, rs = zip(*(S.LO+S.HI[1:])); r = float(np.interp(min(z, S.HI[-1][0]), zs, rs)) + (S.WRAP if z <= S.LO[-1][0] else .0015)
    return r
def rex(h):                                               # 身長 h(cm) の人の頭の中心が、網の軸から離れていないといけない距離
    top = h/100
    if top <= S.LO[0][0]: return 0.
    r = rcone(top); r = max(r, S.LO[0][1]+S.CUSH) if top-.23 <= S.LO[0][0]+S.CUSH else r
    return r+RHEAD
def relax(pos, ex, cones, iters=400):
    d0 = 2*d.R; lay = tf.B0; poles = lay.poles()
    for _ in range(iters):
        grid = {}
        for i, (x, y) in enumerate(pos): grid.setdefault((int(x/d0), int(y/d0)), []).append(i)
        for (gx, gy), mem in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx+dx, gy+dy), ())]
            for i in mem:
                for j in near:
                    if j <= i: continue
                    dx, dy = pos[j][0]-pos[i][0], pos[j][1]-pos[i][1]; dd = math.hypot(dx, dy)
                    if dd >= d0: continue
                    if dd == 0: dx, dy, dd = 1e-3, 0., 1e-3
                    p = (d0-dd)/2*1.02; ux, uy = dx/dd, dy/dd; pos[i][0] -= ux*p; pos[i][1] -= uy*p; pos[j][0] += ux*p; pos[j][1] += uy*p
        if cones:
            for i, q in enumerate(pos):
                if ex[i] <= 0: continue
                v = TIPS-q; k = int(np.argmin((v**2).sum(1))); dx, dy = q[0]-TIPS[k][0], q[1]-TIPS[k][1]; dd = math.hypot(dx, dy)
                if dd < ex[i]:
                    if dd < 1e-6: dx, dy, dd = 1e-3, 0., 1e-3
                    q[0], q[1] = TIPS[k][0]+dx/dd*ex[i], TIPS[k][1]+dy/dd*ex[i]
        for q in pos: q[0], q[1] = d.project_out(q[0], q[1], poles, lay.panels)
def squeeze(pos):
    d0 = 2*d.R; P = np.array(pos); D = np.sqrt(((P[:, None]-P[None])**2).sum(-1)); np.fill_diagonal(D, 9); o = np.clip(d0-D, 0, None).sum(1)/2
    return 100*o.mean(), 100*np.sort(D, 1)[:, 0].mean()
def faces(pos, tall):                                     # 近い2人（頭の中心が50cm以内）のうち、目の高さで間に網が入る割合
    P = np.array(pos); n = len(P); tot = sep = 0
    for i in range(n):
        for j in range(i+1, n):
            a, b = P[i], P[j]; dd = np.linalg.norm(b-a)
            if dd > .5: continue
            tot += 1; z = (min(tall[i], tall[j])*.93+2.5)/100; r = rcone(z)
            if r <= 0: continue
            e = b-a; t = np.clip(((TIPS-a)@e)/(e@e), 0, 1); dist = np.linalg.norm(a+t[:, None]*e-TIPS, axis=1)
            if (dist < r).any(): sep += 1
    return 100*sep/max(tot, 1), tot/n
def job(a):
    cones, n, seed = a; sys.setrecursionlimit(20000); pos = d.board(n, random.Random(seed), tf.B0); tall = H.people(n, seed, .5); ex = [rex(h) for h in tall]
    relax(pos, ex, cones); sq, nn = squeeze(pos); viol = 100*St.mean(float(ex[i] > 0 and np.min(np.hypot(*(TIPS-pos[i]).T)) < ex[i]-.01) for i in range(n)); fs, pairs = faces(pos, tall) if cones else (0., 0.)
    return {"sq": sq, "nn": nn, "viol": viol, "faces": fs, "pairs": pairs}
if __name__ == "__main__":
    g = [h for s in range(50) for h in H.people(1000, 900000+s, .5)]
    print(f"頭の上が155cmより高い人 {100*St.mean(h > 155 for h in g):.0f}%。網の軸から離れる距離：160cm {100*rex(160):.1f}cm、170cm {100*rex(170):.1f}cm、180cm {100*rex(180):.1f}cm")
    print(f"立つ場所の広さ {d.CAR_L*d.CAR_W-2*d.SEAT_D*sum(b-a for a, b in d.SEATS):.1f}m²、網の場所（170cmの人が立てない円）の合計 {len(S.TIPS)*math.pi*rex(170)**2:.1f}m²", flush=True)
    rates = [1.40, 1.50, 1.60, 1.70, 1.75, 1.80]; seeds = range(81000, 81006)
    jobs = [(c, round(r*d.CAP)-d.N_SEATS, s) for c in (False, True) for r in rates for s in seeds]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {}
    for (c, n, s), o in zip(jobs, R): M.setdefault((c, n), []).append(o)
    print("\n混雑率（立つ人）／ 押し合いの強さ cm/人：網なし・網あり ／ 一番近い人まで cm：網なし・網あり ／ 網の中に頭が残る人 ／ 近い2人のうち目の高さで網が間に入る割合")
    for r in rates:
        n = round(r*d.CAP)-d.N_SEATS; a, b = M[False, n], M[True, n]; m = lambda L, k: St.mean(x[k] for x in L)
        print(f"{r*100:.0f}%（{n}人）／ {m(a, 'sq'):.2f}・{m(b, 'sq'):.2f} ／ {m(a, 'nn'):.1f}・{m(b, 'nn'):.1f} ／ {m(b, 'viol'):.1f}% ／ {m(b, 'faces'):.0f}%（1人あたり近い相手 {m(b, 'pairs'):.1f}人）")
    import json; json.dump({f"{int(c)}_{n}": v for (c, n), v in M.items()}, open("EXPLORE_space.json", "w"))
