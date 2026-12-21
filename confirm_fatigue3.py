"""PREREGISTER_fatigue3.md の H31（精神疲労の3つの指標と「1000通りの感じ方」）。
実行: python -X utf8 -u confirm_fatigue3.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import confirm_tako_feet as tf

SEEDS = range(41000, 41020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "HIPF", "MIXEDF")
GAPS = (0.15, 0.45); GAP_MAIN = "0.15"
N_W, W_SEED = 1000, 7
OUT = "RESULTS_fatigue3.json"


def person_means(out: dict, gap: str) -> dict:
    """1回分の結果から、立っている人全員の平均（近さ・押される力・身構え・立ちっぱなし）。"""
    pp = out["pp"]
    return {"near": statistics.mean(pp["near"][gap]), "press": statistics.mean(pp["press"]),
            "brace": 1 - statistics.mean(pp["held"]), "stand": 1 - statistics.mean(pp["sit"])}


def weights(k: int) -> list[list[float]]:
    """合計 1 の範囲から一様に N_W 組（Dirichlet(1,…,1)）。"""
    rng = random.Random(W_SEED)
    ws = []
    for _ in range(N_W):
        e = [rng.expovariate(1.0) for _ in range(k)]
        t = sum(e)
        ws.append([v / t for v in e])
    return ws


def win_share(ratio: dict, keys: tuple) -> dict:
    """ratio[形][指標]（B0 比）から、各形が一番点数の低かった重みの割合。"""
    wins = {c: 0 for c in ratio}
    for w in weights(len(keys)):
        score = {c: sum(wk * ratio[c][k] for wk, k in zip(w, keys)) for c in ratio}
        wins[min(score, key=score.get)] += 1
    return {c: v / N_W for c, v in wins.items()}


def ratios(res: list, r: float, gap: str, seeds=None) -> dict:
    pick = lambda c: [person_means(q[3], gap) for q in res if q[0] == c and q[1] == r and (seeds is None or q[2] in seeds)]
    mean = {c: {k: statistics.mean(m[k] for m in pick(c)) for k in ("near", "press", "brace", "stand")} for c in DESIGNS}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in mean[c]} for c in DESIGNS}


def report(res: list) -> dict:
    K3, K4 = ("near", "press", "brace"), ("near", "press", "brace", "stand")
    share = {}
    for r in RATES:
        rt = ratios(res, r, GAP_MAIN)
        print(f"\n=== {r*100:.0f}% ===（B0 = 1 として割った値）")
        for c in DESIGNS:
            print(f"{c:6s} 近さ {rt[c]['near']:.3f}  押される力 {rt[c]['press']:.3f}  身構え {rt[c]['brace']:.3f}  立ちっぱなし {rt[c]['stand']:.3f}")
        s3, s4 = win_share(rt, K3), win_share(rt, K4)
        s3w = win_share(ratios(res, r, "0.45"), K3)
        per_seed = {c: [] for c in DESIGNS}
        for sd in SEEDS:
            for c, v in win_share(ratios(res, r, GAP_MAIN, {sd}), K3).items():
                per_seed[c].append(v)
        share[r] = {"3": s3, "4": s4, "3_045": s3w, "near": {c: rt[c]["near"] for c in DESIGNS},
                    "brace": {c: rt[c]["brace"] for c in DESIGNS}}
        print("勝ち割合 3つ（主）    : " + "  ".join(f"{c} {s3[c]:5.1%}" for c in DESIGNS))
        print("勝ち割合 3つ・近さ0.45: " + "  ".join(f"{c} {s3w[c]:5.1%}" for c in DESIGNS))
        print("勝ち割合 4つ（補助）  : " + "  ".join(f"{c} {s4[c]:5.1%}" for c in DESIGNS))
        print("seed ごとの勝ち割合（3つ）の最小〜最大: " + "  ".join(
            f"{c} {min(per_seed[c]):.0%}〜{max(per_seed[c]):.0%}" for c in DESIGNS))
    return share


def judge(share: dict) -> dict:
    return {
        "H31a": all(abs(share[r]["near"][c] - 1) <= 0.05 for r in RATES for c in DESIGNS),
        "H31b": all(share[r]["brace"][c] <= 0.3 for r in RATES for c in ("HAND", "MIXEDF")),
        "H31c": share[1.5]["3"]["HAND"] > share[1.5]["3"]["MIXEDF"],
        "H31d": all(share[r]["3"]["B0"] < 0.10 for r in RATES),
        "H31e": share[2.0]["3"]["HIPF"] < 0.05,
        "H31f": share[1.25]["4"]["MIXEDF"] >= 0.20,
        "H31g": share[2.0]["4"]["MIXEDF"] < share[1.25]["4"]["MIXEDF"],
    }


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":                              # 事前登録に無い seed 1 で動くかだけ見る
        res = [tf.job((c, 1.5, 1, GAPS)) for c in DESIGNS]
        for c, r, s, o in res:
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()})
        sys.exit()
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(tf.job, [(c, r, s, GAPS) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    share = report(res)
    print()
    for k, v in judge(share).items():
        print(k, "当たり" if v else "外れ")
