"""探索（事前登録に無い）：ホタルの誘導（FIRE）で押される力が増えたのは、人が壁・座席の前に押しつけられたせいか。
seed 44000–44004、乗った直後（ブレーキ前）に壁・座席に触れている人の割合と、すぐ隣の人の数を比べる。"""
import math, random, statistics, sys
import car_dyn as d
import confirm_bio2 as b2

for r in (1.25, 2.0):
    for c in ("HAND", "FIRE"):
        wall, nb = [], []
        for seed in range(44000, 44005):
            rng = random.Random(seed)
            n = round(r * d.CAP) - d.N_SEATS
            pos = d.board(n, rng, b2.B0); d.relax(pos, b2.B0)
            if c == "FIRE":
                b2.spread(pos); d.relax(pos, b2.B0)
            wall.append(statistics.mean(1 if math.hypot(*d.rect_push(x, y)) > 0 else 0 for x, y in pos))
            nb.append(statistics.mean(sum(1 for q in pos if 0 < math.hypot(q[0]-x, q[1]-y) <= 2*d.R+0.15) for x, y in pos))
        print(f"{r*100:.0f}% {c:4s} 壁・座席に触れている人 {statistics.mean(wall):5.1%}  すぐ近く(0.15m)の人数 {statistics.mean(nb):.2f}")
