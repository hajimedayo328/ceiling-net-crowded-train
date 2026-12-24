"""PREREGISTER_seatless_brake.md の判定スクリプト。実行: python -X utf8 confirm_seatless_brake.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import explore_round6 as x6
from stumble_density import perm_p

SEEDS = range(22000, 22020); RATES = (1.5, 2.0)
CODE = {c[0].split()[0]: k for k, c in enumerate(x6.CONF)}

if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(x6.job, [(k, r, s) for k in range(len(x6.CONF)) for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_seatless_brake.json", "w", encoding="utf-8"))
    g = lambda c, r, key="st_all": [q[3][key] for q in res if q[0] == CODE[c] and q[1] == r]
    m = lambda c, r, key="st_all": statistics.mean(g(c, r, key))
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in CODE:
            print(f"{c:4s} よろけ(全員中) {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld_n'):6.1f}人  3人以上と触れる {m(c, r, 'touch3_n'):6.1f}人  押される上位10% {m(c, r, 'press'):5.0f}N  {x6.CONF[CODE[c]][0]}")
    h12a = m("S1", 2.0, "touch3_n") <= 0.5 * m("B0", 2.0, "touch3_n")
    h12b = all(abs(m("S1", r) - m("B0", r)) <= 0.015 for r in RATES)
    pc = {(a, b, r): perm_p(g(a, r), g(b, r)) for a, b in (("B0", "B0r"), ("L3", "L3r"), ("B0", "L3r")) for r in RATES}
    h12c = all(m(b, r) <= 0.6 * m(a, r) and pc[(a, b, r)] < 0.05 for a, b in (("B0", "B0r"), ("L3", "L3r")) for r in RATES)
    h12d = all(m("L3r", r) <= 0.4 * m("B0", r) and pc[("B0", "L3r", r)] < 0.05 for r in RATES)
    print("\np:", {f"{a}>{b} {r*100:.0f}%": round(v, 4) for (a, b, r), v in pc.items()})
    for k, v in (("H12a", h12a), ("H12b", h12b), ("H12c", h12c), ("H12d", h12d)):
        print(k, "当たり" if v else "外れ")
