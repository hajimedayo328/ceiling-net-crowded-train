"""
PREREGISTER_brake_ramp.md の判定スクリプト。ブレーキの立ち上がり時間と「よろける人」（支えの力のピークで判定）。
実行: python -X utf8 -I brake_ramp.py main | sens
"""
import math
import random
import statistics
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pole_pilot as p  # noqa: E402
import stumble_density as sd  # noqa: E402

A = 1.3
SD_G, FLOOR_G = 0.03, 0.05
K_A = p.K_A
C_BODY = p.C_GLOBAL


def peak_support(pos, ramp: float, k_a: float, c_body: float) -> list[float]:
    n = len(pos)
    pos = [q[:] for q in pos]
    vel = [[0.0, 0.0] for _ in range(n)]
    anc = [q[:] for q in pos]
    peak = [0.0] * n
    t = 0.0
    while t < max(3.0, ramp + 2.0):
        acc = A * min(1.0, t / ramp)
        f, _ = p.forces(pos, vel, [])
        for i in range(n):
            sx, sy = k_a * (anc[i][0] - pos[i][0]), k_a * (anc[i][1] - pos[i][1])
            peak[i] = max(peak[i], math.hypot(sx, sy))
            fx = f[i][0] + sx + p.M * acc - c_body * vel[i][0]
            fy = f[i][1] + sy - c_body * vel[i][1]
            vel[i][0] += fx / p.M * p.DT; vel[i][1] += fy / p.M * p.DT
            pos[i][0] += vel[i][0] * p.DT; pos[i][1] += vel[i][1] * p.DT
        t += p.DT
    return peak


def frac(dens: float, seed: int, ramp: float, k_a: float = K_A, c_body: float = C_BODY) -> float:
    n = round(dens * p.L * p.W)
    pos = sd.settle(n, seed)
    held = sd.holders_of(pos)
    rng = random.Random(seed * 7919 + 1)
    lims = [max(FLOOR_G, rng.gauss(sd.LIM_STRAP if i in held else sd.LIM_FREE, SD_G)) for i in range(n)]
    pk = peak_support(pos, ramp, k_a, c_body)
    return sum(pk[i] > lims[i] * p.M * sd.G for i in range(n)) / n


def sign_p(k: int, n: int) -> float:
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def main() -> None:
    seeds = range(9000, 9060)
    fast = [frac(5, s, 0.2) for s in seeds]
    slow = [frac(5, s, 1.0) for s in seeds]
    win = sum(f > s for f, s in zip(fast, slow))
    lose = sum(f < s for f, s in zip(fast, slow))
    pv = sign_p(win, win + lose)
    print(f"H5: 5人/m2 よろける割合 立ち上がり0.2秒 {statistics.mean(fast):.1%} vs 1.0秒 {statistics.mean(slow):.1%}  "
          f"0.2秒の方が多い {win} / 少ない {lose}（引き分け {60 - win - lose}）  片側p={pv:.4f} → {'当たり' if pv < 0.05 else '外れ'}")


def sens() -> None:
    seeds = range(9100, 9130)
    for label, kw in (("基本", {}), ("体の減衰2倍", {"c_body": 600.0}),
                      ("支えのばね半分", {"k_a": 1500.0}), ("支えのばね2倍", {"k_a": 6000.0})):
        for dens in (5, 8):
            row = [f"{r}秒:{statistics.mean(frac(dens, s, r, **kw) for s in seeds):.1%}" for r in (0.2, 0.5, 1.0)]
            print(f"[{label}] {dens}人/m2  " + "  ".join(row), flush=True)


if __name__ == "__main__":
    {"main": main, "sens": sens}[sys.argv[1]]()
