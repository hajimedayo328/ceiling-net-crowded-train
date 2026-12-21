"""
PREREGISTER_chengdu_fit.md の判定スクリプト。車両1両で「つかまれる人」を最大マッチングで数え、成都の実測式と比べる。
値はすべて仮置き（UNVERIFIED）。実行: python -X utf8 -I car_holding.py main | aux
"""
import math
import random
import statistics
import sys

sys.setrecursionlimit(10000)

CAR_L, CAR_W = 19.5, 2.8
DOORS = (2.4, 7.3, 12.2, 17.1)
DOOR_HALF = 0.65
SEAT_D = 0.45
R = 0.18
STRAP_Y = (0.75, 2.05)
STRAP_STEP, STRAP_REACH = 0.25, 0.35
POLE_Y = (0.55, 2.25)
POLE_CAP, POLE_REACH = 3, 0.40
LEAN_SLOT, LEAN_REACH = 0.45, 0.25
STAND_CAP = 6.0                    # 成都：満員 ≒ 6人/m2
U0, U1 = 0.893, -0.320             # 成都の式 U = 0.893 - 0.320 L


def seat_spans() -> list[tuple[float, float]]:
    edges = [0.0]
    for c in DOORS:
        edges += [c - DOOR_HALF, c + DOOR_HALF]
    edges.append(CAR_L)
    return [(edges[k], edges[k + 1]) for k in range(0, len(edges), 2)]


SEATS = seat_spans()
STAND_AREA = CAR_L * CAR_W - 2 * SEAT_D * sum(b - a for a, b in SEATS)


def facilities():
    """(種類, 人数の上限, 届くか判定の関数) の一覧。"""
    fac = []
    x = 0.3
    while x <= CAR_L - 0.3 + 1e-9:
        for y in STRAP_Y:
            fac.append(("つり革", 1, _near_point(x, y, STRAP_REACH)))
        x += STRAP_STEP
    pole_x = [e for a, b in SEATS for e in (a, b) if 0.0 < e < CAR_L]
    pole_x += [(a + b) / 2 for a, b in SEATS if a > 0.0 and b < CAR_L]
    for px in pole_x:
        for py in POLE_Y:
            fac.append(("ポール", POLE_CAP, _near_point(px, py, POLE_REACH)))
    segs = []
    for a, b in SEATS:                                   # ドア横の仕切りの面
        for e in (a, b):
            if 0.0 < e < CAR_L:
                segs += [((e, 0.0), (e, SEAT_D)), ((e, CAR_W - SEAT_D), (e, CAR_W))]
    for c in DOORS:                                      # ドア
        segs += [((c - DOOR_HALF, 0.0), (c + DOOR_HALF, 0.0)), ((c - DOOR_HALF, CAR_W), (c + DOOR_HALF, CAR_W))]
    for xe in (0.0, CAR_L):                              # 車両の端の壁
        segs.append(((xe, SEAT_D), (xe, CAR_W - SEAT_D)))
    for (x0, y0), (x1, y1) in segs:
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / LEAN_SLOT + 1e-9))
        for t in range(k):
            a = ((x0 + (x1 - x0) * t / k), (y0 + (y1 - y0) * t / k))
            b = ((x0 + (x1 - x0) * (t + 1) / k), (y0 + (y1 - y0) * (t + 1) / k))
            fac.append(("寄りかかり", 1, _near_seg(a, b, LEAN_REACH)))
    return fac


def _near_point(fx, fy, r):
    return lambda x, y: (x - fx) ** 2 + (y - fy) ** 2 <= r * r


def _near_seg(a, b, r):
    (ax, ay), (bx, by) = a, b
    vx, vy = bx - ax, by - ay
    ll = vx * vx + vy * vy

    def f(x, y):
        t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / ll))
        return (x - ax - t * vx) ** 2 + (y - ay - t * vy) ** 2 <= r * r
    return f


def in_seat(x: float, y: float, m: float) -> tuple[float, float] | None:
    """座席（m だけ広げた範囲）の中なら、外へ出す一番近い位置を返す。"""
    for a, b in SEATS:
        for lo, hi in ((0.0, SEAT_D + m), (CAR_W - SEAT_D - m, CAR_W)):
            if a - m < x < b + m and lo < y < hi:
                opts = [(x, SEAT_D + m) if lo == 0.0 else (x, CAR_W - SEAT_D - m)]
                if a > 0.0:
                    opts.append((a - m, y))
                if b < CAR_L:
                    opts.append((b + m, y))
                return min(opts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
    return None


def project(x: float, y: float) -> tuple[float, float]:
    x = min(max(x, R), CAR_L - R)
    y = min(max(y, R), CAR_W - R)
    q = in_seat(x, y, R)
    return q if q else (x, y)


def place(n: int, rng: random.Random) -> list[list[float]]:
    pos = []
    while len(pos) < n:
        x, y = rng.uniform(R, CAR_L - R), rng.uniform(R, CAR_W - R)
        if in_seat(x, y, R) is None:
            pos.append([x, y])
    d0 = 2 * R
    for _ in range(300):
        grid: dict[tuple[int, int], list[int]] = {}
        for i, (x, y) in enumerate(pos):
            grid.setdefault((int(x / d0), int(y / d0)), []).append(i)
        moved = 0.0
        for (gx, gy), members in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), [])]
            for i in members:
                for j in near:
                    if j <= i:
                        continue
                    dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]
                    d = math.hypot(dx, dy)
                    if d >= d0:
                        continue
                    if d == 0:
                        dx, dy, d = rng.uniform(-1, 1), rng.uniform(-1, 1), 1e-6
                    push = (d0 - d) / 2
                    ux, uy = dx / max(d, 1e-9), dy / max(d, 1e-9)
                    pos[i][0] -= ux * push; pos[i][1] -= uy * push
                    pos[j][0] += ux * push; pos[j][1] += uy * push
                    moved += push
        for p in pos:
            p[0], p[1] = project(p[0], p[1])
        if moved < 1e-4:
            break
    return pos


def max_holders(pos, fac) -> list[bool]:
    slots = [k for k, (_, cap, _) in enumerate(fac) for _ in range(cap)]
    adj = [[s for s, k in enumerate(slots) if fac[k][2](x, y)] for x, y in pos]
    owner = [-1] * len(slots)

    def aug(i, seen):
        for s in adj[i]:
            if not seen[s]:
                seen[s] = True
                if owner[s] == -1 or aug(owner[s], seen):
                    owner[s] = i
                    return True
        return False

    for i in range(len(pos)):
        aug(i, [False] * len(slots))
    held = [False] * len(pos)
    for i in owner:
        if i >= 0:
            held[i] = True
    return held


def zone(x: float) -> str:
    if any(abs(x - c) <= DOOR_HALF for c in DOORS):
        return "ドア付近"
    if x < DOORS[0] - DOOR_HALF or x > DOORS[-1] + DOOR_HALF:
        return "車両の端"
    return "中ほど"


def one(load: float, seed: int, fac):
    n = round(load * STAND_CAP * STAND_AREA)
    pos = place(n, random.Random(seed))
    held = max_holders(pos, fac)
    by_zone: dict[str, list[bool]] = {}
    for (x, _), h in zip(pos, held):
        by_zone.setdefault(zone(x), []).append(h)
    return sum(held) / n, by_zone


def pred_none(held_frac: float) -> float:
    return 1 - U0 * held_frac


def main() -> None:
    fac = facilities()
    res = [pred_none(one(1.0, s, fac)[0]) for s in range(12000, 12030)]
    m = statistics.mean(res)
    obs = 1 - (U0 + U1)
    hit = abs(m - obs) <= 0.10
    print(f"立てる床 {STAND_AREA:.1f}m2  設備 {len(fac)}か所  満員 {round(STAND_CAP * STAND_AREA)}人")
    print(f"H7: L=1 予測の使えない割合 {m:.1%}（30通り 最小{min(res):.1%} 最大{max(res):.1%}） vs 成都の式 {obs:.1%}  "
          f"差 {100 * (m - obs):+.1f}ポイント → {'当たり' if hit else '外れ'}")


def aux() -> None:
    fac = facilities()
    for load in (0.25, 0.5, 0.75, 1.0):
        fr, zs = [], {}
        for s in range(12100, 12120):
            f, bz = one(load, s, fac)
            fr.append(pred_none(f))
            for k, v in bz.items():
                zs.setdefault(k, []).extend(v)
        obs = 1 - (U0 + U1 * load)
        z = "  ".join(f"{k}:{1 - U0 * statistics.mean(v):.0%}" for k, v in sorted(zs.items()))
        print(f"L={load:.2f}（{load * STAND_CAP:.1f}人/m2） 予測 {statistics.mean(fr):.1%} vs 成都の式 {obs:.1%}  場所別 {z}", flush=True)


if __name__ == "__main__":
    {"main": main, "aux": aux}[sys.argv[1]]()
