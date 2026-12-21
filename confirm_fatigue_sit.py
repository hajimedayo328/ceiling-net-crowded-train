"""PREREGISTER_fatigue_sit.md の H32（浅く腰掛けるタコの足）。
実行: python -X utf8 -u confirm_fatigue_sit.py [smoke|judge]"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import confirm_tako_feet as tf
from confirm_fatigue3 import person_means, win_share, GAPS, GAP_MAIN

# 足の出る長さだけ変えた形を足す（モジュールの先頭なので、Pool の子プロセスでも同じく足される）
tf.DESIGNS["MIXEDFs"] = (0.15, True, True)
tf.DESIGNS["MIXEDL"] = (0.08, True, True)

SEEDS = range(42000, 42020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "MIXEDF", "MIXEDFs", "MIXEDL")
KEYS = ("near", "press", "brace", "stand")
OUT = "RESULTS_fatigue_sit.json"


def ratios(res: list, r: float, gap: str = GAP_MAIN) -> dict:
    pick = lambda c: [person_means(q[3], gap) for q in res if q[0] == c and q[1] == r]
    mean = {c: {k: statistics.mean(m[k] for m in pick(c)) for k in KEYS} for c in DESIGNS}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in DESIGNS}


def sit_rate(res: list, c: str, r: float) -> float:
    return statistics.mean(q[3]["sit_rate"] for q in res if q[0] == c and q[1] == r)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":                              # 事前登録に無い seed 1 で動くかだけ見る
        for c in ("MIXEDFs", "MIXEDL"):
            o = tf.job((c, 1.5, 1, GAPS))[3]
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()}, "sit_rate", round(o["sit_rate"], 2))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(tf.job, [(c, r, s, GAPS) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    rt, s3, s4 = {}, {}, {}
    for r in RATES:
        rt[r] = ratios(res, r)
        s3[r] = win_share(rt[r], KEYS[:3]); s4[r] = win_share(rt[r], KEYS)
        print(f"\n=== {r*100:.0f}% ===（B0 = 1）")
        for c in DESIGNS:
            x = rt[r][c]
            print(f"{c:7s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  立ちっぱなし {x['stand']:.3f}"
                  f"  腰掛け {sit_rate(res, c, r):4.0%}")
        print("勝ち割合 3つ（主）  : " + "  ".join(f"{c} {s3[r][c]:5.1%}" for c in DESIGNS))
        print("勝ち割合 4つ（補助）: " + "  ".join(f"{c} {s4[r][c]:5.1%}" for c in DESIGNS))
    h = {"H32a": rt[1.25]["MIXEDL"]["press"] <= 1.2,
         "H32b": all(rt[r]["MIXEDL"]["press"] < rt[r]["MIXEDFs"]["press"] < rt[r]["MIXEDF"]["press"] for r in RATES),
         "H32c": s3[1.5]["MIXEDF"] < 0.05,
         "H32d": s4[1.25]["MIXEDL"] >= 0.50,
         "H32e": sit_rate(res, "MIXEDL", 2.0) > sit_rate(res, "MIXEDF", 2.0)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
