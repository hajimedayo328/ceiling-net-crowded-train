"""PREREGISTER_lock.md の H39（揺れを感じてから固まる腕の遅れ）。
実行: python -X utf8 -u confirm_lock.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_bio2 as b2
import confirm_station as st          # 読み込むと sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

B0 = b2.B0
SEEDS = range(48000, 48020); RATES = (1.5, 2.0)
LOCKS = [(0.3, 0.1), (0.3, 0.3), (0.3, 0.5), (0.3, 1.0), (0.7, 0.1), (0.7, 0.3), (0.7, 0.5)]
DESIGNS = ["B0", "HAND"] + [f"L|{t}|{dl}" for t, dl in LOCKS]
EVN = st.EV_NAMES                    # 発車・カーブ・ブレーキ
OUT = "RESULTS_lock.json"


def job(a: tuple) -> tuple:
    c, r, seed = a
    if not c.startswith("L|"):
        return st.job((c, r, seed))
    _, t, dl = c.split("|")
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    nb = len(facs)
    tg.add_arms(pos, need, [], facs, hold)
    lock = {"theta": float(t), "delay": float(dl), "arm": [h >= nb for h in hold]}
    out = sd.simulate(pos, hold, d.Layout("HAND", facs, B0.panels), rng, near_gaps=GAPS, lock=lock)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    out["n_arm"] = sum(lock["arm"])
    return c, r, seed, out


def press(res: list, c: str, r: float, e: int | None) -> float:
    """混雑率 r・形 c の押される力（一人ずつの最大の平均を種で平均）。e=None は1駅分全体。"""
    f = (lambda o: person_means(o, GAP_MAIN)["press"]) if e is None else (lambda o: st.ev_means(o, e)["press"])
    return statistics.mean(f(q[3]) for q in res if q[0] == c and q[1] == r)


def keep(res: list, c: str, r: float, e: int | None) -> float:
    b, h = press(res, "B0", r, e), press(res, "HAND", r, e)
    return (b - press(res, c, r, e)) / (b - h)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":                     # 登録外の種 1・150%
        h = job(("HAND", 1.5, 1))[3]
        z = job(("L|0.0|0.0", 1.5, 1))[3]
        print("腕の人数", z["n_arm"], "HAND と L(0,0) の押される力", round(person_means(h, GAP_MAIN)["press"], 3),
              round(person_means(z, GAP_MAIN)["press"], 3))
        for c in ("B0", "L|0.3|0.3", "L|0.7|0.1"):
            o = job((c, 1.5, 1))[3]
            print(c, [round(st.ev_means(o, e)["press"], 2) for e in range(len(EVN))])
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===  押される力（N、一人ずつの最大の平均）／残る割合 =(B0−L)/(B0−HAND)")
        print("形          " + "  ".join(f"{n:>14s}" for n in EVN) + "         1駅分")
        for c in DESIGNS:
            cells = [f"{press(res, c, r, e):6.2f} ({keep(res, c, r, e):5.0%})" if c != "B0" else f"{press(res, c, r, e):6.2f}        "
                     for e in [0, 1, 2, None]]
            print(f"{c:11s} " + "  ".join(cells))
    BR, CV = EVN.index("ブレーキ"), EVN.index("カーブ")
    h = {"H39a": all(keep(res, "L|0.3|0.1", r, BR) >= 0.8 for r in RATES),
         "H39b": keep(res, "L|0.3|0.5", 2.0, BR) < 0.5,
         "H39c": all(keep(res, "L|0.7|0.1", r, CV) < 0.2 for r in RATES),
         "H39d": all(press(res, "L|0.3|0.3", r, None) <= 1.05 * press(res, "HAND", r, None) for r in RATES)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
    ok = [dl for t, dl in LOCKS if t == 0.3 and all(keep(res, f"L|0.3|{dl}", r, BR) >= 0.8 for r in RATES)]
    lim = max(ok, default=None)
    print("許される遅れ（θ=0.3、ブレーキで残る割合 80% 以上）:", lim, "秒 →",
          "慣性ロック（電気なし）でよい" if lim is not None and lim >= 0.3 else
          "電子センサーが要る" if lim == 0.1 else "ブレーキ指令を受け取る形にする")


if __name__ == "__main__":
    main()
