"""探索（事前登録なし）：「座れること」の重みを何割にすると、タコの足（C）が A・A＋B を抜くか。
新しい計算はせず、H33（RESULTS_tako_grid.json：B0・HAND・MIXEDLg）と H35（RESULTS_fire2.json：B0・FIRE2L）の結果を使う。
種が違う2つの回なので、それぞれ自分の回の B0 で割ってから並べる。
実行: python -X utf8 explore_sit_weight.py > EXPLORE_sit_weight.txt"""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from confirm_fatigue3 import person_means, weights, GAP_MAIN

KEYS3 = ("near", "press", "brace")
RATES = (1.25, 1.5, 1.75, 2.0)
SRC = (("RESULTS_tako_grid.json", {"HAND": "A 降りてくるつり革", "MIXEDLg": "C タコの足"}),
       ("RESULTS_fire2.json", {"FIRE2L": "A+B つり革+ホタル+予告"}))
W_SIT = [k / 20 for k in range(21)]
W_SURVEY = 45 / (45 + 60)   # 国交省2023 通勤で重視：着席可能性 45%、混雑の少なさ 60%（近さ・押される力・身構えを混雑側にまとめた）


def ratios(path: str, names: dict, r: float) -> dict:
    res = json.load(open(path, encoding="utf-8"))
    mean = lambda c: {k: statistics.mean(person_means(q[3], GAP_MAIN)[k] for q in res if q[0] == c and q[1] == r)
                      for k in KEYS3 + ("stand",)}
    b0 = mean("B0")
    return {names[c]: {k: mean(c)[k] / b0[k] for k in b0} for c in names}


def shares(rt: dict, w_sit: float) -> dict:
    wins = {c: 0 for c in rt}
    ws = weights(3)
    for w in ws:
        full = [(1 - w_sit) * v for v in w] + [w_sit]
        score = {c: sum(wk * rt[c][k] for wk, k in zip(full, KEYS3 + ("stand",))) for c in rt}
        wins[min(score, key=score.get)] += 1
    return {c: v / len(ws) for c, v in wins.items()}


def main() -> None:
    for r in RATES:
        rt = {"B0 今の車両": {k: 1.0 for k in KEYS3 + ("stand",)}}
        for path, names in SRC:
            rt |= ratios(path, names, r)
        print(f"\n=== {r*100:.0f}% ===（B0 = 1）")
        for c, x in rt.items():
            print(f"{c:22s} " + "  ".join(f"{k} {x[k]:.3f}" for k in KEYS3 + ("stand",)))
        cross = None
        for w in W_SIT:
            s = shares(rt, w)
            print(f"座れることの重み {w:4.0%}: " + "  ".join(f"{c.split()[0]} {v:5.1%}" for c, v in s.items()))
            if cross is None and s["C タコの足"] >= 0.5:
                cross = w
        print("C が過半数で一番になる最小の重み:", "なし" if cross is None else f"{cross:.0%}")
        s = shares(rt, W_SURVEY)
        print(f"アンケートの比の重み {W_SURVEY:.3f}: " + "  ".join(f"{c.split()[0]} {v:5.1%}" for c, v in s.items()))


if __name__ == "__main__":
    main()
