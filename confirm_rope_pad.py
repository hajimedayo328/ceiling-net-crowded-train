"""PREREGISTER_rope_pad.md の H23。実行: python -X utf8 confirm_rope_pad.py"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round8 as x8
import sim_dir as sd
from stumble_density import perm_p

BASE = dict(d.LIM)
SEEDS = range(33000, 33020); RATES = (1.5, 2.0)
LOADS = {"brake": dict(acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0)),
         "lat": dict(acc_mag=0.9, ramp=1.0, direction=(0.0, 1.0))}
PAD = dict(soft_t=0.08, soft_k=1000.0, pole_soft=True)


def designs():
    ropes = d.strap_rows((x8.A,), 0.3, 0.6, d.CAR_L - 0.6)
    b0 = x8.DES["B0 今の車両"]
    h12 = x8.DES["H12 縦ロープのカーテン（通路の真ん中）"]
    h12r = x8.lay(ropes + d.seat_end_poles())
    return {"B0": (b0, False), "B0p": (b0, True), "H12": (h12, False), "H12r": (h12r, False), "H12p": (h12r, True)}


DES = designs()


def job(a):
    c, ld, r, s = a
    (f, p), pad = DES[c]
    if ld == "lat":
        for k in BASE:
            d.LIM[k] = BASE[k] * 0.7
    out = sd.run(d.Layout(c, f, p), r, s, **(PAD if pad else {}), **LOADS[ld])
    d.LIM.update(BASE)
    return c, ld, r, s, out


if __name__ == "__main__":
    for c, ((f, p), pad) in DES.items():
        L = d.Layout(c, f, p)
        print(c, "つかめる数", sum(x.cap for x in f if x.kind != "lean"), "ポール", len(L.poles()), "クッション" if pad else "")
    with Pool(4) as pool:
        res = pool.map(job, [(c, ld, r, s) for c in DES for ld in LOADS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_rope_pad.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, ld, r, k="stumble": [q[4][k] for q in res if q[0] == c and q[1] == ld and q[2] == r]
    m = lambda c, ld, r, k="stumble": statistics.mean(g(c, ld, r, k))
    rel = lambda c, ld, r, k: m(c, ld, r, k) / m("B0", ld, r, k)
    for ld in LOADS:
        for r in RATES:
            print(f"\n=== {ld} {r*100:.0f}% ===（かっこ内は B0 比）")
            for c in sorted(DES, key=lambda c: m(c, ld, r, "pres_top10")):
                pp = perm_p(g("B0", ld, r, "pres_top10"), g(c, ld, r, "pres_top10")) if c != "B0" else float("nan")
                print(f"{c:5s} 一番痛い {m(c, ld, r, 'pres_top10')/1e3:5.1f}kPa（{rel(c, ld, r, 'pres_top10'):.2f}, p {pp:.4f}）"
                      f"  壁・ポール {rel(c, ld, r, 'pres_struct_top10'):.2f}  人どうし {rel(c, ld, r, 'pres_body_top10'):.2f}"
                      f"  触れる人数 {m(c, ld, r, 'touch_mean'):4.2f}（{rel(c, ld, r, 'touch_mean'):.2f}）"
                      f"  よろけ {m(c, ld, r):5.1%}  押される力 {rel(c, ld, r, 'press_top10'):.2f}  つかまれない {m(c, ld, r, 'unheld'):5.1%}")
    P = lambda c, ld="brake", r=2.0: g(c, ld, r, "pres_top10")
    h = {}
    h["H23a"] = rel("H12", "brake", 1.5, "touch_mean") <= 0.85
    pb = [perm_p(P("B0", "brake", r), P("H12", "brake", r)) for r in RATES]
    h["H23b"] = all(x < 0.05 for x in pb)
    h["H23c"] = rel("B0p", "brake", 2.0, "pres_top10") <= 0.8
    h["H23d"] = m("H12r", "brake", 2.0, "pres_top10") > m("H12", "brake", 2.0, "pres_top10")
    pe = perm_p(P("H12r"), P("H12p"))
    h["H23e"] = pe < 0.05
    pf = perm_p(g("B0", "brake", 2.0), g("H12p", "brake", 2.0))
    h["H23f"] = pf < 0.05
    pg = perm_p(P("B0", "lat"), P("H12p", "lat"))
    h["H23g"] = pg < 0.05
    print(f"\nH23b p(150%,200%)={pb[0]:.4f},{pb[1]:.4f}  H23e p={pe:.4f}  H23f p={pf:.4f}  H23g p={pg:.4f}")
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
