"""PREREGISTER_seaweed.md の H24（A 消える縦手すり・B 海藻の柱）。実行: python -X utf8 confirm_seaweed.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round5 as x5
import explore_round8 as x8
import explore_round9 as x9
import sim_dir as sd
from stumble_density import perm_p

BASE = dict(d.LIM)
SEEDS = range(34000, 34020); RATES = (1.5, 2.0)
LOADS = {"brake": dict(acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0)),
         "lat": dict(acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))}
COL = dict(r=0.10, m=5.0, soft_t=0.05, soft_k=1000.0)     # 海藻の柱：太さ20cm、表面5cmが柔らかい、5kg（仮置き）
COL_K = {"Bfix": None, "B3000": 3000.0, "B300": 300.0}    # 天井へのばね（N/m）。None は動かない


def seaweed():
    xs = [f.a for f in x5.line(16, x8.A)]
    cols = [d.Fac("pole", 4, (x, y), None, 0.50, False, "pole") for x, y in xs]
    pan = [s for x, y in xs for s in x9.ngon(x, y, COL["r"], 8)]      # 乗る位置を決めるときだけ使う柱の形
    f, p = x8.lay(cols, pan)
    return f, p, xs, cols


def designs():
    D = {"B0": x8.DES["B0 今の車両"], "H12": x8.DES["H12 縦ロープのカーテン（通路の真ん中）"],
         "A1": x8.lay([])}                                     # 縦手すりを抜き、つり革176を座席前2列に
    sw = seaweed()
    for c in COL_K:
        D[c] = sw
    return D


DES = designs()


def job(a):
    c, ld, r, s = a
    v = DES[c]
    f, p = v[0], v[1]
    kw = {}
    if c in COL_K:
        xs, cols = v[2], v[3]
        fac_col = {k: cols.index(x) for k, x in enumerate(f) if any(x is y for y in cols)}
        kw["columns"] = dict(COL, pos=xs, fac_col=fac_col, k=COL_K[c], n_static=0)
    if ld == "lat":
        for k in BASE:
            d.LIM[k] = BASE[k] * 0.7
    out = sd.run(d.Layout(c, f, p), r, s, **kw, **LOADS[ld])
    d.LIM.update(BASE)
    return c, ld, r, s, out


KEYS = ("stumble", "press_top10", "pres_top10", "touch_mean", "unheld", "move_top10")

if __name__ == "__main__":
    for c in DES:
        L = d.Layout(c, DES[c][0], DES[c][1])
        print(c, "つかめる数", L.slots(), "床のポール", len(L.poles()))
    with Pool(4) as pool:
        res = pool.map(job, [(c, ld, r, s) for c in DES for ld in LOADS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_seaweed.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    rel = lambda c, ld, r, k: m(c, ld, r, k) / m("B0", ld, r, k)
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===（かっこ内は B0 比）")
            for c in sorted(DES, key=lambda c: m(c, ld, r)):
                ps = perm_p(g("B0", ld, r), g(c, ld, r)) if c != "B0" else float("nan")
                print(f"{c:5s} よろけ {m(c, ld, r):5.1%}（p {ps:.4f}）  押される力 {rel(c, ld, r, 'press_top10'):.2f}"
                      f"  一番痛い {rel(c, ld, r, 'pres_top10'):.2f}  触れる人数 {rel(c, ld, r, 'touch_mean'):.2f}"
                      f"  つかまれない {m(c, ld, r, 'unheld'):5.1%}  動いた距離 {m(c, ld, r, 'move_top10')*100:4.1f}cm")
    G = lambda c, k="stumble", ld="brake", r=2.0: g(c, ld, r, k)
    M = lambda c, k="stumble", ld="brake", r=2.0: m(c, ld, r, k)
    p = {}
    p["a"] = perm_p(G("B0", "pres_top10"), G("A1", "pres_top10"))
    p["b"] = perm_p(G("B0", r=1.5), G("A1", r=1.5))
    p["c"] = perm_p(G("A1", r=1.5), G("H12", r=1.5))
    p["d"] = perm_p(G("Bfix", "press_top10"), G("B3000", "press_top10"))
    p["g"] = perm_p(G("B0", "pres_top10"), G("B3000", "pres_top10"))
    p["h"] = perm_p(G("B0", ld="lat"), G("B3000", ld="lat"))
    h = {}
    h["H24a"] = M("A1", "pres_top10") <= 0.8 * M("B0", "pres_top10") and p["a"] < 0.05
    h["H24b"] = p["b"] < 0.05 and m("A1", "brake", 1.5, "unheld") < m("B0", "brake", 1.5, "unheld")
    h["H24c"] = p["c"] < 0.05
    h["H24d"] = p["d"] < 0.05
    h["H24e"] = M("B3000") <= M("Bfix") + 0.02
    h["H24f"] = M("B300") > M("B3000") and M("B300", "move_top10") > M("B3000", "move_top10")
    h["H24g"] = p["g"] < 0.05
    h["H24h"] = p["h"] < 0.05
    print("\np: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
