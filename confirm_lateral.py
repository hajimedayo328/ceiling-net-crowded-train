"""PREREGISTER_lateral_limit.md の H20。実行: python -X utf8 confirm_lateral.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import confirm_curve as cc
import sim_dir as sd
from stumble_density import perm_p

BASE = dict(d.LIM)
FS = (0.7, 0.5); SEEDS = range(30000, 30020); RATES = (1.5, 2.0); SHAPES = cc.SHAPES


def job(a):
    c, f, r, s = a
    for k in BASE:
        d.LIM[k] = BASE[k] * f
    out = sd.run(cc.layout(c), r, s, acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))
    d.LIM.update(BASE)
    return c, f, r, s, out


if __name__ == "__main__":
    with Pool(4) as p:
        res = p.map(job, [(c, f, r, s) for c in SHAPES for f in FS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_lateral.json", "w", encoding="utf-8"), ensure_ascii=False)
    br = json.load(open("RESULTS_curve.json", encoding="utf-8"))
    g = lambda c, f, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == f and q[2] == r]
    m = lambda c, f, r, k="stumble": statistics.mean(g(c, f, r, k))
    mb = lambda c, r: statistics.mean(q[4]["stumble"] for q in br if q[0] == c and q[1] == "brake" and q[2] == r)
    for f in FS:
        for r in RATES:
            print(f"\n=== 上限×{f} 横0.9 {r*100:.0f}% ===")
            for c in sorted(SHAPES, key=lambda c: m(c, f, r)):
                print(f"{c:4s} よろけ {m(c, f, r):6.1%}  押される上位10% {m(c, f, r, 'press_top10'):5.0f}N  p(B0>x) {perm_p(g('B0', f, r), g(c, f, r)) if c != 'B0' else float('nan'):.4f}  {cc.N8.get(c, c)}")
    rel = lambda c, f, r: (m("B0", f, r) - m(c, f, r)) / m("B0", f, r) if m("B0", f, r) > 0 else float("nan")
    rho = cc.spearman({c: mb(c, 2.0) for c in SHAPES}, {c: m(c, 0.5, 2.0) for c in SHAPES})
    h = {"H20a": m("B0", 0.5, 2.0) >= 0.05,
         "H20b": m("H4", 0.5, 2.0) == min(m(c, 0.5, 2.0) for c in SHAPES),
         "H20c": all(rel(c, 0.5, 1.5) >= 0.4 for c in ("H12", "X2")),
         "H20d": rho >= 0.5}
    print(f"\n順位相関（200%、ブレーキ対 横・上限×0.5）= {rho:.2f}")
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
