"""PREREGISTER_ai_strap.md の判定スクリプト。実行: python -X utf8 confirm_ai_strap.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import ai_strap as a
from stumble_density import perm_p

SEEDS = range(27000, 27020); RATES = (1.5, 2.0)


def job(x):
    c, r, s = x
    return c, r, s, a.run(c, r, s)


if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(job, [(c, r, s) for c in a.COND for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_ai_strap.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in a.COND:
            print(f"{c:6s} よろけ {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld'):6.1%}  押される上位10% {m(c, r, 'press_top10'):5.0f}N  p(B0>x) {perm_p(g('B0', r), g(c, r)) if c != 'B0' else float('nan'):.4f}")
    red = lambda c, r=2.0: m("B0", r) - m(c, r)
    h = {}
    h["H17a"] = 0.03 <= m("K50", 2.0) <= 0.06
    h["H17b"] = m("K100", 2.0) <= 0.015
    h["H17c"] = m("K25", 1.5) <= 0.015
    h["H17d"] = m("K0", 2.0) > m("K25", 2.0) > m("K50", 2.0) > m("K100", 2.0)
    h["H17e"] = red("L0.25") >= 0.5 * red("Kall")
    h["H17f"] = red("L1.0") <= 0.25 * red("Kall")
    print("\n残る効き目（200%、間に合ったとき＝1）: " + "  ".join(f"{c} {red(c) / red('Kall'):.2f}" for c in ("L0.25", "L0.5", "L1.0")))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
