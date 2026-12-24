"""PREREGISTER_doortip.md の H65。実行: python -X utf8 -u confirm_doortip.py"""
import sys, json, random, statistics as St
from collections import Counter
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_hang as G, confirm_height as H, diag_tube_count as T, net_shape as NS, confirm_tip as T62, diag_door as D
from confirm_fatigue3 import GAPS
from confirm_grip import ci
BASE = list(NS.TIPS); W = d.CAR_W; DOOR = [(c, y) for c in d.DOORS for y in (.30, W-.30)]
VAR = {"NET": BASE, "D1W": BASE+DOOR}; K = 64/.001219; K4 = K/4   # K4：D1W_SOFT のドアの先の固さ（H65 では K/4）
SEEDS, RS = range(84000, 84012), (1.5, 1.75); DSEEDS = range(85000, 85020)
def force(a):
    c, r, s = a; sys.setrecursionlimit(20000)
    if c == "NOW": return T62.job(["NOW", r, s])
    tipsxy = VAR["D1W" if c == "D1W_SOFT" else c]; n = len(tipsxy); kk = [K4 if (c == "D1W_SOFT" and k >= len(BASE)) else K for k in range(n)]
    pos = H.board(r, s); tall = H.people(len(pos), s, .5)
    tips = [replace(T.S0, a=p, cap=3) for p in tipsxy]; facs = tips+T.POLE; hold = T62.match(pos, tall, facs, [155.]*n+[None]*len(T.POLE))
    net = [0 <= k < n for k in hold]; cnt = Counter(k for k, q in zip(hold, net) if q)
    law = lambda k: ((1/(1/G.KARM+cnt[k]/kk[k]), G.INF, 1.0),)*2
    o = sd.simulate(pos, hold, d.Layout("N155", facs, tf.B0.panels), random.Random(s+500000), near_gaps=GAPS, stiff_mult=[None if k < 0 else 1.0 if q else H.BARK for k, q in zip(hold, net)], hang=[law(k) if q else None for k, q in zip(hold, net)])
    return T62.out(o["pp"]["press"], hold, tall)
def door(a):
    c, r, f, s, l = a
    if c == "NONE": return D.run(False, r, f, s, 0.)
    NS.TIPS = VAR[c]; D.TIPS = np.array([t for t in VAR[c] if D.X0-.3 <= t[0] <= D.X1+.3]); D.FIELDS.clear(); return D.run(True, r, f, s, l)
if __name__ == "__main__":
    T62.K = K; chk = force(("NET", 1.5, 80000)); PH = json.load(open("EXPLORE_plainhold.json"))
    print("回す前の確かめ：今の網・種80000 が探索と同じ", abs(chk["top"]-PH["網（今の形）_1.5_80000"]["top"]) < 1e-9, flush=True)
    fj = [(c, r, s) for c in ("NOW", "NET", "D1W", "D1W_SOFT") for r in RS for s in SEEDS]
    rates, fracs, leans = (1.5, 1.75, 2.0), (.2, .4), (0., .06)
    dj = [("NONE", r, f, s, 0.) for r in rates for f in fracs for s in DSEEDS]+[(c, r, f, s, l) for c in ("NET", "D1W") for l in leans for r in rates for f in fracs for s in DSEEDS]
    with Pool(4) as p: RF = p.map(force, fj); RD = p.map(door, dj)
    F = dict(zip(fj, RF)); DD = dict(zip(dj, RD))
    json.dump({"force": {"_".join(map(str, k)): v for k, v in F.items()}, "door": {"_".join(map(str, k)): v for k, v in DD.items()}}, open("RESULTS_doortip.json", "w"))
    out = {}
    print("押される力（今のつり革との差、12回の平均と95%の幅）")
    for r in RS:
        now = lambda k: St.mean(F["NOW", r, s][k] for s in SEEDS)
        print(f" {round(r*d.CAP)}人：今のつり革 平均{now('press'):.1f}N・上位1割{now('top'):.1f}N・つかまれない{St.mean(F['NOW', r, s]['unheld'] for s in SEEDS):.1f}%")
        for c in ("NET", "D1W", "D1W_SOFT"):
            row = []
            for k in ("press", "top"):
                a_ = [100*x/now(k) for x in ci([F[c, r, s][k]-F["NOW", r, s][k] for s in SEEDS])]; row.append(f"{'平均' if k == 'press' else '上位1割'} {a_[0]:+.1f}%（{a_[1]:+.1f}〜{a_[2]:+.1f}）")
                if c != "NET":
                    b_ = [100*x/now(k) for x in ci([F[c, r, s][k]-F["NET", r, s][k] for s in SEEDS])]; out[c, r, k] = b_; row[-1] += f" 網との差 {b_[0]:+.1f}%（{b_[1]:+.1f}〜{b_[2]:+.1f}）"
            out[c, r, "unheld"] = St.mean(F[c, r, s]["unheld"] for s in SEEDS)
            print(f"  {c}：" + " ｜ ".join(row) + f" ｜ つかまれない {out[c, r, 'unheld']:.1f}%", flush=True)
    print("\n乗り降り（ドア1か所・20回）：時間の真ん中の値 秒 ／ 150秒で終わらない回。並び：今のつり革・今の網・D1W")
    stuck = {"NET": 0, "D1W": 0}; t200 = {}
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [[DD["NONE", r, f, s, 0.] for s in DSEEDS]]+[[DD[c, r, f, s, l] for s in DSEEDS] for c in ("NET", "D1W")]
                for c, Y in zip(("NET", "D1W"), L[1:]): stuck[c] += sum(x["stuck"] for x in Y)
                med = [St.median(x["tot"] for x in Y) for Y in L]
                if l == 0. and r == 2.0 and f == .4: t200 = {"NET": med[1], "D1W": med[2]}
                print(f"  {r*100:.0f}%・降りる{f*100:.0f}% ／ " + "・".join(f"{m:.1f}" for m in med) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L), flush=True)
    print("終わらない回（240回中）", stuck, " 200%・40%・頭ずらし0 の真ん中の値", t200)
    J = {"Z1": out["D1W", 1.5, "press"][2] < 0 and out["D1W", 1.5, "press"][0] <= -3, "Z2": out["D1W", 1.5, "top"][2] < 0,
         "Z3": out["D1W", 1.75, "press"][2] < 0 and out["D1W", 1.75, "top"][2] < 0,
         "Z4": all(out["D1W", r, "unheld"] < out["NET", r, "unheld"] for r in RS), "Z5": out["D1W_SOFT", 1.5, "top"][2] < 0,
         "Z6": stuck["D1W"]-stuck["NET"] <= 10, "Z7": t200["D1W"]-t200["NET"] < 5}
    print("\n判定", {k: "当たり" if v else "外れ" for k, v in J.items()}, f"{sum(J.values())}勝{len(J)-sum(J.values())}敗")
