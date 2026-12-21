"""PREREGISTER_weird_shapes.md の判定スクリプト。実行: python -X utf8 confirm_weird.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import explore_round8b  # noqa: F401  （H6g を x8.DES に足す）
import explore_round8 as x8
from stumble_density import perm_p

NAMES = {k.split()[0]: k for k in x8.DES}
USE = ["B0", "L3", "H1", "H2", "H3", "H4", "H5", "H7", "H10", "H12", "H6g"]
SEEDS = range(24000, 24020); RATES = (1.5, 2.0)

if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(x8.job, [(NAMES[c], r, s) for c in USE for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_weird_shapes.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == NAMES[c] and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in sorted(USE, key=lambda c: m(c, r)):
            print(f"{c:4s} よろけ {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld'):6.1%}  押される上位10% {m(c, r, 'press_top10'):5.0f}N  3人以上と接触 {m(c, r, 'touch3'):6.1%}  {NAMES[c]}")
    b = m("B0", 2.0, "press_top10")
    h14a = all(m(c, 2.0, "press_top10") >= 1.3 * b for c in ("H1", "H3", "H4", "H5"))
    pb = {c: perm_p(g("B0", 2.0), g(c, 2.0)) for c in ("H12", "H2", "L3")}
    h14b = all(m(c, 2.0, "press_top10") <= b and m(c, 2.0) < m("B0", 2.0) and pb[c] < 0.05 for c in pb)
    h14c = abs(m("H6g", 1.5) - m("H12", 1.5)) <= 0.015
    red = lambda c: m("B0", 1.5) - m(c, 1.5)
    h14d = all(red(c) < 0.5 * red("L3") for c in ("H5", "H7", "H10"))
    print(f"\n200%の押される力 B0比: " + "  ".join(f"{c} {m(c, 2.0, 'press_top10') / b:.2f}" for c in USE))
    print(f"p(B0>x, 200%): {pb}")
    print(f"150%の減らし幅: " + "  ".join(f"{c} {red(c):.1%}" for c in USE))
    for k, v in (("H14a", h14a), ("H14b", h14b), ("H14c", h14c), ("H14d", h14d)):
        print(k, "当たり" if v else "外れ")
