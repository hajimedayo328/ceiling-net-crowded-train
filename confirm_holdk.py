"""PREREGISTER_holdk.md の H48（HOLD_STIFF を変えても採用案は勝つか）。
実行: python -X utf8 -u confirm_holdk.py [smoke|judge]"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import confirm_station as st
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

HS = (1.2, 2.0)
OUT = "RESULTS_holdk.json"


def job(a: tuple) -> tuple:
    h, c, r, seed = a
    d.HOLD_STIFF = h                  # car_dyn・sim_dir・confirm_bio2・confirm_fire2 は呼ぶたびに d.HOLD_STIFF を読む
    return (h,) + st.job((c, r, seed))


def table(res: list, h: float) -> dict:
    sub = [q[1:] for q in res if q[0] == h]
    out = {}
    for r in st.RATES:
        rt, _ = st.ratios(sub, r)
        out[r] = (rt, win_share(rt, st.KEYS))
    return out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        old = {(q[0], q[1], q[2]): q[3] for q in json.load(open(st.OUT, encoding="utf-8"))}
        pm = lambda o: {k: round(v, 6) for k, v in person_means(o, GAP_MAIN).items()}
        print("H36 の保存値と 1.4（FIRE2L・150%・種 46000）:", pm(old[("FIRE2L", 1.5, 46000)]), pm(job((1.4, "FIRE2L", 1.5, 46000))[4]))
        for h in HS:                                    # 登録外の種 1
            for c in ("B0", "HAND", "LAT"):
                print(h, c, pm(job((h, c, 1.5, 1))[4]))
        return
    old = [(1.4,) + tuple(q) for q in json.load(open(st.OUT, encoding="utf-8"))]
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            new = pool.map(job, [(h, c, r, s) for h in HS for c in st.DESIGNS for r in st.RATES for s in st.SEEDS])
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    res = old + [tuple(q) for q in new]
    tb = {h: table(res, h) for h in (1.2, 1.4, 2.0)}
    for r in st.RATES:
        print(f"\n=== {r*100:.0f}% ===（B0 = 1、1駅分）")
        for h in (1.2, 1.4, 2.0):
            rt, ws = tb[h][r]
            print(f" HOLD_STIFF {h}")
            for c in st.DESIGNS:
                x = rt[c]
                print(f"   {c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  勝ち割合 {ws[c]:5.1%}")
    top = lambda h, r: max(tb[h][r][1], key=tb[h][r][1].get)
    print("\n勝ち割合 1位: " + "  ".join(f"{h}: " + " / ".join(f"{r*100:.0f}% {top(h, r)}" for r in st.RATES) for h in (1.2, 1.4, 2.0)))
    hp = lambda h, r: tb[h][r][0]["HAND"]["press"]
    hy = {"H48a": all(top(h, 2.0) == "FIRE2L" for h in HS),
          "H48b": all(top(h, 1.25) in ("HAND", "LAT") for h in HS),
          "H48c": all(top(h, 1.75) == "FIRE2L" for h in HS),
          "H48d": all(hp(2.0, r) < hp(1.2, r) for r in st.RATES)}
    print()
    for k, v in hy.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
