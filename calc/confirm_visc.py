"""PREREGISTER_visc.md の H46（速さで粘る腕）。
実行: python -X utf8 -u confirm_visc.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_lock as cl            # confirm_station も読み込まれ、sd.simulate に1駅分の揺れが付く
import confirm_ramp as cr
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

THETA = 0.3
NEW = ["V|300", "V|1000", "V|3000", "V|10000", "VL|1000|0.3", "VL|1000|0.5"]
OLD = ["B0", "HAND", "L|0.3|0.3", "L|0.3|0.5"]
OLD_RAMP = ["G|0.0|0.5"]
OUT = "RESULTS_visc.json"


def job(a: tuple) -> tuple:
    c, r, seed = a
    parts = c.split("|")
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, cl.B0)
    d.relax(pos, cl.B0)
    facs = list(cl.B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    nb = len(facs)
    tg.add_arms(pos, need, [], facs, hold)
    arm = [h >= nb for h in hold]
    visc = {"c": float(parts[1]), "arm": arm}
    lock = {"theta": THETA, "delay": float(parts[2]), "arm": arm} if parts[0] == "VL" else None
    out = sd.simulate(pos, hold, d.Layout("HAND", facs, cl.B0.panels), rng, near_gaps=GAPS, lock=lock, visc=visc)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    out["n_arm"] = sum(arm)
    return c, r, seed, out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        old = {(q[0], q[1], q[2]): q[3] for q in json.load(open(cl.OUT, encoding="utf-8"))}
        pm = lambda o: round(person_means(o, GAP_MAIN)["press"], 6)
        print("H39 の保存値と今の L(0.3,0.3)（150%・種 48000）:", pm(old[("L|0.3|0.3", 1.5, 48000)]),
              pm(cl.job(("L|0.3|0.3", 1.5, 48000))[3]))
        print("VL(c=0, 0.3) が L(0.3,0.3) と同じか:", pm(job(("VL|0|0.3", 1.5, 48000))[3]))
        for c in ("V|1000", "V|10000", "VL|1000|0.3"):       # 登録外の種 1
            o = job((c, 1.5, 1))[3]
            print(c, [round(cl.st.ev_means(o, e)["press"], 2) for e in range(len(cl.EVN))], "grip_top10", round(o["grip_top10"], 1))
        return
    old = [q for q in json.load(open(cl.OUT, encoding="utf-8")) if q[0] in OLD]
    old += [q for q in json.load(open(cr.OUT, encoding="utf-8")) if q[0] in OLD_RAMP]
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            new = pool.map(job, [(c, r, s) for c in NEW for r in cl.RATES for s in cl.SEEDS])
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    res = old + new
    grip = lambda c, r: statistics.mean(q[3]["grip_top10"] for q in res if q[0] == c and q[1] == r)
    for r in cl.RATES:
        print(f"\n=== {r*100:.0f}% ===  押される力（N）／残る割合 =(B0−形)/(B0−HAND)    支えた力の上位10%（N、足＋腕）")
        print("形            " + "  ".join(f"{n:>14s}" for n in cl.EVN) + "         1駅分")
        for c in OLD + OLD_RAMP + NEW:
            cells = [f"{cl.press(res, c, r, e):6.2f} ({cl.keep(res, c, r, e):5.0%})" if c != "B0" else f"{cl.press(res, c, r, e):6.2f}        "
                     for e in [0, 1, 2, None]]
            print(f"{c:13s} " + "  ".join(cells) + f"   {grip(c, r):7.1f}")
    DEP, BR = cl.EVN.index("発車"), cl.EVN.index("ブレーキ")
    k = lambda c, r, e=BR: cl.keep(res, c, r, e)
    h = {"H46a": all(k("V|1000", r) < 0.8 for r in cl.RATES),
         "H46b": all(k("V|1000", r, DEP) >= k("G|0.0|0.5", r, DEP) for r in cl.RATES),
         "H46c": all(k("VL|1000|0.3", r) >= k("L|0.3|0.3", r) + 0.10 for r in cl.RATES),
         "H46d": all(k("V|10000", r) >= 0.8 for r in cl.RATES)}
    print()
    for key, v in h.items():
        print(key, "当たり" if v else "外れ")
    ok = lambda c: all(k(c, r) >= 0.8 and k(c, r, None) >= 0.8 for r in cl.RATES)
    vl = [c for c in NEW if c.startswith("VL") and ok(c)]
    v = [c for c in NEW if c.startswith("V|") and ok(c)]
    print("通る形:", vl + v, "→",
          "電気なし（粘り＋慣性ロック）で③が作れる" if vl else
          f"粘りだけでよい（{v[0]}）" if v else "揺れを感じる仕組みが要る（H45 どおり）")


if __name__ == "__main__":
    main()
