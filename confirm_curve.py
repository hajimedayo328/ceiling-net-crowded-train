"""PREREGISTER_retract_curve.md の H19。実行: python -X utf8 confirm_curve.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round8 as x8
import explore_round9 as x9
import sim_dir as sd
from stumble_density import perm_p

N8 = {k.split()[0]: k for k in x8.DES}
SHAPES = ["B0", "H12", "X2", "L3", "H4", "H5", "H2", "H3"]
LOADS = {"brake": (d.A_BRAKE, d.RAMP, (1.0, 0.0)), "lat0.5": (0.5, 1.0, (0.0, 1.0)), "lat0.9": (0.9, 1.0, (0.0, 1.0))}
SEEDS = range(29000, 29020); RATES = (1.5, 2.0)


def layout(c):
    f, p = x9.DES["X2 天井一面のうんてい（つり革・ポール無し）"] if c == "X2" else x8.DES[N8[c]]
    return d.Layout(c, f, p)


def job(a):
    c, ld, r, s = a
    mag, ramp, dr = LOADS[ld]
    return c, ld, r, s, sd.run(layout(c), r, s, acc_mag=mag, ramp=ramp, direction=dr)


def spearman(a, b):
    ra = {k: i for i, k in enumerate(sorted(a, key=a.get))}
    rb = {k: i for i, k in enumerate(sorted(b, key=b.get))}
    n = len(a)
    return 1 - 6 * sum((ra[k] - rb[k]) ** 2 for k in a) / (n * (n * n - 1))


if __name__ == "__main__":
    if "--from-json" in sys.argv:          # 2026-12-11 追記：表示の0割りで止まったため、保存済みの結果から判定し直す（判定の中身は同じ）
        res = json.load(open("RESULTS_curve.json", encoding="utf-8"))
    else:
        with Pool(4) as p:
            res = p.map(job, [(c, ld, r, s) for c in SHAPES for ld in LOADS for r in RATES for s in SEEDS])
        json.dump(res, open("RESULTS_curve.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===")
            for c in sorted(SHAPES, key=lambda c: m(c, ld, r)):
                print(f"{c:4s} よろけ {m(c, ld, r):6.1%}  つかまれない {m(c, ld, r, 'unheld'):6.1%}  押される上位10% {m(c, ld, r, 'press_top10'):5.0f}N"
                      f"（B0比 {m(c, ld, r, 'press_top10') / m('B0', ld, r, 'press_top10'):.2f}）  {N8.get(c, c)}")
    rel = lambda c, ld, r: (m("B0", ld, r) - m(c, ld, r)) / m("B0", ld, r) if m("B0", ld, r) > 0 else float("nan")   # 0割りの直し
    h = {}
    h["H19a"] = all(rel(c, "lat0.9", 1.5) >= 0.5 for c in ("H12", "X2"))
    h["H19b"] = m("H4", "lat0.9", 2.0) == min(m(c, "lat0.9", 2.0) for c in SHAPES)
    h["H19c"] = all(rel(c, "lat0.9", 2.0) > rel(c, "brake", 2.0) for c in ("H5", "H2"))
    rho = spearman({c: m(c, "brake", 2.0) for c in SHAPES}, {c: m(c, "lat0.9", 2.0) for c in SHAPES})
    h["H19d"] = rho >= 0.5
    print("\nB0からの減り方（割合）brake / lat0.5 / lat0.9:")
    for r in RATES:
        print(f"  {r*100:.0f}%: " + "  ".join(f"{c} {rel(c, 'brake', r):.0%}/{rel(c, 'lat0.5', r):.0%}/{rel(c, 'lat0.9', r):.0%}" for c in SHAPES if c != "B0"))
    print(f"順位相関（200%、brake対lat0.9）= {rho:.2f}")
    print("p(B0>x, lat0.9): " + "  ".join(f"{c} {perm_p(g('B0', 'lat0.9', 1.5), g(c, 'lat0.9', 1.5)):.4f}/{perm_p(g('B0', 'lat0.9', 2.0), g(c, 'lat0.9', 2.0)):.4f}" for c in SHAPES if c != "B0"))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
