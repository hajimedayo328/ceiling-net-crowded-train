"""
PREREGISTER_stumble_density.md の判定スクリプト。混み方と「よろける人」の割合。
実行: python -X utf8 -I stumble_density.py main | curve | sens | svg
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pole_pilot as p  # noqa: E402

G = 9.80665
A_BRAKE = 1.3
LIM_FREE, LIM_STRAP = 0.165, 0.23        # g（Hirshfeld、Powell & Palacín 2015 が紹介）
STRAP_BAND, STRAPS_PER_SIDE = 0.45, 16   # UNVERIFIED
K_A = p.K_A                              # 支えのばね（体の傾き）UNVERIFIED


def settle(n: int, seed: int):
    rng = random.Random(seed)
    pos = p.place(n, rng)
    vel = [[0.0, 0.0] for _ in range(n)]
    feet = [q[:] for q in pos]
    for _ in range(int(2.0 / p.DT)):
        p.step(pos, vel, [], feet, feet, set(), 0.0)
        feet = [q[:] for q in pos]
    return pos


def holders_of(pos) -> set[int]:
    held = set()
    for side in (lambda y: y, lambda y: p.W - y):
        cand = sorted((side(q[1]), i) for i, q in enumerate(pos) if side(q[1]) < STRAP_BAND)
        held |= {i for _, i in cand[:STRAPS_PER_SIDE]}
    return held


def brake(pos, a: float):
    """支え（上限なし）で立ったまま減速。各人の支えの力 N を返す。"""
    n = len(pos)
    pos = [q[:] for q in pos]
    vel = [[0.0, 0.0] for _ in range(n)]
    anc = [q[:] for q in pos]
    t = 0.0
    sup = [0.0] * n
    while t < 3.0:
        acc = a * min(1.0, t / 0.5)
        f, _ = p.forces(pos, vel, [])
        for i in range(n):
            sx, sy = K_A * (anc[i][0] - pos[i][0]), K_A * (anc[i][1] - pos[i][1])
            sup[i] = math.hypot(sx, sy)
            fx = f[i][0] + sx + p.M * acc - p.C_GLOBAL * vel[i][0]
            fy = f[i][1] + sy - p.C_GLOBAL * vel[i][1]
            vel[i][0] += fx / p.M * p.DT; vel[i][1] += fy / p.M * p.DT
            pos[i][0] += vel[i][0] * p.DT; pos[i][1] += vel[i][1] * p.DT
        t += p.DT
    return sup, pos


def stumble_frac(dens: float, seed: int, a: float = A_BRAKE, lim_free: float = LIM_FREE):
    n = round(dens * p.L * p.W)
    pos = settle(n, seed)
    held = holders_of(pos)
    sup, end = brake(pos, a)
    bad = [i for i in range(n) if sup[i] > (LIM_STRAP if i in held else lim_free) * p.M * G]
    return len(bad) / n, pos, held, bad, sup


def perm_p(a: list[float], b: list[float], reps: int = 10000) -> float:
    rng = random.Random(1)
    obs = statistics.mean(a) - statistics.mean(b)
    pool, k, hit = a + b, len(a), 0
    for _ in range(reps):
        rng.shuffle(pool)
        if statistics.mean(pool[:k]) - statistics.mean(pool[k:]) >= obs:
            hit += 1
    return (hit + 1) / (reps + 1)


def main() -> None:
    seeds = range(5000, 5060)
    f5 = [stumble_frac(5, s)[0] for s in seeds]
    f8 = [stumble_frac(8, s)[0] for s in seeds]
    pv = perm_p(f5, f8)
    print(f"H3: よろける割合の平均 5人/m2 {statistics.mean(f5):.1%} vs 8人/m2 {statistics.mean(f8):.1%}  "
          f"片側p={pv:.4f} → {'当たり' if pv < 0.05 else '外れ'}")


def curve(a: float = A_BRAKE, lim_free: float = LIM_FREE, label: str = "基本") -> None:
    seeds = range(6000, 6030)
    out = []
    for dens in range(2, 10):
        fr = [stumble_frac(dens, s, a, lim_free)[0] for s in seeds]
        out.append(f"{dens}人:{statistics.mean(fr):.0%}")
    print(f"[{label} 減速{a} 支えなし限界{lim_free}g] " + "  ".join(out), flush=True)


def sens() -> None:
    curve(label="基本")
    curve(lim_free=0.13, label="前向きの限界")
    curve(a=1.5, label="強めのブレーキ")


def svg(dens: float = 5, seed: int = 6000, out: str = "stumble_example.svg", lim_free: float = LIM_FREE) -> None:
    fr, pos, held, bad, sup = stumble_frac(dens, seed, A_BRAKE, lim_free)
    s = 200  # px/m
    pad = 40
    w, h = p.L * s + 2 * pad, p.W * s + 2 * pad + 40
    el = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" font-family="sans-serif">',
          f'<rect x="{pad}" y="{pad}" width="{p.L * s}" height="{p.W * s}" fill="#f6f6f2" stroke="#333"/>']
    for k in (0, 1):
        y = pad + (STRAP_BAND * s if k == 0 else (p.W - STRAP_BAND) * s)
        el.append(f'<line x1="{pad}" y1="{y}" x2="{pad + p.L * s}" y2="{y}" stroke="#999" stroke-dasharray="6 4"/>')
    for i, (x, y) in enumerate(pos):
        col = "#d33" if i in bad else ("#36c" if i in held else "#bbb")
        el.append(f'<circle cx="{pad + x * s:.1f}" cy="{pad + y * s:.1f}" r="{p.R * s:.1f}" fill="{col}" stroke="#222" stroke-width="1"/>')
    el.append(f'<text x="{pad}" y="{h - 12}" font-size="16">進行方向（ブレーキで押される向き）→　'
              f'赤=よろける　青=つり革　灰=支えなしで耐える　{dens}人/m²・減速{A_BRAKE}m/s²・支えなしの限界{lim_free}g・よろける{fr:.0%}</text>')
    el.append("</svg>")
    Path(Path(__file__).parent / out).write_text("\n".join(el), encoding="utf-8")
    print(f"{out}: よろける {fr:.0%}")


if __name__ == "__main__":
    {"main": main, "curve": curve, "sens": sens, "svg": svg}[sys.argv[1]]()
