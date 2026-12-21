"""探索（事前登録に無い）：
1) H33 のデータで、現実的な形だけ（B0・HAND・MIXEDLg）を比べた勝ち割合
2) H31 のデータで、割り方を変えたとき（B0 で割る → 形の中の最大で割る／形の中の最小〜最大で 0〜1 に）勝ち割合が変わるか
実行: python -X utf8 explore_fatigue_norm.py"""
import json, statistics
import confirm_fatigue3 as f3
import confirm_tako_grid as tg
from confirm_fatigue3 import person_means, win_share

K3, K4 = ("near", "press", "brace"), ("near", "press", "brace", "stand")
res = json.load(open(tg.OUT, encoding="utf-8"))
print("1) H33：B0・HAND・MIXEDLg だけで比べる")
for r in tg.RATES:
    rt = tg.ratios(res, r, ("B0", "HAND", "MIXEDLg"))
    s3, s4 = win_share(rt, K3), win_share(rt, K4)
    print(f"  {r*100:.0f}% 3つ: " + "  ".join(f"{c} {v:5.1%}" for c, v in s3.items())
          + "   4つ: " + "  ".join(f"{c} {v:5.1%}" for c, v in s4.items()))

res3 = json.load(open(f3.OUT, encoding="utf-8"))
print("\n2) H31：割り方を変える（3つの指標）")
for r in f3.RATES:
    mean = {c: {k: statistics.mean(person_means(q[3], "0.15")[k] for q in res3 if q[0] == c and q[1] == r) for k in K3}
            for c in f3.DESIGNS}
    by_max = {c: {k: mean[c][k] / max(mean[x][k] for x in mean) for k in K3} for c in mean}
    def mm(c, k):
        lo, hi = min(mean[x][k] for x in mean), max(mean[x][k] for x in mean)
        return (mean[c][k] - lo) / (hi - lo) if hi > lo else 0.0
    by_mm = {c: {k: mm(c, k) for k in K3} for c in mean}
    print(f"  {r*100:.0f}% 最大で割る: " + "  ".join(f"{c} {v:5.1%}" for c, v in win_share(by_max, K3).items())
          + "   0〜1に: " + "  ".join(f"{c} {v:5.1%}" for c, v in win_share(by_mm, K3).items()))
