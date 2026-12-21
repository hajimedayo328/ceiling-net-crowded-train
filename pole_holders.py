"""
ポールの本数は同じ（2本）まま位置だけ変えて、「つかまれない人の数」と「通れる幅」を比べる簡易計算。
人の並びは pole_pilot.py の円盤モデルで重なりをほどいて作る（ブレーキはかけない）。
つかまれるかの判定は幾何だけ（UNVERIFIED の仮定が結果をほぼ決める点に注意）:
- つり革: 側壁から STRAP_BAND 以内の人が、壁に近い順に片側 STRAPS_PER_SIDE 人まで
- ポール: 中心から HOLD_REACH 以内の人が、近い順に 1本あたり CAP 人まで（つり革の人は除く）
- 通れる幅: 通路の幅 W のうち、ポールでふさがれない一番広い帯（人がいない停車中を想定）
実行: python -X utf8 -I pole_holders.py
"""
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pole_pilot as p  # noqa: E402

STRAP_BAND = 0.45          # UNVERIFIED
STRAPS_PER_SIDE = 16       # 4m に 25cm 間隔（UNVERIFIED）
HOLD_REACH = 0.45          # UNVERIFIED
BODY = 2 * p.R             # 人1人が通るのに要る幅の目安

LAYOUTS = {  # 名前: ([(x, y), ...], 1本あたりつかまれる人数)
    "中央線に2本": ([(1.33, 1.00), (2.67, 1.00)], 4),
    "少しずらして2本": ([(1.33, 0.75), (2.67, 1.25)], 4),
    "大きくずらして2本": ([(1.33, 0.60), (2.67, 1.40)], 4),
    "壁寄りに2本": ([(1.33, 0.50), (2.67, 0.50)], 4),
    "中央線に2本・三つ又": ([(1.33, 1.00), (2.67, 1.00)], 6),
}


def crowd(n: int, poles, seed: int):
    import random
    rng = random.Random(seed)
    pos = p.place(n, rng)
    vel = [[0.0, 0.0] for _ in range(n)]
    feet = [q[:] for q in pos]
    for _ in range(int(2.0 / p.DT)):
        p.step(pos, vel, poles, feet, feet, set(), 0.0)
        feet = [q[:] for q in pos]
    return pos


def unsupported(pos, poles, cap: int) -> int:
    held = set()
    for side in (lambda y: y, lambda y: p.W - y):
        cand = sorted((side(q[1]), i) for i, q in enumerate(pos) if side(q[1]) < STRAP_BAND)
        held |= {i for _, i in cand[:STRAPS_PER_SIDE]}
    for px, py in poles:
        near = sorted((math.hypot(q[0] - px, q[1] - py), i) for i, q in enumerate(pos) if i not in held)
        held |= {i for d, i in near[:cap] if d < HOLD_REACH}
    return len(pos) - len(held)


def lane(poles) -> float:
    """ポールの横位置で区切った、ふさがれない一番広い帯の幅（2本とも同じ x 範囲をふさぐ近似）。"""
    edges = sorted([0.0, p.W] + [y for _, y in poles])
    return max(b - a for a, b in zip(edges, edges[1:])) - p.POLE_R


def main() -> None:
    seeds = range(30)
    for dens in (5, 7):
        n = round(dens * p.L * p.W)
        print(f"\n=== 1m2に{dens}人（{n}人） ===")
        print("配置                 つかまれない人(中央値 [最小〜最大])  割合   一番広い通り道m")
        for name, (poles, cap) in LAYOUTS.items():
            u = [unsupported(crowd(n, poles, s), poles, cap) for s in seeds]
            med = statistics.median(u)
            print(f"{name:16s}  {med:5.1f} [{min(u)}〜{max(u)}]               {med / n:4.0%}    {lane(poles):.2f}")


if __name__ == "__main__":
    main()
