"""探索：ドア1か所のまわり（隣のドアとの中間まで、x 4.85〜9.75m）で、降りる人が全員降り、そのあと乗る人が全員乗るまでの時間を、網のあり・なしで比べる。
人は半径18cmの円で、目的地へ向かう力・人や壁から押し返される力で動く（ソーシャルフォース型の簡単な形）。残る人は元の場所へ弱く戻ろうとするが、押されれば道をあける。
網あり：頭の上が155cmより高い人は、網の軸から rex(h)（diag_space.py、15〜18cm）より近づけない（壁と同じ押し返し）。
歩く向き：座席・ポール・網（背の高い人）を避けた「行き先までの道のりの地図」（2.5cm格子、最短の道）に沿う。網あり・なしで同じ方法。
LEAN：頭を体の真ん中からずらせる量（首をかしげる・体を傾ける）。網から離れる距離は rex(h)−LEAN。
仮定（未確認）：歩く速さ1.0m/s、反応0.5秒、ドア幅1.3m、降り終わってから乗り始める、乗る人の数＝降りる人の数。値はモデルの値（未検証）。"""
import math, random, sys, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, confirm_tako_feet as tf, confirm_height as H, net_shape as S, diag_space as Sp
X0, X1, DOOR, DH, W, R = 4.85, 9.75, 7.3, .65, d.CAR_W, d.R
SEATR = [(X0, 6.46, 0, d.SEAT_D), (X0, 6.46, W-d.SEAT_D, W), (8.14, X1, 0, d.SEAT_D), (8.14, X1, W-d.SEAT_D, W)]
POLES = np.array([p for p in tf.B0.poles() if X0-.01 <= p[0] <= X1+.01]); TIPS = np.array([t for t in S.TIPS if X0-.3 <= t[0] <= X1+.3])
V0, TAU, KC, KA, DT, TMAX = 1.0, .5, 400., .6, .02, 150.
NOISE = .5                                               # ふらつき m/s²（仮定）
def board_section(n, rng):                                # 区間の立つ場所に n 人を置いて押し広げる
    pts = []
    while len(pts) < n:
        x, y = rng.uniform(X0+R, X1-R), rng.uniform(R, W-R)
        if any(a <= x <= b and c-R < y < e+R for a, b, c, e in SEATR): continue
        pts.append([x, y])
    P = np.array(pts)
    for _ in range(300): P = walls(push(P), np.zeros(len(P)), False)[0]
    return P
def push(P):                                             # 重なりを半分ずつ押し広げる（car_dyn.relax と同じ考え）
    D = P[:, None]-P[None]; dist = np.sqrt((D**2).sum(-1))+np.eye(len(P)); ov = np.clip(2*R-dist, 0, None); np.fill_diagonal(ov, 0)
    return P+((ov/2*1.02/dist)[:, :, None]*D).sum(1)
def contact(P, ex, cones):                               # 人どうしの押し返し（加速度）
    D = P[:, None]-P[None]; dist = np.sqrt((D**2).sum(-1))+np.eye(len(P)); ov = np.clip(2*R-dist, 0, None); np.fill_diagonal(ov, 0)
    return (KC*ov/dist)[:, :, None].__mul__(D).sum(1)
def walls(P, ex, cones, V=None):                         # 壁・座席・ポール・網（背の高い人）から押し出す。位置を直して、壁に向かう速さを消す
    P = P.copy(); V = None if V is None else V.copy(); y = P[:, 1]; x = P[:, 0]
    inside = y > 0
    out = ~inside & ((x < DOOR-DH+R) | (x > DOOR+DH-R)) & (y > -R)   # ドアの外の壁
    P[out, 1] = -R
    P[:, 1] = np.where(inside, np.minimum(P[:, 1], W-R), P[:, 1]); P[:, 0] = np.clip(P[:, 0], X0+R, X1-R)
    for a, b, c, e in SEATR:
        m = (P[:, 0] > a-R) & (P[:, 0] < b+R) & (P[:, 1] > c-R) & (P[:, 1] < e+R) & inside
        if m.any():
            top = e+R if c == 0 else None; bot = c-R if c > 0 else None
            if top is not None: P[m, 1] = np.maximum(P[m, 1], top)
            if bot is not None: P[m, 1] = np.minimum(P[m, 1], bot)
    for obs, rr in [(POLES, np.full(len(P), R+d.POLE_R))]+([(TIPS, ex)] if cones else []):
        for c in obs:
            v = P-c; dd = np.sqrt((v**2).sum(1))+1e-9; m = (dd < rr) & (rr > 0) & (P[:, 1] > 0)
            if m.any(): P[m] = c+v[m]/dd[m, None]*rr[m][:, None]
    return P, V
import scipy.sparse as sp_, scipy.sparse.csgraph as cg
HG = .025; GX = np.arange(X0, X1+1e-9, HG); GY = np.arange(-2.5, W+1e-9, HG); FIELDS = {}
def free_grid(e):                                        # 体の中心が置ける格子（e は網から離れる距離、0 なら網なし）
    XX, YY = np.meshgrid(GX, GY, indexing="ij"); ok = (XX >= X0+R) & (XX <= X1-R) & (YY <= W-R) & (YY >= -2.5)
    ok &= ~((YY > -R) & (YY < R) & (np.abs(XX-DOOR) > DH-R))  # ドアの外の壁
    for a, b, c, e2 in SEATR: ok &= ~((XX > a-R) & (XX < b+R) & (YY > c-R) & (YY < e2+R))
    for px, py in POLES: ok &= (XX-px)**2+(YY-py)**2 >= (R+d.POLE_R)**2
    if e > 0:
        for tx, ty in TIPS: ok &= (XX-tx)**2+(YY-ty)**2 >= e**2
    return XX, YY, ok
def field(kind, e):                                      # 行き先までの最短の道のり（格子ごと）
    key = (kind, round(e, 3))
    if key in FIELDS: return FIELDS[key]
    XX, YY, ok = free_grid(e); nx, ny = ok.shape; idx = -np.ones(ok.shape, int); idx[ok] = np.arange(ok.sum())
    rows, cols, w = [], [], []
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        a = idx[max(0, -dx):nx-max(0, dx), max(0, -dy):ny-max(0, dy)]; b = idx[max(0, dx):nx-max(0, -dx) or None, max(0, dy):ny-max(0, -dy) or None]
        m = (a >= 0) & (b >= 0); rows += [a[m]]; cols += [b[m]]; w += [np.full(m.sum(), HG*math.hypot(dx, dy))]
    rows, cols, w = map(np.concatenate, (rows, cols, w)); Gm = sp_.coo_matrix((w, (rows, cols)), shape=(ok.sum(),)*2).tocsr()
    tgt = (YY < -2.0) if kind == "out" else (YY > 1.0)
    src = idx[ok & tgt]; D = cg.dijkstra(Gm, directed=False, indices=src, min_only=True)
    F = np.full(ok.shape, np.inf); F[ok] = D; FIELDS[key] = F; return F
def step_dir(F, x, y):                                   # 地図で一番近づく向き（まわり15cmの中で道のりが一番短い格子へ）
    i, j = int(round((x-X0)/HG)), int(round((y+2.5)/HG))
    for k in (6, 12, 24):
        a, b = max(0, i-k), max(0, j-k); W_ = F[a:i+k+1, b:j+k+1]
        if np.isfinite(W_).any():
            p, q = np.unravel_index(np.argmin(W_), W_.shape)
            if W_[p, q] == 0 and F[min(max(i, 0), F.shape[0]-1), min(max(j, 0), F.shape[1]-1)] == 0: return None
            v = np.array([GX[a+p]-x, GY[b+q]-y]); L = np.linalg.norm(v); return v/L if L > 1e-6 else None
    return None
def run(cones, rate, frac, seed, lean=0.):
    rng = random.Random(seed); n = round((rate*d.CAP-d.N_SEATS)/4); P = board_section(n, rng); tall = np.array(H.people(n+n, seed, .5))
    ex = np.array([max(Sp.rex(h)-lean, 0.) if Sp.rex(h) > 0 else 0. for h in tall]); eq = np.ceil(ex*100)/100 if cones else np.zeros_like(ex)
    if cones:                                            # 網を入れてから落ち着かせる（背の高い人は網の下から出る）
        for _ in range(300): P = walls(push(P), ex[:n], True)[0]
    na = round(n*frac); alight = set(rng.sample(range(n), na)); home = P.copy(); nb = na
    Q = np.array([[DOOR+s*rng.uniform(.75, 1.6), -rng.uniform(.4, 1.4)] for s in [(-1)**k for k in range(nb)]])
    A = np.vstack([P, Q]); V = np.zeros_like(A); role = np.array([1 if i in alight else 0 for i in range(n)]+[2]*nb); E = ex[:n+nb]
    nrng = np.random.default_rng(seed); t = 0.; t_al = None; active_b = False
    while t < TMAX:
        G = np.zeros_like(A)
        for i in range(len(A)):
            if role[i] == 0: G[i] = KA*(home[i]-A[i])-V[i]/TAU*.5; continue
            if role[i] == 2 and not active_b: G[i] = -V[i]/TAU; continue
            u = step_dir(field("out" if role[i] == 1 else "in", float(eq[i])), *A[i])
            G[i] = ((V0*u if u is not None else 0)-V[i])/TAU
        G += contact(A, E, cones) + NOISE*nrng.standard_normal(A.shape)   # ふらつき（網あり・なし同じ）
        V = V+DT*G; spd = np.linalg.norm(V, axis=1); V[spd > 1.5] *= (1.5/spd[spd > 1.5])[:, None]
        newA = A+DT*V; newA2, _ = walls(newA, E, cones); V += (newA2-newA)/DT*.5; A = newA2; t += DT
        if t_al is None and all(A[i, 1] < -.25 for i in range(n) if role[i] == 1): t_al = t; active_b = True
        if t_al is not None and all(A[i, 1] > .3 for i in range(n, len(A))): return {"al": t_al, "bo": t-t_al, "tot": t, "n": n, "na": na, "stuck": 0}
    return {"al": t_al or TMAX, "bo": TMAX-(t_al or TMAX), "tot": TMAX, "n": n, "na": na, "stuck": 1}
def job(a): return run(*a)
if __name__ == "__main__":
    rates, fracs, seeds = (1.5, 1.75, 2.0), (.2, .4), range(82000, 82020); CASES = [(False, 0.), (True, 0.), (True, .06), (True, .10)]
    jobs = [(c, r, f, s, l) for c, l in CASES for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: R_ = p.map(job, jobs)
    M = {}
    for (c, r, f, s, l), o in zip(jobs, R_): M.setdefault((c, l, r, f), []).append(o)
    print("混雑率・降りる割合（区間の人数）／ 乗り降り全体の時間 秒（20回の真ん中の値）：網なし・網あり頭ずらし0・6cm・10cm ／ 網なしとの差の真ん中の値（同じ乱数どうし） ／ 150秒で終わらなかった回（同じ順）")
    for r in rates:
        for f in fracs:
            L = [M[k+(r, f)] for k in CASES]
            dif = [[y["tot"]-x["tot"] for x, y in zip(L[0], X)] for X in L[1:]]
            print(f"{r*100:.0f}%・{f*100:.0f}%（{L[0][0]['n']}人、降り{L[0][0]['na']}人）／ " + "・".join(f"{St.median(x['tot'] for x in X):.1f}" for X in L)
                  + " ／ " + "・".join(f"{St.median(D_):+.1f}" for D_ in dif) + " ／ " + "・".join(str(sum(x['stuck'] for x in X)) for X in L), flush=True)
    import json; json.dump({f"{int(c)}_{l}_{r}_{f}": v for (c, l, r, f), v in M.items()}, open("EXPLORE_door.json", "w"))
