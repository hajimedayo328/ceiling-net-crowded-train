"""PREREGISTER_aisle_forest.md の判定スクリプト。実行: python -X utf8 confirm_aisle.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round5 as x5
from stumble_density import perm_p

NAMES = {k.split()[0]: k for k in x5.LAYS}
USE = ["B0", "L3", "L3d", "W4"]
SEEDS = range(21000, 21020)
RATES = (1.5, 2.0)

def build(code, extra):
    facs = []
    for f in x5.LAYS[NAMES[code]]:
        g = d.Fac(f.kind, f.cap, f.a, f.b, f.reach + (extra if f.kind in ("strap", "pole", "bar") else 0.0), f.obstacle, f.lim_kind)
        facs.append(g)
    return d.Layout(code, facs)

def job(a):
    code, extra, r, s = a
    return code, extra, r, s, d.run(build(code, extra), r, s)

def get(res, code, extra, r, key):
    return [q[4][key] for q in res if q[0] == code and q[1] == extra and q[2] == r]

if __name__ == "__main__":
    tasks = [(c, 0.0, r, s) for c in USE for r in RATES for s in SEEDS]
    tasks += [(c, 0.10, r, s) for c in ("B0", "L3") for r in RATES for s in SEEDS]
    with Pool(8) as p:
        res = p.map(job, tasks)
    json.dump(res, open("RESULTS_aisle_forest.json", "w", encoding="utf-8"))
    m = lambda c, r, k="stumble", e=0.0: statistics.mean(get(res, c, e, r, k))
    for e in (0.0, 0.10):
        print(f"\n--- 手の届く幅 +{e:.2f}m ---")
        for r in RATES:
            for c in (USE if e == 0.0 else ["B0", "L3"]):
                print(f"{r*100:.0f}% {c:4s} よろけ {m(c, r, e=e):6.1%}  つかまれない {m(c, r, 'unheld', e):6.1%}  3人以上と接触 {m(c, r, 'touch3', e):6.1%}  押される上位10% {m(c, r, 'press_top10', e):5.0f}N")
    pa = {r: perm_p(get(res, "B0", 0.0, r, "stumble"), get(res, "L3", 0.0, r, "stumble")) for r in RATES}
    h11a = m("B0", 1.5) - m("L3", 1.5) >= 0.03 and m("B0", 2.0) - m("L3", 2.0) >= 0.02 and all(v < 0.05 for v in pa.values())
    h11b = all(abs(m("L3", r) - m("L3d", r)) <= 0.015 for r in RATES)
    h11c = (m("B0", 1.5) - m("W4", 1.5)) >= 0.5 * (m("B0", 1.5) - m("L3", 1.5))
    h11d = m("B0", 2.0, "touch3") - m("L3", 2.0, "touch3") >= 0.03
    pe = {r: perm_p(get(res, "B0", 0.10, r, "stumble"), get(res, "L3", 0.10, r, "stumble")) for r in RATES}
    h11e = all(m("L3", r, e=0.10) < m("B0", r, e=0.10) for r in RATES) and all(v < 0.05 for v in pe.values())
    print(f"\np（B0>L3）: 150% {pa[1.5]:.4f} 200% {pa[2.0]:.4f} ／ 幅+0.10: 150% {pe[1.5]:.4f} 200% {pe[2.0]:.4f}")
    for k, v in (("H11a", h11a), ("H11b", h11b), ("H11c", h11c), ("H11d", h11d), ("H11e", h11e)):
        print(k, "当たり" if v else "外れ")
