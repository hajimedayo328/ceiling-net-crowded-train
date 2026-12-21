"""PREREGISTER_scifi_shapes.md の判定スクリプト。実行: python -X utf8 confirm_scifi.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import explore_round9 as x9
import explore_round10 as x10
from stumble_density import perm_p

N9 = {k.split()[0]: k for k in x9.DES}
USE9 = ["B0", "H12", "X2", "X3", "X4b", "X7a"]
USE10 = ["S1", "S2", "S4", "S5", "S6"]
SEEDS = range(25000, 25020); RATES = (1.5, 2.0)


def job(a):
    c, r, s = a
    if c in N9:
        return c, r, s, x9.job((N9[c], r, s))[3]
    return c, r, s, x10.run_sf(c, r, s)


if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(job, [(c, r, s) for c in USE9 + USE10 for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_scifi_shapes.json", "w", encoding="utf-8"), ensure_ascii=False)
    ALL = USE9 + USE10
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    name = lambda c: N9.get(c) or x10.MODES[c]
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in sorted(ALL, key=lambda c: m(c, r)):
            print(f"{c:4s} よろけ {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld'):6.1%}  押される上位10% {m(c, r, 'press_top10'):6.0f}N  3人以上と接触 {m(c, r, 'touch3'):6.1%}  {name(c)}")
    pb = lambda c, r: perm_p(g("B0", r), g(c, r))
    b2 = m("B0", 2.0, "press_top10")
    fixed = ["H12", "X2", "X3", "X4b", "X7a", "S2", "S4"]
    h = {}
    h["H15a"] = m("X2", 1.5) == min(m(c, 1.5) for c in fixed) and m("X2", 1.5) < m("H12", 1.5) and m("X2", 1.5) <= 0.02 and all(pb("X2", r) < 0.05 for r in RATES)
    h["H15b"] = all(m(c, 2.0) < m("B0", 2.0) and pb(c, 2.0) < 0.05 and m(c, 2.0, "press_top10") >= 3 * b2 for c in ("X4b", "X7a"))
    red = lambda c, r: m("B0", r) - m(c, r)
    h["H15c"] = abs(m("S2", 1.5) - m("H12", 1.5)) <= 0.015 and red("S2", 2.0) < 0.5 * red("S2", 1.5)
    h["H15d"] = all(m("S1", r) <= 0.015 for r in RATES) and abs(m("S1", 2.0, "press_top10") / b2 - 1) <= 0.15
    h["H15e"] = m("S6", 2.0, "press_top10") <= 0.7 * b2 and m("S6", 2.0) >= m("B0", 2.0) - 0.005
    h["H15f"] = red("S4", 1.5) >= 0.02 and m("S4", 1.5) > m("H12", 1.5)
    h["H15g"] = all(m("S5", r) <= 0.5 * m("B0", r) for r in RATES)
    h["H15h"] = abs(red("X3", 1.5)) < 0.02
    print("\n200%の押される力 B0比: " + "  ".join(f"{c} {m(c, 2.0, 'press_top10') / b2:.2f}" for c in ALL))
    print("p(B0>x): " + "  ".join(f"{c} {pb(c, 1.5):.4f}/{pb(c, 2.0):.4f}" for c in ALL if c != "B0"))
    print("B0からの減らし幅 150%/200%: " + "  ".join(f"{c} {red(c, 1.5):.1%}/{red(c, 2.0):.1%}" for c in ALL))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
