"""
PREREGISTER_gap.md の判定スクリプト。すき間の測り方と、ブレーキ中の支えの力のピーク。
実行: python -X utf8 -I gap_metrics.py main | aux
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import brake_ramp as br  # noqa: E402
import pole_pilot as p  # noqa: E402
import stumble_density as sd  # noqa: E402

RAMP = 0.5
NEAR = 0.6
GRID = 0.02


def front_gap(pos, i: int) -> float:
    xi, yi = pos[i]
    best = p.L - p.R - xi
    for j, (xj, yj) in enumerate(pos):
        dy = abs(yj - yi)
        if j == i or xj <= xi or dy >= 2 * p.R:
            continue
        best = min(best, (xj - xi) - math.sqrt(4 * p.R * p.R - dy * dy))
    return max(0.0, best)


def nearest_gap(pos, i: int) -> float:
    xi, yi = pos[i]
    best = min(xi - p.R, p.L - p.R - xi, yi - p.R, p.W - p.R - yi)
    for j, (xj, yj) in enumerate(pos):
        if j != i:
            best = min(best, math.hypot(xj - xi, yj - yi) - 2 * p.R)
    return max(0.0, best)


def near_count(pos, i: int) -> int:
    xi, yi = pos[i]
    return sum(1 for j, (xj, yj) in enumerate(pos) if j != i and math.hypot(xj - xi, yj - yi) < NEAR)


def voronoi_area(pos) -> list[float]:
    area = [0.0] * len(pos)
    nx, ny = int(p.L / GRID), int(p.W / GRID)
    for a in range(nx):
        x = (a + 0.5) * GRID
        for b in range(ny):
            y = (b + 0.5) * GRID
            k = min(range(len(pos)), key=lambda j: (pos[j][0] - x) ** 2 + (pos[j][1] - y) ** 2)
            area[k] += GRID * GRID
    return area


def ranks(v: list[float]) -> list[float]:
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    k = 0
    while k < len(order):
        m = k
        while m + 1 < len(order) and v[order[m + 1]] == v[order[k]]:
            m += 1
        for t in range(k, m + 1):
            r[order[t]] = (k + m) / 2 + 1
        k = m + 1
    return r


def spearman(a: list[float], b: list[float]) -> float:
    ra, rb = ranks(a), ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 0.0


def one(dens: float, seed: int):
    n = round(dens * p.L * p.W)
    pos = sd.settle(n, seed)
    held = sd.holders_of(pos)
    rng = random.Random(seed * 7919 + 1)
    lims = [max(br.FLOOR_G, rng.gauss(sd.LIM_STRAP if i in held else sd.LIM_FREE, br.SD_G)) for i in range(n)]
    pk = br.peak_support(pos, RAMP, br.K_A, br.C_BODY)
    bad = [pk[i] > lims[i] * p.M * sd.G for i in range(n)]
    met = {
        "前のすき間": [front_gap(pos, i) for i in range(n)],
        "一番近い人とのすき間": [nearest_gap(pos, i) for i in range(n)],
        "周りの人数(符号反転)": [-near_count(pos, i) for i in range(n)],
        "自分の床の広さ": voronoi_area(pos),
    }
    return pk, bad, met


def main() -> None:
    win = lose = 0
    rf, rc = [], []
    for s in range(11000, 11060):
        pk, _, met = one(5, s)
        a = spearman(met["前のすき間"], pk)
        b = spearman(met["周りの人数(符号反転)"], pk)
        rf.append(a); rc.append(b)
        win += a > b; lose += a < b
    pv = br.sign_p(win, win + lose)
    print(f"H6: 5人/m2 順位相関の平均 前のすき間 {statistics.mean(rf):.2f} vs 周りの人数(反転) {statistics.mean(rc):.2f}  "
          f"前のすき間が大きい {win} / 小さい {lose}  片側p={pv:.4f} → {'当たり' if pv < 0.05 else '外れ'}")


def aux() -> None:
    for dens in (5, 8):
        cors = {}
        top_bad, low_bad = [], []
        for s in range(11100, 11130):
            pk, bad, met = one(dens, s)
            for k, v in met.items():
                cors.setdefault(k, []).append(spearman(v, pk))
            fg = met["前のすき間"]
            order = sorted(range(len(fg)), key=lambda i: fg[i])
            q = len(order) // 4
            low_bad += [bad[i] for i in order[:q]]
            top_bad += [bad[i] for i in order[-q:]]
        line = "  ".join(f"{k}:{statistics.mean(v):+.2f}" for k, v in cors.items())
        print(f"[{dens}人/m2] 順位相関 {line}", flush=True)
        print(f"[{dens}人/m2] よろける割合 前のすき間 上位1/4 {statistics.mean(top_bad):.1%} vs 下位1/4 {statistics.mean(low_bad):.1%}", flush=True)


if __name__ == "__main__":
    {"main": main, "aux": aux}[sys.argv[1]]()
