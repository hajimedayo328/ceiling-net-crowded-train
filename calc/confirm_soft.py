"""PREREGISTER_soft.md の H21。実行: python -X utf8 confirm_soft.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round5 as x5
import explore_round8 as x8
import explore_round9 as x9
import sim_dir as sd
from stumble_density import perm_p

BASE = dict(d.LIM)
SEEDS = range(31000, 31020); RATES = (1.5, 2.0)
LOADS = {"brake": dict(acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0)),
         "lat": dict(acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))}


def hug(soft):
    facs, pan = [], []
    for p in x5.line(16, e.AISLE):
        x, y = p.a
        facs.append(d.Fac("pole", 4, (x, y), None, 0.55, False, "pole"))
        pan += x9.ngon(x, y, 0.15, 8)
    f, p = x8.lay(facs, pan)
    return f + d.lean_facs(), p, soft


def designs():
    D = {}
    get8 = lambda k: x8.DES[k]
    D["B0"] = (*get8("B0 今の車両"), False)
    D["H12"] = (*get8("H12 縦ロープのカーテン（通路の真ん中）"), False)
    for c, (f, p) in (("H4", get8("H4 通路の真ん中に背もたれ壁")), ("H5", get8("H5 魚の骨（斜めの短い仕切り）")),
                      ("X4b", x9.DES["X4b 防波堤（直角の仕切り 0.6mおき）"])):
        D[c] = (f, p, False)
        D[c + "s"] = (f, p, True)
    D["P1r"] = hug(False)
    D["P1s"] = hug(True)
    return D


DES = designs()


def job(a):
    c, ld, r, s = a
    f, p, soft = DES[c]
    if ld == "lat":
        for k in BASE:
            d.LIM[k] = BASE[k] * 0.7
    out = sd.run(d.Layout(c, f, p), r, s, panel_soft=[soft] * len(p) if soft else None, **LOADS[ld])
    d.LIM.update(BASE)
    return c, ld, r, s, out


if __name__ == "__main__":
    with Pool(4) as pool:
        res = pool.map(job, [(c, ld, r, s) for c in DES for ld in LOADS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_soft.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===")
            for c in sorted(DES, key=lambda c: m(c, ld, r)):
                pb = perm_p(g("B0", ld, r), g(c, ld, r)) if c != "B0" else float("nan")
                print(f"{c:4s} よろけ {m(c, ld, r):6.1%}  押される上位10% {m(c, ld, r, 'press_top10'):5.0f}N（B0比 {m(c, ld, r, 'press_top10') / m('B0', ld, r, 'press_top10'):.2f}）"
                      f"  触れている人数 {m(c, ld, r, 'touch_mean'):4.2f}（B0比 {m(c, ld, r, 'touch_mean') / m('B0', ld, r, 'touch_mean'):.2f}）  つかまれない {m(c, ld, r, 'unheld'):6.1%}  p {pb:.4f}")
    red = lambda c: m("B0", "brake", 2.0) - m(c, "brake", 2.0)
    pr = lambda c: m(c, "brake", 2.0, "press_top10") / m("B0", "brake", 2.0, "press_top10")
    tm = lambda c: m(c, "brake", 2.0, "touch_mean") / m("B0", "brake", 2.0, "touch_mean")
    h = {}
    h["H21a"] = all(red(c + "s") >= 0.5 * red(c) for c in ("H4", "X4b", "H5"))
    h["H21b"] = all(pr(c + "s") <= 1.2 for c in ("H4", "X4b", "H5"))
    h["H21c"] = all(tm(c) <= 0.85 for c in ("H4s", "X4bs"))
    h["H21d"] = m("P1s", "brake", 1.5) <= 0.05 and pr("P1s") <= 1.1
    h["H21e"] = m("H4s", "lat", 2.0) < m("H12", "lat", 2.0)
    print("\nブレーキ200% 減らし幅 硬→柔: " + "  ".join(f"{c} {red(c):.1%}→{red(c + 's'):.1%}" for c in ("H4", "X4b", "H5")))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
