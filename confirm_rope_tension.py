"""PREREGISTER_rope_tension.md の H25（床から天井まで張ったロープの林）。実行: python -X utf8 -u confirm_rope_tension.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round8 as x8
import explore_round9 as x9
import sim_dir as sd
from stumble_density import perm_p

BASE = dict(d.LIM)
SEEDS = range(35000, 35020); RATES = (1.5, 2.0)
LOADS = {"brake": dict(acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0)),
         "lat": dict(acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))}
L_ROPE, A_GRIP = 2.3, 1.2          # 床から天井（m）、つかむ高さ（m）。仮置き
K_PER_T = L_ROPE / (A_GRIP * (L_ROPE - A_GRIP))   # 張ったロープの横の硬さ＝張る力×これ（≈1.74 /m）
ROPE = dict(r=0.015, m=1.0, soft_t=0.0, soft_k=0.0)            # 直径3cm、動く部分の質量1kg（仮置き）
SLEEVE = dict(r=0.05, m=1.0, soft_t=0.035, soft_k=1000.0)      # 直径10cmの柔らかい筒をかぶせる
TENS = {"Tfix": None, "T5000": 5000.0, "T1000": 1000.0, "T200": 200.0, "T1000p": 1000.0}   # 張る力（N）


def taut():
    xs = []
    x = 0.6
    while x <= d.CAR_L - 0.6 + 1e-9:
        xs.append((x, x8.A)); x += 0.6
    ropes = [d.Fac("strap", 2, p, None, d.STRAP_REACH, False, "strap") for p in xs]
    return xs, ropes


def designs():
    D = {"B0": (*x8.DES["B0 今の車両"], None), "H12": (*x8.DES["H12 縦ロープのカーテン（通路の真ん中）"], None)}
    xs, ropes = taut()
    for c, T in TENS.items():
        geo = SLEEVE if c.endswith("p") else ROPE
        pan = [s for x, y in xs for s in x9.ngon(x, y, geo["r"], 6)]      # 乗る位置を決めるときだけ使う
        f, p = x8.lay(ropes, pan)
        D[c] = (f, p, (xs, ropes, geo, None if T is None else T * K_PER_T))
    return D


DES = designs()


def job(a):
    c, ld, r, s = a
    f, p, col = DES[c]
    kw = {}
    if col is not None:
        xs, ropes, geo, k = col
        fac_col = {i: ropes.index(x) for i, x in enumerate(f) if any(x is y for y in ropes)}
        kw["columns"] = dict(geo, pos=xs, fac_col=fac_col, k=k, n_static=0)
    if ld == "lat":
        for k_ in BASE:
            d.LIM[k_] = BASE[k_] * 0.7
    out = sd.run(d.Layout(c, f, p), r, s, **kw, **LOADS[ld])
    d.LIM.update(BASE)
    return c, ld, r, s, out


if __name__ == "__main__":
    for c, (f, p, col) in DES.items():
        L = d.Layout(c, f, p)
        print(c, "つかめる数", L.slots(), "ロープ", len(col[0]) if col else 0, "横の硬さ", f"{col[3]:.0f} N/m" if col and col[3] else "-")
    with Pool(4) as pool:
        res = pool.map(job, [(c, ld, r, s) for c in DES for ld in LOADS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_rope_tension.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    rel = lambda c, ld, r, k: m(c, ld, r, k) / m("B0", ld, r, k)
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===（かっこ内は B0 比）")
            for c in sorted(DES, key=lambda c: m(c, ld, r)):
                ps = perm_p(g("B0", ld, r), g(c, ld, r)) if c != "B0" else float("nan")
                print(f"{c:6s} よろけ {m(c, ld, r):5.1%}（p {ps:.4f}）  押される力 {rel(c, ld, r, 'press_top10'):.2f}"
                      f"  一番痛い {rel(c, ld, r, 'pres_top10'):.2f}  触れる人数 {rel(c, ld, r, 'touch_mean'):.2f}"
                      f"  つかまれない {m(c, ld, r, 'unheld'):5.1%}  動いた距離 {m(c, ld, r, 'move_top10')*100:4.1f}cm")
    M = lambda c, k="stumble", ld="brake", r=2.0: m(c, ld, r, k)
    G = lambda c, k="stumble", ld="brake", r=2.0: g(c, ld, r, k)
    p = {"f": perm_p(G("T1000", "pres_top10"), G("T1000p", "pres_top10")),
         "g": perm_p(G("B0", ld="lat"), G("T5000", ld="lat"))}
    h = {}
    h["H25a"] = M("Tfix", r=1.5) <= M("H12", r=1.5) + 0.02
    h["H25b"] = M("Tfix", "pres_top10") > M("H12", "pres_top10")
    h["H25c"] = M("T5000") <= M("T1000") <= M("T200")
    h["H25d"] = M("T5000") <= M("Tfix") + 0.02
    h["H25e"] = M("T200") > M("B0")
    h["H25f"] = p["f"] < 0.05
    h["H25g"] = p["g"] < 0.05
    print("\np: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
