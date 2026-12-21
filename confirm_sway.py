"""PREREGISTER_sway.md の H26（降りてくるつり革の揺れ）。実行: python -X utf8 -u confirm_sway.py"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10
import sim_dir as sd
from confirm_retract import grid
from stumble_density import perm_p

B0 = x10.B0
BASE = dict(d.LIM)
SEEDS = range(36000, 36020); RATES = (1.5, 2.0); SPACE = 0.5
LOADS = {"brake": dict(acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0)),
         "lat": dict(acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))}
SWAY = {"B0": "none", "Dfix": None, "D3000": 3000.0, "D1000": 1000.0, "D300": 300.0, "D100": 100.0}
MASS = 0.5     # 降りてきたつり革の動く部分（kg）。仮置き


def job(a):
    c, ld, r, seed = a
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    g = grid(SPACE)
    lay = B0 if c == "B0" else d.Layout("R", B0.facs + g, B0.panels)
    hold = d.match(pos, lay.facs)
    kw = {}
    if c != "B0" and SWAY[c] is not None:
        nb = len(B0.facs)
        kw["columns"] = dict(pos=[f.a for f in g], fac_col={nb + k: k for k in range(len(g))}, r=0.0, k=SWAY[c],
                             m=MASS, soft_t=0.0, soft_k=0.0, n_static=len(B0.panels), contact=False)
    if ld == "lat":
        for k in BASE:
            d.LIM[k] = BASE[k] * 0.7
    out = sd.simulate(pos, hold, lay, rng, **kw, **LOADS[ld])
    d.LIM.update(BASE)
    out["dropped"] = sum(1 for h in hold if h >= len(B0.facs))
    return c, ld, r, seed, out


if __name__ == "__main__":
    with Pool(4) as pool:
        res = pool.map(job, [(c, ld, r, s) for c in SWAY for ld in LOADS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_sway.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    rel = lambda c, ld, r, k: m(c, ld, r, k) / m("B0", ld, r, k)
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===（かっこ内は B0 比）")
            for c in SWAY:
                ps = perm_p(g("B0", ld, r), g(c, ld, r)) if c != "B0" else float("nan")
                print(f"{c:6s} よろけ {m(c, ld, r):5.1%}（p {ps:.4f}）  降りてきた {m(c, ld, r, 'dropped'):5.1f}本"
                      f"  押される力 {rel(c, ld, r, 'press_top10'):.2f}  一番痛い {rel(c, ld, r, 'pres_top10'):.2f}"
                      f"  つかまれない {m(c, ld, r, 'unheld'):5.1%}  動いた距離 {m(c, ld, r, 'move_top10')*100:4.1f}cm")
    M = lambda c, k="stumble", ld="brake", r=2.0: m(c, ld, r, k)
    G = lambda c, ld="brake", r=2.0: g(c, ld, r)
    p = {"c": perm_p(G("B0"), G("D1000")), "f": perm_p(G("B0", "lat"), G("Dfix", "lat"))}
    order = ["Dfix", "D3000", "D1000", "D300", "D100"]
    h = {}
    h["H26a"] = M("Dfix") <= 0.03
    h["H26b"] = all(M(a) <= M(b) for a, b in zip(order, order[1:]))
    h["H26c"] = p["c"] < 0.05
    h["H26d"] = M("D100") >= M("B0")
    h["H26e"] = M("D100", "move_top10") > M("Dfix", "move_top10")
    h["H26f"] = p["f"] < 0.05
    print("\np: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
