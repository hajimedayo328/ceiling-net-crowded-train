"""PREREGISTER_holdk2.md の H49（HOLD_STIFF 2.5・3.0）。
実行: python -X utf8 -u confirm_holdk2.py [smoke|judge]"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import confirm_station as st
from confirm_holdk import job, table, OUT as OUT_H48
from confirm_fatigue3 import person_means, GAP_MAIN

HS = (2.5, 3.0)
ALL = (1.2, 1.4, 2.0, 2.5, 3.0)
OUT = "RESULTS_holdk2.json"


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        h48 = {(q[0], q[1], q[2], q[3]): q[4] for q in json.load(open(OUT_H48, encoding="utf-8"))}
        pm = lambda o: {k: round(v, 6) for k, v in person_means(o, GAP_MAIN).items()}
        print("H48 の保存値と 2.0（HAND・175%・種 46000）:", pm(h48[(2.0, "HAND", 1.75, 46000)]), pm(job((2.0, "HAND", 1.75, 46000))[4]))
        for h in HS:                                    # 登録外の種 1
            for c in ("B0", "HAND", "LAT", "FIRE2L"):
                print(h, c, pm(job((h, c, 1.75, 1))[4]))
        return
    old = [(1.4,) + tuple(q) for q in json.load(open(st.OUT, encoding="utf-8"))]
    old += [tuple(q) for q in json.load(open(OUT_H48, encoding="utf-8"))]
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            new = pool.map(job, [(h, c, r, s) for h in HS for c in st.DESIGNS for r in st.RATES for s in st.SEEDS])
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    res = old + [tuple(q) for q in new]
    tb = {h: table(res, h) for h in ALL}
    for r in st.RATES:
        print(f"\n=== {r*100:.0f}% ===（B0 = 1、1駅分）")
        for h in ALL:
            rt, ws = tb[h][r]
            print(f" HOLD_STIFF {h}")
            for c in st.DESIGNS:
                x = rt[c]
                print(f"   {c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  勝ち割合 {ws[c]:5.1%}")
    top = lambda h, r: max(tb[h][r][1], key=tb[h][r][1].get)
    print("\n勝ち割合 1位:")
    for h in ALL:
        print(f" {h}: " + " / ".join(f"{r*100:.0f}% {top(h, r)}" for r in st.RATES))
    hp = lambda h, r: tb[h][r][0]["HAND"]["press"]
    hy = {"H49a": all(top(h, 2.0) == "FIRE2L" for h in HS),
          "H49b": all(top(h, 1.25) in ("HAND", "LAT") for h in HS),
          "H49c": top(3.0, 1.75) == "LAT",
          "H49d": all(top(h, 1.5) == "LAT" for h in HS),
          "H49e": all(hp(2.0, r) > hp(2.5, r) > hp(3.0, r) for r in st.RATES)}
    print()
    for k, v in hy.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
