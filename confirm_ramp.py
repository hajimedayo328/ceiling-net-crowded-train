"""PREREGISTER_ramp.md の H45（だんだん固まる腕）。
実行: python -X utf8 -u confirm_ramp.py [smoke|judge]"""
import json, random, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_lock as cl            # confirm_station も読み込まれ、sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

THETA = 0.3
RAMPS = [(0.0, 0.1), (0.0, 0.3), (0.0, 0.5), (0.0, 1.0), (0.1, 0.3), (0.1, 0.5)]
NEW = [f"G|{dl}|{tau}" for dl, tau in RAMPS]
OLD = ["B0", "HAND", "L|0.3|0.1", "L|0.3|0.3", "L|0.3|0.5", "L|0.3|1.0"]
OUT = "RESULTS_ramp.json"


def job(a: tuple) -> tuple:
    c, r, seed = a
    _, dl, tau = c.split("|")
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, cl.B0)
    d.relax(pos, cl.B0)
    facs = list(cl.B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    nb = len(facs)
    tg.add_arms(pos, need, [], facs, hold)
    lock = {"theta": THETA, "delay": float(dl), "ramp": float(tau), "arm": [h >= nb for h in hold]}
    out = sd.simulate(pos, hold, d.Layout("HAND", facs, cl.B0.panels), rng, near_gaps=GAPS, lock=lock)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    out["n_arm"] = sum(lock["arm"])
    return c, r, seed, out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        old = {(q[0], q[1], q[2]): q[3] for q in json.load(open(cl.OUT, encoding="utf-8"))}
        a = cl.job(("L|0.3|0.3", 1.5, 48000))[3]
        g = job(("G|0.3|0.0", 1.5, 48000))[3]
        ref = old[("L|0.3|0.3", 1.5, 48000)]
        pm = lambda o: round(person_means(o, GAP_MAIN)["press"], 6)
        print("H39 の保存値・今の L・G(τ=0) の押される力:", pm(ref), pm(a), pm(g))
        for c in ("G|0.0|0.3", "G|0.0|1.0"):          # 登録外の種 1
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
    for r in cl.RATES:
        print(f"\n=== {r*100:.0f}% ===  押される力（N）／残る割合 =(B0−G)/(B0−HAND)")
        print("形          " + "  ".join(f"{n:>14s}" for n in cl.EVN) + "         1駅分")
        for c in OLD + NEW:
            cells = [f"{cl.press(res, c, r, e):6.2f} ({cl.keep(res, c, r, e):5.0%})" if c != "B0" else f"{cl.press(res, c, r, e):6.2f}        "
                     for e in [0, 1, 2, None]]
            print(f"{c:11s} " + "  ".join(cells))
    BR = cl.EVN.index("ブレーキ")
    k = lambda c, r: cl.keep(res, c, r, BR)
    h = {"H45a": all(k("G|0.0|0.3", r) >= 0.8 for r in cl.RATES),
         "H45b": all(k("G|0.0|1.0", r) < 0.8 for r in cl.RATES),
         "H45c": all(k("G|0.0|0.5", r) >= k("L|0.3|0.3", r) for r in cl.RATES),
         "H45d": all(k("G|0.1|0.3", r) >= 0.8 for r in cl.RATES)}
    print()
    for key, v in h.items():
        print(key, "当たり" if v else "外れ")
    ok = [tau for dl, tau in RAMPS if dl == 0.0 and all(k(f"G|0.0|{tau}", r) >= 0.8 for r in cl.RATES)]
    lim = max(ok, default=None)
    print("許される固まりかた（δ=0、ブレーキで残る割合 80% 以上）:", lim, "秒 →",
          "ゆっくり固まる部品（粘る液体のダンパー等）でよい" if lim is not None and lim >= 0.5 else
          "速く固まる部品が要る" if lim == 0.3 else "ほぼ一瞬で固まる留め金が要る")


if __name__ == "__main__":
    main()
