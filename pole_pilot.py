"""
ポール配置で「押される力の集中」が変わるかの試作（パイロット）。2次元の円盤モデル。
目的は「差が出うるか」を見ることだけ。値そのものは信用しない。UNVERIFIED の仮定が多い。

モデル
- 床: ロングシート間の通路の一区画 L x W（UNVERIFIED）。前の壁＝前方の人だかり・仕切りの代わり
- 人: 半径 R の円盤、体重 M。足で踏ん張れる力に上限 F_FEET（超えると滑る）
- つかまる人: 側壁近く（つり革の下）と、ポールの近く（1本あたり最大 HOLD_PER_POLE 人）。上限 F_HOLD まで支えが増える
- ブレーキ: 前向き（+x）に減速 A_BRAKE を 0.5 秒かけて立ち上げ、その後一定
- 人どうし・壁・ポールはばねで押し合う（めり込み量に比例）
出力: ブレーキ中の「各人が周りから受ける力の合計」の最大値と上位10%、動いた距離の最大
実行: python -X utf8 -I pole_pilot.py
"""
import math
import random
import statistics

L, W = 4.0, 2.0                 # 通路の一区画 m（UNVERIFIED）
R = 0.18                        # 人の半径 m（UNVERIFIED。体の断面を円で近似）
M = 65.0                        # kg
A_BRAKE = 1.0                   # m/s2（UNVERIFIED。常用ブレーキの目安）
F_FEET = 50.0                   # 足で踏ん張れる上限 N（UNVERIFIED。感度を見る）
F_HOLD = 150.0                  # つかまって支えられる上限 N（UNVERIFIED）
K_C, C_C = 2.0e4, 800.0         # 接触ばね N/m と減衰
K_A = 3000.0                    # 足・手の支えのばね N/m
C_GLOBAL = 300.0                # 体の揺れを止める減衰
POLE_R = 0.02
STRAP_BAND = 0.45               # 側壁からこの距離以内の人はつり革を持てる（UNVERIFIED）
HOLD_REACH, HOLD_PER_POLE = 0.45, 4
DT = 0.004

LAYOUTS = {
    "A ポールなし": [],
    "B 中央に1本": [(2.0, 1.0)],
    "C 中央線に2本": [(1.33, 1.0), (2.67, 1.0)],
    "D 中央線に3本": [(1.0, 1.0), (2.0, 1.0), (3.0, 1.0)],
    "E ずらして2本": [(1.33, 0.7), (2.67, 1.3)],
}


def place(n: int, rng: random.Random) -> list[list[float]]:
    return [[rng.uniform(R, L - R), rng.uniform(R, W - R)] for _ in range(n)]


def forces(pos, vel, poles):
    n = len(pos)
    f = [[0.0, 0.0] for _ in range(n)]
    press = [0.0] * n                                  # 周りから受ける力の合計（大きさ）
    for i in range(n):
        xi, yi = pos[i]
        for j in range(i + 1, n):
            dx, dy = pos[j][0] - xi, pos[j][1] - yi
            d2 = dx * dx + dy * dy
            if d2 >= 4 * R * R or d2 == 0:
                continue
            d = math.sqrt(d2)
            nx, ny = dx / d, dy / d
            vn = (vel[j][0] - vel[i][0]) * nx + (vel[j][1] - vel[i][1]) * ny
            fn = max(0.0, K_C * (2 * R - d) - C_C * vn)
            f[i][0] -= fn * nx; f[i][1] -= fn * ny
            f[j][0] += fn * nx; f[j][1] += fn * ny
            press[i] += fn; press[j] += fn
        walls = ((R - xi, 1, 0), (xi - (L - R), -1, 0), (R - yi, 0, 1), (yi - (W - R), 0, -1))
        for ov, ex, ey in walls:
            if ov > 0:
                fn = K_C * ov
                f[i][0] += fn * ex; f[i][1] += fn * ey
                press[i] += fn
        for px, py in poles:
            dx, dy = xi - px, yi - py
            d = math.hypot(dx, dy)
            ov = R + POLE_R - d
            if ov > 0 and d > 0:
                fn = K_C * ov
                f[i][0] += fn * dx / d; f[i][1] += fn * dy / d
                press[i] += fn
    return f, press


def anchor(f, pos, anc, cap, i):
    """足（または手）の支え。上限を超えたら支点が滑る。"""
    dx, dy = anc[i][0] - pos[i][0], anc[i][1] - pos[i][1]
    fx, fy = K_A * dx, K_A * dy
    mag = math.hypot(fx, fy)
    if mag > cap:
        s = cap / mag
        fx, fy = fx * s, fy * s
        anc[i][0] = pos[i][0] + fx / K_A
        anc[i][1] = pos[i][1] + fy / K_A
    f[i][0] += fx; f[i][1] += fy


def step(pos, vel, poles, feet, hands, holders, acc):
    f, press = forces(pos, vel, poles)
    for i in range(len(pos)):
        anchor(f, pos, feet, F_FEET, i)
        if i in holders:
            anchor(f, pos, hands, F_HOLD, i)
        f[i][0] += M * acc - C_GLOBAL * vel[i][0]
        f[i][1] += -C_GLOBAL * vel[i][1]
        vel[i][0] += f[i][0] / M * DT; vel[i][1] += f[i][1] / M * DT
        pos[i][0] += vel[i][0] * DT; pos[i][1] += vel[i][1] * DT
    return press


def run(n: int, poles, seed: int):
    rng = random.Random(seed)
    pos = place(n, rng)
    vel = [[0.0, 0.0] for _ in range(n)]
    feet = [p[:] for p in pos]
    for _ in range(int(2.0 / DT)):                     # 重なりをほどいて並ぶ
        step(pos, vel, poles, feet, feet, set(), 0.0)
        feet = [p[:] for p in pos]
    holders = {i for i, p in enumerate(pos) if p[1] < STRAP_BAND or p[1] > W - STRAP_BAND}
    for px, py in poles:
        near = sorted((math.hypot(p[0] - px, p[1] - py), i) for i, p in enumerate(pos) if i not in holders)
        holders |= {i for d, i in near[:HOLD_PER_POLE] if d < HOLD_REACH}
    hands = [p[:] for p in pos]
    start = [p[:] for p in pos]
    t, press = 0.0, [0.0] * n
    while t < 3.0:                                     # ブレーキ
        acc = A_BRAKE * min(1.0, t / 0.5)
        press = step(pos, vel, poles, feet, hands, holders, acc)
        t += DT
    disp = max(math.hypot(p[0] - s[0], p[1] - s[1]) for p, s in zip(pos, start))
    top = sorted(press, reverse=True)
    return max(press), statistics.mean(top[: max(1, n // 10)]), n - len(holders), disp


def main() -> None:
    seeds = range(8)
    for dens in (5, 7):
        n = round(dens * L * W)
        print(f"\n=== 1m2に{dens}人（{n}人）  足の上限{F_FEET:.0f}N つかまる上限{F_HOLD:.0f}N  減速{A_BRAKE}m/s2 ===")
        print("配置            最大の力N(中央値 [最小〜最大])   上位10%平均N   つかまれない人   動いた最大m")
        for name, poles in LAYOUTS.items():
            res = [run(n, poles, s) for s in seeds]
            mx = [r[0] for r in res]
            print(f"{name:12s}  {statistics.median(mx):6.0f} [{min(mx):4.0f}〜{max(mx):4.0f}]"
                  f"          {statistics.median(r[1] for r in res):6.0f}"
                  f"        {statistics.median(r[2] for r in res):5.1f}"
                  f"        {statistics.median(r[3] for r in res):5.2f}")


if __name__ == "__main__":
    main()
