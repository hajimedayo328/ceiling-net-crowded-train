"""PREREGISTER_pressure.md の H22。実行: python -X utf8 confirm_pressure.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round8 as x8
import explore_round9 as x9
import sim_dir as sd
from confirm_soft import hug
from stumble_density import perm_p

SEEDS = range(32000, 32020); RATES = (1.5, 2.0)
SOFT = {"s": dict(soft_t=0.08, soft_k=1000.0), "S": dict(soft_t=0.15, soft_k=3000.0)}
TRIO = ("H4", "X4b", "P1")


def designs():
    D = {}
    get8 = lambda k: x8.DES[k]
    f, p = get8("B0 今の車両")
    D["B0"] = (f, p, None, False)
    D["B0p"] = (f, p, "s", True)          # 座席の端のポールにクッションを巻く（仕切りは無い）
    D["H12"] = (*get8("H12 縦ロープのカーテン（通路の真ん中）"), None, False)
    src = {"H4": get8("H4 通路の真ん中に背もたれ壁"), "X4b": x9.DES["X4b 防波堤（直角の仕切り 0.6mおき）"],
           "P1": hug(False)[:2]}
    for c, (f, p) in src.items():
        D[c if c != "P1" else "P1r"] = (f, p, None, False)
        for lv in SOFT:
            D[c + lv] = (f, p, lv, False)
    return D


DES = designs()


def job(a):
    c, r, s = a
    f, p, lv, pole_soft = DES[c]
    kw = dict(SOFT[lv]) if lv else {}
    if lv and not pole_soft:
        kw["panel_soft"] = [True] * len(p)
    kw["pole_soft"] = pole_soft
    return c, r, s, sd.run(d.Layout(c, f, p), r, s, **kw)


if __name__ == "__main__":
    with Pool(4) as pool:
        res = pool.map(job, [(c, r, s) for c in DES for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_pressure.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    rel = lambda c, r, k: m(c, r, k) / m("B0", r, k)
    for r in RATES:
        print(f"\n=== ブレーキ {r*100:.0f}% ===（圧力は kPa、かっこ内は B0 比）")
        for c in sorted(DES, key=lambda c: m(c, r, "pres_top10")):
            print(f"{c:5s} 一番痛い {m(c, r, 'pres_top10')/1e3:5.1f}（{rel(c, r, 'pres_top10'):.2f}）"
                  f"  人どうし {m(c, r, 'pres_body_top10')/1e3:5.1f}（{rel(c, r, 'pres_body_top10'):.2f}）"
                  f"  壁・仕切り・ポール {m(c, r, 'pres_struct_top10')/1e3:5.1f}（{rel(c, r, 'pres_struct_top10'):.2f}）"
                  f"  よろけ {m(c, r):5.1%}  押される力 {rel(c, r, 'press_top10'):.2f}  手の力 {m(c, r, 'grip_top10'):4.0f}N")
    st = lambda c: m(c, 2.0, "pres_struct_top10")
    tp = lambda c: m(c, 2.0, "pres_top10")
    red = lambda c: m("B0", 2.0) - m(c, 2.0)
    hard = {"H4": "H4", "X4b": "X4b", "P1": "P1r"}
    h = {}
    h["H22a"] = all(st(c + "s") <= 0.8 * st(hard[c]) for c in TRIO)
    h["H22b"] = all(st(c + "S") < st(c + "s") for c in TRIO)
    h["H22c"] = st("B0p") <= 0.8 * st("B0")
    h["H22d"] = all(tp(c + "s") >= 0.9 * tp(hard[c]) for c in TRIO)
    pe = perm_p(g("B0", 2.0, "pres_top10"), g("H12", 2.0, "pres_top10"))
    h["H22e"] = pe < 0.05
    h["H22f"] = all(tp(hard[c]) > tp("B0") for c in TRIO)
    h["H22g"] = all(red(c + "S") >= 0.5 * red(hard[c]) for c in TRIO)
    print("\n200% struct 硬→薄→厚: " + "  ".join(f"{c} {st(hard[c])/1e3:.1f}→{st(c+'s')/1e3:.1f}→{st(c+'S')/1e3:.1f}" for c in TRIO))
    print("200% 一番痛い 硬→薄: " + "  ".join(f"{c} {tp(hard[c])/1e3:.1f}→{tp(c+'s')/1e3:.1f}" for c in TRIO))
    print(f"200% B0p struct {st('B0p')/1e3:.1f} / B0 {st('B0')/1e3:.1f}   H12 一番痛い p={pe:.4f}")
    print("200% よろけ減らし幅 硬→厚: " + "  ".join(f"{c} {red(hard[c]):.1%}→{red(c+'S'):.1%}" for c in TRIO))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
