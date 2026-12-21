"""
PREREGISTER_tokyo_car.md の判定スクリプト。東京の通勤車両を模した形で、混雑率ごとに「つかまれない人の割合」を出す。
並べ方・数え方は car_arrival.py（H8）をそのまま使い、車両の形だけ差し替える。値はすべて仮置き（UNVERIFIED）。
実行: python -X utf8 -I tokyo_car.py main | aux
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import car_holding as c  # noqa: E402
import car_arrival as a  # noqa: E402

INNER, END = 3.22, 1.38            # 7人掛け・3人掛けの長さ m
N_SEATS = 7 * 6 + 3 * 4
KNEE = 0.25                        # 定員計算で座席の前から除く幅 m（JIS、未確認）
M2_PER_STAND = 0.3                 # 立席1人あたり m2（JIS E 7103、二次資料で確認）
RATES = (1.0, 1.5, 2.0, 2.5)


def tokyo_seats() -> list[tuple[float, float]]:
    spans = [(0.0, END)]
    for d0, d1 in zip(c.DOORS, c.DOORS[1:]):
        m = (d0 + d1) / 2
        spans.append((m - INNER / 2, m + INNER / 2))
    spans.append((c.CAR_L - END, c.CAR_L))
    return spans


def setup(strap_step: float) -> float:
    """car_holding のモジュール値を東京の車両に差し替え、定員を返す。"""
    c.SEATS = tokyo_seats()
    c.STAND_AREA = c.CAR_L * c.CAR_W - 2 * c.SEAT_D * sum(b - a_ for a_, b in c.SEATS)
    c.STRAP_STEP = strap_step
    bench = 2 * sum(b - a_ for a_, b in c.SEATS)
    return N_SEATS + (c.CAR_L * c.CAR_W - bench * (c.SEAT_D + KNEE)) / M2_PER_STAND


def one(n_stand: int, seed: int, fac, geo):
    pos = a.board(n_stand, random.Random(seed), fac, geo)
    held = c.max_holders(pos, fac)
    by_zone: dict[str, list[bool]] = {}
    for (x, _), h in zip(pos, held):
        by_zone.setdefault(c.zone(x), []).append(h)
    over = sum(1 for i in range(len(pos)) for j in range(i + 1, len(pos))
               if math.hypot(pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]) < 2 * c.R - 0.02)
    return 1 - sum(held) / n_stand, by_zone, over


def sweep(cap: float, seeds: range, fac, geo):
    out = {}
    for r in RATES:
        n = round(r * cap) - N_SEATS
        res = [one(n, s, fac, geo) for s in seeds]
        zs: dict[str, list[bool]] = {}
        for _, bz, _ in res:
            for k, v in bz.items():
                zs.setdefault(k, []).extend(v)
        out[r] = (n, statistics.mean(x[0] for x in res), {k: 1 - statistics.mean(v) for k, v in zs.items()},
                  max(x[2] for x in res))
    return out


def judge(out) -> tuple[bool, bool]:
    m = [out[r][1] for r in RATES]
    h9a = m[0] <= 0.05
    h9b = all(x < y for x, y in zip(m, m[1:])) and out[2.0][1] >= 0.25
    return h9a, h9b


def report(label: str, cap: float, out) -> None:
    print(f"[{label}] 定員 {cap:.0f}人  つり革 {sum(1 for f in c.facilities() if f[0] == 'つり革')}本  立てる床 {c.STAND_AREA:.1f}m2", flush=True)
    for r in RATES:
        n, u, z, ov = out[r]
        zz = "  ".join(f"{k}:{v:.0%}" for k, v in sorted(z.items()))
        print(f"  混雑率{r * 100:.0f}%  立つ人{n}人（{n / c.STAND_AREA:.1f}人/m2）  つかまれない {u:.1%}  場所別 {zz}  重なり最大{ov}組", flush=True)
    h9a, h9b = judge(out)
    print(f"  H9a {'当たり' if h9a else '外れ'} ／ H9b {'当たり' if h9b else '外れ'}", flush=True)


def main() -> None:
    cap = setup(0.35)
    fac, geo = c.facilities(), a.facilities_geo()
    assert len(fac) == len(geo)
    report("本番", cap, sweep(cap, range(14000, 14020), fac, geo))


def aux() -> None:
    for label, step, cap_override in (("つり革0.27m", 0.27, None), ("つり革0.45m", 0.45, None), ("定員157", 0.35, 157.0)):
        cap = setup(step)
        cap = cap_override or cap
        fac, geo = c.facilities(), a.facilities_geo()
        report(label, cap, sweep(cap, range(14100, 14120), fac, geo))


if __name__ == "__main__":
    {"main": main, "aux": aux}[sys.argv[1]]()
