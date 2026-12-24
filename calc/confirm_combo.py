"""PREREGISTER_combo.md の判定スクリプト。実行: python -X utf8 confirm_combo.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round9 as x9
from stumble_density import perm_p

N9 = {k.split()[0]: k for k in x9.DES}
# 形, ダンパー, エアバッグ
COMBO = {
    "C0": ("B0", False, False, "今の車両"),
    "C1": ("X2", False, False, "うんてい天井だけ"),
    "C2": ("X2", True, False, "うんてい＋ダンパー"),
    "C3": ("X2", False, True, "うんてい＋エアバッグ"),
    "C4": ("X2", True, True, "うんてい＋ダンパー＋エアバッグ"),
    "C5": ("H12", True, True, "縦ロープ＋ダンパー＋エアバッグ"),
    "C6": ("B0", True, True, "今の車両＋ダンパー＋エアバッグ"),
}
SEEDS = range(26000, 26020); RATES = (1.5, 2.0)


def job(a):
    c, r, s = a
    shape, damp, bag = COMBO[c][:3]
    f, p = x9.DES[N9[shape]]
    d.K_C = 1.0e4 if bag else 2.0e4      # simulate の中だけで効く（乗り込み・重なり解消は K_C を使わない）
    out = d.run(d.Layout(shape, f, p), r, s, d.A_BRAKE, 2.0 if damp else d.RAMP)
    d.K_C = 2.0e4
    return c, r, s, out


if __name__ == "__main__":
    with Pool(8) as pool:
        res = pool.map(job, [(c, r, s) for c in COMBO for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_combo.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    b2 = m("C0", 2.0, "press_top10")
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for c in sorted(COMBO, key=lambda c: m(c, r)):
            print(f"{c} よろけ {m(c, r):6.1%}  つかまれない {m(c, r, 'unheld'):6.1%}  押される上位10% {m(c, r, 'press_top10'):5.0f}N"
                  f"（今の車両比 {m(c, r, 'press_top10') / m('C0', r, 'press_top10'):.2f}）  3人以上と接触 {m(c, r, 'touch3'):6.1%}  {COMBO[c][3]}")
    h = {}
    h["H16a"] = m("C4", 2.0) <= 0.6 * m("C1", 2.0) and m("C4", 1.5) <= 0.010
    h["H16b"] = m("C4", 2.0, "press_top10") <= 0.5 * b2
    h["H16c"] = all(abs(m("C4", r) - m("C2", r)) <= 0.01 for r in RATES)
    p45 = perm_p(g("C5", 1.5), g("C4", 1.5))
    h["H16d"] = m("C4", 1.5) < m("C5", 1.5) and p45 < 0.05
    h["H16e"] = all(m("C6", r) <= 0.5 * m("C0", r) for r in RATES) and m("C6", 2.0, "press_top10") <= 0.65 * b2
    print(f"\np(C5>C4, 150%) = {p45:.4f}")
    print("p(今の車両>x): " + "  ".join(f"{c} {perm_p(g('C0', 1.5), g(c, 1.5)):.4f}/{perm_p(g('C0', 2.0), g(c, 2.0)):.4f}" for c in COMBO if c != "C0"))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
