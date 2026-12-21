"""
PREREGISTER_stumble_varied.md の判定スクリプト。耐えられる限界に個人差を入れる。
実行: python -X utf8 -I stumble_varied.py main | curve
"""
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pole_pilot as p  # noqa: E402
import stumble_density as sd  # noqa: E402

SD_G = 0.03          # UNVERIFIED
FLOOR_G = 0.05


def frac(dens: float, seed: int, sd_g: float = SD_G) -> float:
    n = round(dens * p.L * p.W)
    pos = sd.settle(n, seed)
    held = sd.holders_of(pos)
    sup, _ = sd.brake(pos, sd.A_BRAKE)
    rng = random.Random(seed * 7919 + 1)
    bad = 0
    for i in range(n):
        mean = sd.LIM_STRAP if i in held else sd.LIM_FREE
        lim = max(FLOOR_G, rng.gauss(mean, sd_g))
        bad += sup[i] > lim * p.M * sd.G
    return bad / n


def main() -> None:
    seeds = range(7000, 7060)
    f3 = [frac(3, s) for s in seeds]
    f8 = [frac(8, s) for s in seeds]
    pv = sd.perm_p(f3, f8)
    print(f"H4: よろける割合の平均 3人/m2 {statistics.mean(f3):.1%} vs 8人/m2 {statistics.mean(f8):.1%}  "
          f"片側p={pv:.4f} → {'当たり' if pv < 0.05 else '外れ'}")


def curve() -> None:
    seeds = range(8000, 8030)
    for sd_g in (0.015, 0.03, 0.045):
        out = [f"{d}人:{statistics.mean(frac(d, s, sd_g) for s in seeds):.0%}" for d in range(2, 10)]
        print(f"[標準偏差{sd_g}g] " + "  ".join(out), flush=True)


if __name__ == "__main__":
    {"main": main, "curve": curve}[sys.argv[1]]()
