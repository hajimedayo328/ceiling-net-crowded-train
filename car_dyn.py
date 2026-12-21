"""
1両分のブレーキ計算の土台。つり革・ポール・横棒などの形を「レイアウト」として自由に差し替えられる。
- 乗り込み：car_arrival と同じ考え方（ドアから乗り、近い空き設備のそばに立つ）。最後に最大マッチングでどの設備を持つかを決める
- ブレーキ：+x 向きに減速（0.5秒で立ち上げ、3秒）。人は円盤、人どうし・壁・座席・ポールはばねで押し合う
- よろけ：各人の「足（＋手）の支えに必要な力」の最大値が、その人の耐えられる上限を超えたらよろけ
  上限は種類ごとの平均（支えなし0.165g、つり革・横棒・寄りかかり0.23g、縦ポール0.27g：Hirshfeld の値を Powell & Palacín 2015 が紹介。
  横棒・寄りかかりは未確認でつり革と同じと置く）に、個人差 SD 0.03g（下限0.05g）
- つかまっている人は支えのばねを 1.4 倍（手の分）にする（UNVERIFIED）
値はすべて仮置き（UNVERIFIED）。探索用。
"""
from __future__ import annotations

import math
import random
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tokyo_car as t  # noqa: E402

G = 9.80665
CAR_L, CAR_W = 19.5, 2.8
DOORS = (2.4, 7.3, 12.2, 17.1)
DOOR_HALF = 0.65
SEAT_D = 0.45
R = 0.18
M = 65.0
K_C, C_C = 2.0e4, 800.0
K_A = 3000.0
HOLD_STIFF = 1.4
C_GLOBAL = 300.0
DT = 0.004
A_BRAKE, RAMP, T_BRAKE = 1.3, 0.5, 3.0
POLE_R = 0.02
LIM = {"none": 0.165, "strap": 0.23, "bar": 0.23, "lean": 0.23, "pole": 0.27}
LIM_SD, LIM_FLOOR = 0.03, 0.05
STRAP_REACH, POLE_REACH, BAR_REACH, LEAN_REACH = 0.35, 0.40, 0.35, 0.25
BAR_SLOT, LEAN_SLOT = 0.45, 0.45
CAP = 178.0                           # tokyo_car の定員
N_SEATS = 54
SEATS = t.tokyo_seats()
TRIES = 10


# ---------- 設備 ----------
@dataclass
class Fac:
    kind: str                        # strap / pole / bar / lean
    cap: int
    a: tuple[float, float]
    b: tuple[float, float] | None = None   # 線分（横棒・寄りかかり）の終点
    reach: float = STRAP_REACH
    obstacle: bool = True            # ポールが床で人を押し返すか（False なら手が届くだけ）
    lim_kind: str | None = None      # よろけの上限の種類を上書き（例：ポールでも strap の上限）
    poly: list | None = None         # レール式：天井のレール（線分の並び）。cap 本のつり革がレールの上を動いて、どこでもつかめる

    def near(self, x: float, y: float) -> bool:
        if self.poly is not None:
            return any(seg_dist(x, y, a, b)[0] <= self.reach for a, b in self.poly)
        if self.b is None:
            return (x - self.a[0]) ** 2 + (y - self.a[1]) ** 2 <= self.reach ** 2
        (ax, ay), (bx, by) = self.a, self.b
        vx, vy = bx - ax, by - ay
        ll = vx * vx + vy * vy
        u = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / ll)) if ll else 0.0
        return (x - ax - u * vx) ** 2 + (y - ay - u * vy) ** 2 <= self.reach ** 2

    def center(self) -> tuple[float, float, float, float]:
        """候補位置を探す範囲（中心x, 中心y, 半幅x, 半幅y）。"""
        if self.poly is not None:
            xs = [q[0] for s in self.poly for q in s]; ys = [q[1] for s in self.poly for q in s]
            return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2 + self.reach, (max(ys) - min(ys)) / 2 + self.reach
        if self.b is None:
            return self.a[0], self.a[1], self.reach, self.reach
        (ax, ay), (bx, by) = self.a, self.b
        return (ax + bx) / 2, (ay + by) / 2, abs(bx - ax) / 2 + self.reach, abs(by - ay) / 2 + self.reach


@dataclass
class Layout:
    name: str
    facs: list[Fac] = field(default_factory=list)
    panels: list[tuple[tuple[float, float], tuple[float, float]]] = field(default_factory=list)   # 床から立つ仕切り板（線分・硬い）

    def slots(self, kinds=("strap", "pole", "bar")) -> int:
        return sum(f.cap for f in self.facs if f.kind in kinds)

    def poles(self) -> list[tuple[float, float]]:
        return [f.a for f in self.facs if f.kind == "pole" and f.obstacle]


def lean_facs() -> list[Fac]:
    out = []
    segs = []
    for a, b in SEATS:
        for e in (a, b):
            if 0.0 < e < CAR_L:
                segs += [((e, 0.0), (e, SEAT_D)), ((e, CAR_W - SEAT_D), (e, CAR_W))]
    for d in DOORS:
        segs += [((d - DOOR_HALF, 0.0), (d + DOOR_HALF, 0.0)), ((d - DOOR_HALF, CAR_W), (d + DOOR_HALF, CAR_W))]
    for xe in (0.0, CAR_L):
        segs.append(((xe, SEAT_D), (xe, CAR_W - SEAT_D)))
    for (x0, y0), (x1, y1) in segs:
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / LEAN_SLOT + 1e-9))
        for i in range(k):
            a = (x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k)
            b = (x0 + (x1 - x0) * (i + 1) / k, y0 + (y1 - y0) * (i + 1) / k)
            out.append(Fac("lean", 1, a, b, LEAN_REACH))
    return out


def strap_rows(ys, step, x0=0.3, x1=CAR_L - 0.3) -> list[Fac]:
    out, x = [], x0
    while x <= x1 + 1e-9:
        out += [Fac("strap", 1, (x, y)) for y in ys]
        x += step
    return out


def bar(a, b) -> Fac:
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / BAR_SLOT + 1e-9))
    return Fac("bar", n, a, b, BAR_REACH)


def pole(x, y, cap=3, reach=POLE_REACH, obstacle=True, lim_kind=None) -> Fac:
    return Fac("pole", cap, (x, y), None, reach, obstacle, lim_kind)


def seat_end_poles(cap=3) -> list[Fac]:
    xs = [e for a, b in SEATS for e in (a, b) if 0.0 < e < CAR_L]
    xs += [(a + b) / 2 for a, b in SEATS if a > 0.0 and b < CAR_L]
    return [pole(x, y, cap) for x in xs for y in (0.55, CAR_W - 0.55)]


# ---------- 床 ----------
def in_seat(x: float, y: float) -> bool:
    for a, b in SEATS:
        if a - R < x < b + R and (y < SEAT_D + R or y > CAR_W - SEAT_D - R):
            return True
    return False


PANEL_T = 0.02
PANELS: list = []                    # board / free_spot 用（board の中で差し替える）


def seg_dist(x, y, a, b):
    (ax, ay), (bx, by) = a, b
    vx, vy = bx - ax, by - ay
    ll = vx * vx + vy * vy
    u = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / ll)) if ll else 0.0
    qx, qy = ax + u * vx, ay + u * vy
    return math.hypot(x - qx, y - qy), x - qx, y - qy


def free_spot(x, y, pos, grid, poles) -> bool:
    if not (R <= x <= CAR_L - R and R <= y <= CAR_W - R) or in_seat(x, y):
        return False
    for a, b in PANELS:
        if seg_dist(x, y, a, b)[0] < R + PANEL_T:
            return False
    for px, py in poles:
        if (x - px) ** 2 + (y - py) ** 2 < (R + POLE_R) ** 2:
            return False
    d0 = 2 * R
    gx, gy = int(x / d0), int(y / d0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid.get((gx + dx, gy + dy), ()):
                if (pos[j][0] - x) ** 2 + (pos[j][1] - y) ** 2 < d0 * d0:
                    return False
    return True


def board(n: int, rng: random.Random, lay: Layout) -> list[list[float]]:
    global PANELS
    PANELS = lay.panels
    facs = lay.facs
    poles = lay.poles()
    geo = [f.center() for f in facs]
    left = [f.cap for f in facs]
    pos: list[list[float]] = []
    grid: dict[tuple[int, int], list[int]] = {}
    d0 = 2 * R
    for _ in range(n):
        door = rng.choice(DOORS)
        side = rng.choice((0.0, CAR_W))
        order = sorted((k for k in range(len(facs)) if left[k] > 0),
                       key=lambda k: (geo[k][0] - door) ** 2 + (geo[k][1] - side) ** 2)
        spot = None
        for k in order:
            cx, cy, hx, hy = geo[k]
            for _ in range(TRIES):
                x, y = cx + rng.uniform(-hx, hx), cy + rng.uniform(-hy, hy)
                if facs[k].near(x, y) and free_spot(x, y, pos, grid, poles):
                    spot = (x, y)
                    left[k] -= 1
                    break
            if spot:
                break
        if spot is None:
            for _ in range(300):
                x, y = rng.uniform(R, CAR_L - R), rng.uniform(R, CAR_W - R)
                if free_spot(x, y, pos, grid, poles):
                    spot = (x, y)
                    break
        if spot is None:
            for _ in range(2000):
                x, y = rng.uniform(R, CAR_L - R), rng.uniform(R, CAR_W - R)
                if not in_seat(x, y) and all(seg_dist(x, y, a, b)[0] >= R + PANEL_T for a, b in PANELS):
                    spot = (x, y)
                    break
            if spot is None:
                spot = (x, y)
        pos.append([spot[0], spot[1]])
        grid.setdefault((int(spot[0] / d0), int(spot[1] / d0)), []).append(len(pos) - 1)
    return pos


def match(pos, facs) -> list[int]:
    """最大マッチング。各人が持つ設備の番号（-1＝つかまれない）。"""
    slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
    by_fac: dict[int, list[int]] = {}
    for s, k in enumerate(slots):
        by_fac.setdefault(k, []).append(s)
    adj = [[s for k, f in enumerate(facs) if f.cap > 0 and f.near(x, y) for s in by_fac[k]] for x, y in pos]
    owner = [-1] * len(slots)
    sys.setrecursionlimit(20000)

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
    hold = [-1] * len(pos)
    for s, i in enumerate(owner):
        if i >= 0:
            hold[i] = slots[s]
    return hold


# ---------- 力 ----------
def rect_push(x, y):
    """座席（立てない所）と壁からの押し返し。(fx, fy) を返す（めり込み×K_C）。"""
    fx = fy = 0.0
    if x < R: fx += K_C * (R - x)
    if x > CAR_L - R: fx -= K_C * (x - (CAR_L - R))
    if y < R: fy += K_C * (R - y)
    if y > CAR_W - R: fy -= K_C * (y - (CAR_W - R))
    for a, b in SEATS:
        for y0, y1 in ((0.0, SEAT_D), (CAR_W - SEAT_D, CAR_W)):
            qx = min(max(x, a), b)
            qy = min(max(y, y0), y1)
            dx, dy = x - qx, y - qy
            d = math.hypot(dx, dy)
            if d < R:
                if d == 0:
                    # 座席の中に入り込んだ：一番近い辺へ出す
                    cand = []
                    if a > 0.0:
                        cand.append((x - a, -1, 0))
                    if b < CAR_L:
                        cand.append((b - x, 1, 0))
                    cand.append(((SEAT_D - y) if y0 == 0.0 else (y - (CAR_W - SEAT_D)), 0, 1 if y0 == 0.0 else -1))
                    dist, ex, ey = min(cand)
                    if ex == -1:
                        fx -= K_C * (dist + R)
                    elif ex == 1:
                        fx += K_C * (dist + R)
                    else:
                        fy += ey * K_C * (dist + R)
                else:
                    fx += K_C * (R - d) * dx / d
                    fy += K_C * (R - d) * dy / d
    return fx, fy


def simulate(pos0, hold, lay: Layout, rng: random.Random, a_brake=A_BRAKE, ramp=RAMP):
    n = len(pos0)
    px = [p[0] for p in pos0]; py = [p[1] for p in pos0]
    vx = [0.0] * n; vy = [0.0] * n
    poles = lay.poles()
    kinds = [(lay.facs[h].lim_kind or lay.facs[h].kind) if h >= 0 else "none" for h in hold]
    stiff = [K_A * (HOLD_STIFF if h >= 0 else 1.0) for h in hold]
    lim = [max(LIM_FLOOR, rng.gauss(LIM[k], LIM_SD)) * M * G for k in kinds]
    d0 = 2 * R
    peak = [0.0] * n
    press_peak = [0.0] * n
    pole_peak = 0.0
    touch_sum = [0] * n
    steps_settle = int(1.0 / DT)
    steps = int(T_BRAKE / DT)
    ax = px[:]; ay = py[:]
    for s in range(steps_settle + steps):
        brake = s >= steps_settle
        acc = a_brake * min(1.0, (s - steps_settle) * DT / ramp) if brake else 0.0
        fx = [0.0] * n; fy = [0.0] * n; press = [0.0] * n; touch = [0] * n
        grid: dict[tuple[int, int], list[int]] = {}
        for i in range(n):
            grid.setdefault((int(px[i] / d0), int(py[i] / d0)), []).append(i)
        for (gx, gy), mem in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), ())]
            for i in mem:
                xi, yi = px[i], py[i]
                for j in near:
                    if j <= i:
                        continue
                    dx = px[j] - xi; dy = py[j] - yi
                    d2 = dx * dx + dy * dy
                    if d2 >= d0 * d0 or d2 == 0.0:
                        continue
                    d = math.sqrt(d2); nx = dx / d; ny = dy / d
                    vn = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
                    f = K_C * (d0 - d) - C_C * vn
                    if f <= 0.0:
                        continue
                    fx[i] -= f * nx; fy[i] -= f * ny; fx[j] += f * nx; fy[j] += f * ny
                    press[i] += f; press[j] += f
                    touch[i] += 1; touch[j] += 1
        for i in range(n):
            wx, wy = rect_push(px[i], py[i])
            fx[i] += wx; fy[i] += wy
            press[i] += math.hypot(wx, wy)
            for pa, pb in lay.panels:
                dd, ex, ey = seg_dist(px[i], py[i], pa, pb)
                if 0 < dd < R + PANEL_T:
                    fpa = K_C * (R + PANEL_T - dd)
                    fx[i] += fpa * ex / dd; fy[i] += fpa * ey / dd
                    press[i] += fpa
                    if brake and fpa > pole_peak:
                        pole_peak = fpa
            for qx, qy in poles:
                dx, dy = px[i] - qx, py[i] - qy
                d2 = dx * dx + dy * dy
                if d2 < (R + POLE_R) ** 2 and d2 > 0:
                    d = math.sqrt(d2); ov = R + POLE_R - d
                    fpo = K_C * ov
                    fx[i] += fpo * dx / d; fy[i] += fpo * dy / d
                    press[i] += fpo
                    if brake and fpo > pole_peak:
                        pole_peak = fpo
            if not brake:
                ax[i] = px[i]; ay[i] = py[i]
            sx = stiff[i] * (ax[i] - px[i]); sy = stiff[i] * (ay[i] - py[i])
            if brake:
                sup = math.hypot(sx, sy)
                if sup > peak[i]: peak[i] = sup
                if press[i] > press_peak[i]: press_peak[i] = press[i]
                touch_sum[i] += touch[i]
            fx[i] += sx + M * acc - C_GLOBAL * vx[i]
            fy[i] += sy - C_GLOBAL * vy[i]
            vx[i] += fx[i] / M * DT; vy[i] += fy[i] / M * DT
            px[i] += vx[i] * DT; py[i] += vy[i] * DT
    stumble = [peak[i] > lim[i] for i in range(n)]
    return {
        "stumble": sum(stumble) / n,
        "stumble_free": sum(s for s, h in zip(stumble, hold) if h < 0) / n,
        "unheld": sum(1 for h in hold if h < 0) / n,
        "press_top10": statistics.mean(sorted(press_peak, reverse=True)[: max(1, n // 10)]),
        "pole_peak": pole_peak,
        "touch3": sum(1 for v in touch_sum if v / steps >= 3) / n,
    }


def panel_lean(panels) -> list[Fac]:
    """仕切り板の両面に寄りかかれる場所を作る。"""
    out = []
    for (x0, y0), (x1, y1) in panels:
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / LEAN_SLOT + 1e-9))
        for side in (-1, 1):
            for i in range(k):
                a = (x0 + (x1 - x0) * i / k + side * 0.01, y0 + (y1 - y0) * i / k)
                b = (x0 + (x1 - x0) * (i + 1) / k + side * 0.01, y0 + (y1 - y0) * (i + 1) / k)
                out.append(Fac("lean", 1, a, b, LEAN_REACH))
    return out


def project_out(x, y, poles, panels):
    """壁・座席・ポール・仕切りの中から外へ出す。"""
    x = min(max(x, R), CAR_L - R); y = min(max(y, R), CAR_W - R)
    for a, b in SEATS:
        for y0, y1, out_y in ((0.0, SEAT_D, SEAT_D + R), (CAR_W - SEAT_D, CAR_W, CAR_W - SEAT_D - R)):
            if a - R < x < b + R and y0 - R < y < y1 + R:
                opts = [(x, out_y)]
                if a > 0.0: opts.append((a - R, y))
                if b < CAR_L: opts.append((b + R, y))
                x, y = min(opts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
    for qx, qy in poles:
        dx, dy = x - qx, y - qy
        dd = math.hypot(dx, dy)
        if 0 < dd < R + POLE_R:
            x, y = qx + dx / dd * (R + POLE_R), qy + dy / dd * (R + POLE_R)
    for a, b in panels:
        dd, ex, ey = seg_dist(x, y, a, b)
        if 0 < dd < R + PANEL_T:
            x, y = x + ex / dd * (R + PANEL_T - dd), y + ey / dd * (R + PANEL_T - dd)
    return x, y


def relax(pos, lay: Layout, iters: int = 400) -> None:
    d0 = 2 * R
    poles = lay.poles()
    for _ in range(iters):
        grid: dict[tuple[int, int], list[int]] = {}
        for i, (x, y) in enumerate(pos):
            grid.setdefault((int(x / d0), int(y / d0)), []).append(i)
        moved = 0.0
        for (gx, gy), mem in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), ())]
            for i in mem:
                for j in near:
                    if j <= i:
                        continue
                    dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]
                    dd = math.hypot(dx, dy)
                    if dd >= d0:
                        continue
                    if dd == 0:
                        dx, dy, dd = 1e-3, 0.0, 1e-3
                    push = (d0 - dd) / 2 * 1.02
                    ux, uy = dx / dd, dy / dd
                    pos[i][0] -= ux * push; pos[i][1] -= uy * push
                    pos[j][0] += ux * push; pos[j][1] += uy * push
                    moved += push
        for q in pos:
            q[0], q[1] = project_out(q[0], q[1], poles, lay.panels)
        if moved < 1e-4:
            break


def run(lay: Layout, rate: float, seed: int, a_brake=A_BRAKE, ramp=RAMP):
    rng = random.Random(seed)
    n = round(rate * CAP) - N_SEATS
    pos = board(n, rng, lay)
    relax(pos, lay)
    hold = match(pos, lay.facs)
    return simulate(pos, hold, lay, rng, a_brake, ramp)
