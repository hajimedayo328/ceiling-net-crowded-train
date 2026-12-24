"""PREREGISTER_stiff.md の H47（腕は硬いほど良いのか）。
実行: python -X utf8 -u confirm_stiff.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_lock as cl            # confirm_station も読み込まれ、sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

SS = (1.2, 2.0, 3.0, 5.0, 10.0)
NEW = [f"S|{s}" for s in SS] + ["U|2.0", "U|5.0"]   # U：つり革・ポールの人も含め、つかまる人全員を S 倍（追記で足した）
OLD = ["B0", "HAND"]
OUT = "RESULTS_stiff.json"


def job(a: tuple) -> tuple:
    c, r, seed = a
    s = float(c.split("|")[1])
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, cl.B0)
    d.relax(pos, cl.B0)
    facs = list(cl.B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    nb = len(facs)
    tg.add_arms(pos, need, [], facs, hold)
    mult = [s if (h >= nb or (c.startswith("U|") and h >= 0)) else None for h in hold]
    out = sd.simulate(pos, hold, d.Layout("HAND", facs, cl.B0.panels), rng, near_gaps=GAPS, stiff_mult=mult)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    out["n_arm"] = sum(1 for m in mult if m is not None)
    return c, r, seed, out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        old = {(q[0], q[1], q[2]): q[3] for q in json.load(open(cl.OUT, encoding="utf-8"))}
        pm = lambda o: round(person_means(o, GAP_MAIN)["press"], 6)
        print("HAND の保存値・S=1.4（150%・種 48000）:", pm(old[("HAND", 1.5, 48000)]), pm(job(("S|1.4", 1.5, 48000))[3]))
        print("B0 の保存値・S=1.0:", pm(old[("B0", 1.5, 48000)]), pm(job(("S|1.0", 1.5, 48000))[3]))
        for c in ("S|2.0", "S|10.0"):                  # 登録外の種 1
            o = job((c, 1.5, 1))[3]
            print(c, [round(cl.st.ev_means(o, e)["press"], 2) for e in range(len(cl.EVN))])
        return
    old = [q for q in json.load(open(cl.OUT, encoding="utf-8")) if q[0] in OLD]
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            new = pool.map(job, [(c, r, s) for c in NEW for r in cl.RATES for s in cl.SEEDS])
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    res = old + new
    order = ["B0", "S|1.2", "HAND", "S|2.0", "S|3.0", "S|5.0", "S|10.0", "U|2.0", "U|5.0"]
    for r in cl.RATES:
        print(f"\n=== {r*100:.0f}% ===  押される力（N）／残る割合 =(B0−形)/(B0−HAND)   HAND は S=1.4")
        print("形          " + "  ".join(f"{n:>14s}" for n in cl.EVN) + "         1駅分")
        for c in order:
            cells = [f"{cl.press(res, c, r, e):6.2f} ({cl.keep(res, c, r, e):5.0%})" if c != "B0" else f"{cl.press(res, c, r, e):6.2f}        "
                     for e in [0, 1, 2, None]]
            print(f"{c:11s} " + "  ".join(cells))
    P = lambda c, r: cl.press(res, c, r, None)
    h = {"H47a": all(cl.keep(res, "S|1.2", r, None) <= 0.70 for r in cl.RATES),
         "H47b": all(P("S|2.0", r) <= P("HAND", r) for r in cl.RATES),
         "H47c": P("S|5.0", 2.0) > P("S|2.0", 2.0),
         "H47d": all(P("S|5.0", r) < P("B0", r) for r in cl.RATES),
         "H47e（追記）": all(P("U|2.0", r) <= P("HAND", r) for r in cl.RATES)}
    print()
    for key, v in h.items():
        print(key, "当たり" if v else "外れ")
    sval = {"S|1.2": 1.2, "HAND": 1.4} | {f"S|{s}": s for s in SS}
    best = {r: sval[min(sval, key=lambda c: P(c, r))] for r in cl.RATES}
    print("1駅分で一番良い S:", {f"{r*100:.0f}%": s for r, s in best.items()}, "→",
          "しならないでよい" if all(s >= 2.0 for s in best.values()) else
          "少ししなる方が良い（しならないを外す）" if any(s < 1.4 for s in best.values()) else
          "今のつり革程度が良い（これ以上硬くしても得はない）")


if __name__ == "__main__":
    main()
