"""
PREREGISTER_chengdu_fit2.md の判定スクリプト。人がドアから乗り、近い空き設備のそばに立つ並べ方。
車両の形・設備の値は car_holding.py と同じ。実行: python -X utf8 -I car_arrival.py main | aux
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import car_holding as c  # noqa: E402

TRIES = 10


def facilities_geo():
    """car_holding.facilities() と同じ並びで、各設備の中心（近さの順位用）と候補位置の範囲を付ける。"""
    out = []
    x = 0.3
    while x <= c.CAR_L - 0.3 + 1e-9:
        for y in c.STRAP_Y:
            out.append((x, y, c.STRAP_REACH))
        x += c.STRAP_STEP
    pole_x = [e for a, b in c.SEATS for e in (a, b) if 0.0 < e < c.CAR_L]
    pole_x += [(a + b) / 2 for a, b in c.SEATS if a > 0.0 and b < c.CAR_L]
    for px in pole_x:
        for py in c.POLE_Y:
            out.append((px, py, c.POLE_REACH))
    segs = []
    for a, b in c.SEATS:
        for e in (a, b):
            if 0.0 < e < c.CAR_L:
                segs += [((e, 0.0), (e, c.SEAT_D)), ((e, c.CAR_W - c.SEAT_D), (e, c.CAR_W))]
    for d in c.DOORS:
        segs += [((d - c.DOOR_HALF, 0.0), (d + c.DOOR_HALF, 0.0)), ((d - c.DOOR_HALF, c.CAR_W), (d + c.DOOR_HALF, c.CAR_W))]
    for xe in (0.0, c.CAR_L):
        segs.append(((xe, c.SEAT_D), (xe, c.CAR_W - c.SEAT_D)))
    for (x0, y0), (x1, y1) in segs:
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / c.LEAN_SLOT + 1e-9))
        for t in range(k):
            mx = x0 + (x1 - x0) * (t + 0.5) / k
            my = y0 + (y1 - y0) * (t + 0.5) / k
            half = max(abs(x1 - x0), abs(y1 - y0)) / (2 * k)
            out.append((mx, my, c.LEAN_REACH + half))
    return out


def free_spot(x: float, y: float, pos, grid, d0: float) -> bool:
    if c.in_seat(x, y, c.R) is not None or not (c.R <= x <= c.CAR_L - c.R and c.R <= y <= c.CAR_W - c.R):
        return False
    gx, gy = int(x / d0), int(y / d0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid.get((gx + dx, gy + dy), []):
                if (pos[j][0] - x) ** 2 + (pos[j][1] - y) ** 2 < d0 * d0:
                    return False
    return True


def board(n: int, rng: random.Random, fac, geo):
    d0 = 2 * c.R
    pos: list[list[float]] = []
    grid: dict[tuple[int, int], list[int]] = {}
    left = [cap for _, cap, _ in fac]
    for _ in range(n):
        door = rng.choice(c.DOORS)
        side = rng.choice((0.0, c.CAR_W))
        order = sorted((k for k in range(len(fac)) if left[k] > 0),
                       key=lambda k: (geo[k][0] - door) ** 2 + (geo[k][1] - side) ** 2)
        spot = None
        for k in order:
            fx, fy, rr = geo[k]
            for _ in range(TRIES):
                x, y = fx + rng.uniform(-rr, rr), fy + rng.uniform(-rr, rr)
                if fac[k][2](x, y) and free_spot(x, y, pos, grid, d0):
                    spot = (x, y)
                    left[k] -= 1
                    break
            if spot:
                break
        if spot is None:
            for _ in range(200):
                x, y = rng.uniform(c.R, c.CAR_L - c.R), rng.uniform(c.R, c.CAR_W - c.R)
                if free_spot(x, y, pos, grid, d0):
                    spot = (x, y)
                    break
        if spot is None:
            x, y = c.project(rng.uniform(c.R, c.CAR_L - c.R), rng.uniform(c.R, c.CAR_W - c.R))
            spot = (x, y)
        pos.append([spot[0], spot[1]])
        grid.setdefault((int(spot[0] / d0), int(spot[1] / d0)), []).append(len(pos) - 1)
    relax(pos, rng)
    return pos


def relax(pos, rng: random.Random) -> None:
    d0 = 2 * c.R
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
        for q in pos:
            q[0], q[1] = c.project(q[0], q[1])
        if moved < 1e-4:
            break


def one(load: float, seed: int, fac, geo):
    n = round(load * c.STAND_CAP * c.STAND_AREA)
    pos = board(n, random.Random(seed), fac, geo)
    held = c.max_holders(pos, fac)
    by_zone: dict[str, list[bool]] = {}
    for (x, _), h in zip(pos, held):
        by_zone.setdefault(c.zone(x), []).append(h)
    return c.pred_none(sum(held) / n), by_zone


def main() -> None:
    fac, geo = c.facilities(), facilities_geo()
    assert len(fac) == len(geo)
    res = {L: [one(L, s, fac, geo)[0] for s in range(13000, 13020)] for L in (0.5, 1.0)}
    m5, m10 = statistics.mean(res[0.5]), statistics.mean(res[1.0])
    obs = 1 - (c.U0 + c.U1)
    ok1 = abs(m10 - obs) <= 0.10
    ok2 = (m10 - m5) >= 0.05
    print(f"H8: L=1 予測 {m10:.1%} vs 成都の式 {obs:.1%}（差 {100 * (m10 - obs):+.1f}） 条件1 {'満たす' if ok1 else '満たさない'} ／ "
          f"L=0.5→1 の増え方 {100 * (m10 - m5):+.1f}ポイント 条件2 {'満たす' if ok2 else '満たさない'} → {'当たり' if ok1 and ok2 else '外れ'}")


def aux() -> None:
    fac, geo = c.facilities(), facilities_geo()
    for load in (0.25, 0.5, 0.75, 1.0):
        fr, zs = [], {}
        for s in range(13100, 13120):
            f, bz = one(load, s, fac, geo)
            fr.append(f)
            for k, v in bz.items():
                zs.setdefault(k, []).extend(v)
        obs = 1 - (c.U0 + c.U1 * load)
        z = "  ".join(f"{k}:{1 - c.U0 * statistics.mean(v):.0%}" for k, v in sorted(zs.items()))
        print(f"L={load:.2f}（{load * c.STAND_CAP:.1f}人/m2） 予測 {statistics.mean(fr):.1%} vs 成都の式 {obs:.1%}  場所別 {z}", flush=True)


if __name__ == "__main__":
    {"main": main, "aux": aux}[sys.argv[1]]()
