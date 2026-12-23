"""探索：駅で網全体ではなく「先端だけ」を上げる（2026-12-23、チームで考えていた形）。先の部分（155〜180cm）が、上の広がった部分（180cmより上、動かない）の中へ引っ込む。
何か所上げれば足りるか：全部／ドアの近くだけ。手順・種・人は diag_doorlift（EXPLORE_doorlift.json）と同じ。頭がよける距離は、上がった先と、動かない上の部分の大きい方。
使い方：python diag_tiplift.py check ／ python diag_tiplift.py run"""
import json, sys, time, statistics as St, numpy as np
from multiprocessing import Pool
import net_shape as S, diag_door as D, diag_space as Sp, confirm_height as H, car_dyn as d
ALL = np.array(S.ALL); C = D.DOOR; REX = Sp.rex; WALLS, FIELD = D.walls, D.field
def upper(h):                                            # 動かない上の部分（180cmより上）
    return Sp.rcone(h/100)+Sp.RHEAD if h/100 > S.LO[-1][0] else 0.
def tip(h, up):                                          # 先だけ up cm 上がった時
    z = h/100-up/100
    low = 0. if z <= S.LO[0][0] else max(Sp.rcone(min(z, S.LO[-1][0])), S.LO[0][1]+S.CUSH if z-.23 <= S.LO[0][0]+S.CUSH else 0.)+Sp.RHEAD
    return max(low, upper(h))
UP = {"NONE": lambda h: REX(h), "WHOLE18": lambda h: REX(h-18), "TIP18": lambda h: tip(h, 18), "TIP25": lambda h: tip(h, 25)}
near = lambda t: np.min([abs(t[0]-c) for c in S.DOORS]); wall = lambda t: min(t[1], S.CAR_W-t[1])
SETS = {"全部": lambda t: True, "ドアの先だけ": lambda t: wall(t) < .5, "ドア幅・両側": lambda t: near(t) < .8 and wall(t) < 1.2, "ドア幅・横いっぱい": lambda t: near(t) < .8}
def run(kind, sel, r, f, s, l):
    near_tips = np.array([t for t in S.ALL if D.X0-.3 <= t[0] <= D.X1+.3]); m = np.array([SETS[sel](t) for t in near_tips]); GU, GN = near_tips[m], near_tips[~m]
    n = round((r*d.CAP-d.N_SEATS)/4); tall = H.people(n+n, s, .5); cut = lambda e: max(e-l, 0.) if e > 0 else 0.
    e0 = np.array([cut(REX(h)) for h in tall]); e1 = np.array([cut(UP[kind](h)) for h in tall]); q = lambda e: np.ceil(e*100)/100
    PAIR = [(0., 0.)]+sorted({(float(a), float(b)) for a, b in zip(q(e0), q(e1))}-{(0., 0.)}); code = {h: PAIR.index((float(a), float(b))) for h, a, b in zip(tall, q(e0), q(e1))}
    Sp.rex = lambda h: (code[h]-.5)/100+l if code[h] else 0.   # D.run の道の地図の番号として（よける距離の組）を渡す。押し返しは下の walls が e0・e1 を直接使う
    fields = {}
    def walls(P, ex, cones, V=None):
        if not cones: return WALLS(P, ex, False, V)
        if not len(GN): D.TIPS = GU; return WALLS(P, e1[:len(P)], True, V)
        D.TIPS = GN; P, V = WALLS(P, e0[:len(P)], True, V)
        for c in GU:                                     # 上げた先（人の押し出しだけ。壁・座席は上で1回だけ）
            v = P-c; rr = e1[:len(P)]; dd = np.sqrt((v**2).sum(1))+1e-9; k = (dd < rr) & (rr > 0) & (P[:, 1] > 0)
            if k.any(): P[k] = c+v[k]/dd[k, None]*rr[k][:, None]
        return P, V
    def grid(e):
        a, u = PAIR[round(e*100)]; D.TIPS = GN; XX, YY, ok = FG(a)
        if u > 0:
            for tx, ty in GU: ok &= (XX-tx)**2+(YY-ty)**2 >= u**2
        return XX, YY, ok
    def field(k, e):
        if (k, e) not in fields: D.FIELDS.clear(); fields[k, e] = FIELD(k, e)
        return fields[k, e]
    D.walls, D.free_grid, D.field = walls, grid, field; return D.run(True, r, f, s, l)
FG = D.free_grid
def job(a): return run(*a)
RATES, FR, LE, SEEDS = (1.5, 1.75, 2.0), (.2, .4), (0., .06), range(85000, 85020)
CASES = [("TIP18", "全部"), ("TIP25", "全部"), ("TIP18", "ドア幅・横いっぱい"), ("TIP18", "ドア幅・両側"), ("TIP18", "ドアの先だけ")]
if __name__ == "__main__":
    inn = lambda z: float(np.interp(z, [1.8, 1.96, 2.1], [.094, .165, .165])); gap = {u: min(inn(z+u/100)-(np.interp(z, *zip(*S.LO))+S.WRAP) for z in np.linspace(1.55, 1.8, 60) if z+u/100 >= 1.8) for u in (18, 25)}
    print("引っ込む時の、上の部分とのすき間の最小 cm", {k: round(100*float(v), 1) for k, v in gap.items()}, "上がった先の上の端 m", [1.98, 2.05], "天井 2.28")
    for k, f in SETS.items(): print(k, "1両", sum(map(f, S.ALL)), "か所（片側のドアの分", sum(f(t) and t[1] <= 1.4+1e-6 for t in S.ALL), "）")
    print("よける距離 cm（160・170・175・180・185cmの人）", {k: [round(100*f(h), 1) for h in (160, 170, 175, 180, 185)] for k, f in UP.items()})
    if sys.argv[1] == "check":
        old = json.load(open("EXPLORE_doorlift.json")); dt = json.load(open("RESULTS_doortip.json"))["door"]; t = time.time()
        J = [("WHOLE18", "全部", 1.5, .2, 85000+i, 0.) for i in range(2)]+[("NONE", "全部", 1.5, .2, 85000+i, 0.) for i in range(2)]+[("WHOLE18", "全部", 2.0, .4, 85000+i, .06) for i in range(4)]
        with Pool(4) as p: R = p.map(job, J)
        print("前の結果と一致：", [round(r["tot"], 2) for r in R], [round(old["LIFT_0.0_1.5_0.2"][i]["tot"], 2) for i in range(2)]+[round(dt[f"D1W_1.5_0.2_{85000+i}_0.0"]["tot"], 2) for i in range(2)]+[round(old["LIFT_0.06_2.0_0.4"][i]["tot"], 2) for i in range(4)], f"{time.time()-t:.0f}秒"); sys.exit()
    J = [(k, s, r, f, q, l) for k, s in CASES for l in LE for r in RATES for f in FR for q in SEEDS]
    with Pool(4) as p: R = p.map(job, J, chunksize=4)
    json.dump([[*j, o] for j, o in zip(J, R)], open("EXPLORE_tiplift.json", "w"), ensure_ascii=False)
    old = json.load(open("EXPLORE_doorlift.json")); dt = json.load(open("RESULTS_doortip.json"))["door"]; key = [(l, r, f, i) for l in LE for r in RATES for f in FR for i in range(20)]
    base = [dt[f"NONE_{r}_{f}_{85000+i}_0.0"] for l, r, f, i in key]; G = {"網のまま": [dt[f"D1W_{r}_{f}_{85000+i}_{l}"] for l, r, f, i in key], "網全体を18cm": [old[f"LIFT_{l}_{r}_{f}"][i] for l, r, f, i in key]}
    for c in CASES: G[f"{c[0]} {c[1]}"] = [o for j, o in zip(J, R) if j[:2] == c]
    rng = np.random.default_rng(0); print("今のつり革との差 秒（同じ種どうし、240回の真ん中の値、95%の幅）／終わらない回（今のつり革", sum(b["stuck"] for b in base), "）")
    for k, o in G.items():
        x = np.array([a["tot"]-b["tot"] for a, b in zip(o, base)]); bs = np.median(x[rng.integers(0, 240, (4000, 240))], 1); print(f"{k}：{np.median(x):+.1f}（{np.percentile(bs, 2.5):+.1f}〜{np.percentile(bs, 97.5):+.1f}）／{sum(a['stuck'] for a in o)}", flush=True)
