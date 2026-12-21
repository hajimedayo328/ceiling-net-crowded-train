"""PREREGISTER_rail_strap.md の判定スクリプト。実行: python -X utf8 confirm_rail.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import explore_round7 as x7
from stumble_density import perm_p

NAMES = {k.split()[0]: k for k in x7.LAYS}
USE = ["B0", "R1", "R2", "R2u", "R3", "R3u"]
SEEDS = range(23000, 23020); RATES = (1.5, 2.0)

if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(x7.job, [(NAMES[c], r, s) for c in USE for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_rail_strap.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == NAMES[c] and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in USE:
            print(f"{c:4s} よろけ {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld'):6.1%}  3人以上と接触 {m(c, r, 'touch3'):6.1%}  {NAMES[c]}")
    pa = {r: perm_p(g("R2u", r), g("B0", r)) for r in RATES}
    pc = {r: perm_p(g("B0", r), g("R3u", r)) for r in RATES}
    h13a = all(m("R2u", r) > m("B0", r) and pa[r] < 0.05 for r in RATES)
    red = lambda c: m("B0", 1.5) - m(c, 1.5)
    h13b = red("R1") < 0.5 * red("R3") and red("R2") < 0.5 * red("R3")
    h13c = all(m("R3u", r) < m("B0", r) and pc[r] < 0.05 for r in RATES)
    print(f"\np R2u>B0: {pa} ／ B0>R3u: {pc}")
    print(f"150%の減らし幅: R1 {red('R1'):.1%}  R2 {red('R2'):.1%}  R3 {red('R3'):.1%}")
    for k, v in (("H13a", h13a), ("H13b", h13b), ("H13c", h13c)):
        print(k, "当たり" if v else "外れ")
