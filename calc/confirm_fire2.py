"""PREREGISTER_fire2.md の H35（壁から離すホタルの誘導）。
実行: python -X utf8 -u confirm_fire2.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_feet as tf
import confirm_tako_grid as tg
import confirm_bio2 as b2
from confirm_fatigue3 import person_means, win_share, GAPS, GAP_MAIN

B0 = tf.B0
SEEDS = range(45000, 45020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "FIRE", "FIRE2", "FIRE2L")
KEYS = ("near", "press", "brace", "stand")
WALL_GAP = 0.10
OUT = "RESULTS_fire2.json"


def in_seat_x(x: float) -> bool:
    return any(a < x < b for a, b in d.SEATS)


def walls(x: float, y: float) -> list:
    """壁・座席の前の線までの距離と、そこから離れる向き（4本）。"""
    lo = d.SEAT_D if in_seat_x(x) else 0.0
    hi = d.CAR_W - d.SEAT_D if in_seat_x(x) else d.CAR_W
    return [(x, 1.0, 0.0), (d.CAR_L - x, -1.0, 0.0), (y - lo, 0.0, 1.0), (hi - y, 0.0, -1.0)]


def ok(p: tuple) -> bool:
    return tf.in_car(p, d.R + WALL_GAP) and not tf.on_seat(p, d.R + WALL_GAP)


def spread2(pos: list) -> None:
    """FIRE2：人どうしに加えて、壁・座席の前の線も押し返す。壁に近づきすぎる動きはしない（その場で書き換える）。"""
    rad = b2.FIRE_RAD
    for _ in range(b2.FIRE_ITERS):
        g = {}
        for i, (x, y) in enumerate(pos):
            g.setdefault((int(x / rad), int(y / rad)), []).append(i)
        moves = []
        for i, (x, y) in enumerate(pos):
            gx, gy = int(x / rad), int(y / rad)
            fx = fy = 0.0
            for ex in (-1, 0, 1):
                for ey in (-1, 0, 1):
                    for j in g.get((gx + ex, gy + ey), ()):
                        if j == i:
                            continue
                        dx, dy = x - pos[j][0], y - pos[j][1]
                        dd = math.hypot(dx, dy)
                        if 0 < dd < rad:
                            w = (rad - dd) / rad
                            fx += w * dx / dd; fy += w * dy / dd
            for dw, nx, ny in walls(x, y):
                if 0 < dw < rad:
                    w = (rad - dw) / rad
                    fx += w * nx; fy += w * ny
            f = math.hypot(fx, fy)
            moves.append((fx / f * b2.FIRE_STEP * min(1.0, f), fy / f * b2.FIRE_STEP * min(1.0, f)) if f > 0 else (0.0, 0.0))
        for (x, y), (mx, my), q in zip([tuple(p) for p in pos], moves, pos):
            p = (x + mx, y + my)
            if ok(p) or (not ok((x, y)) and tf.in_car(p, d.R) and not tf.on_seat(p, d.R)):
                q[0], q[1] = p            # 壁に近すぎる人は、離れる向きなら動いてよい


def job(a):
    c, r, seed = a[:3]
    if c in ("B0", "HAND", "FIRE"):                  # H34 と同じ中身
        return (c, r, seed, b2.job((c, r, seed))[3])
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    spread2(pos)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    tg.add_arms(pos, need, [], facs, hold)
    kw = {"near_gaps": GAPS}
    if c == "FIRE2L":
        kw["brace_unheld"] = d.HOLD_STIFF
    out = sd.simulate(pos, hold, d.Layout(c, facs, B0.panels), rng, **kw)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    return c, r, seed, out


def ratios(res: list, r: float) -> dict:
    pick = lambda c: [person_means(q[3], GAP_MAIN) for q in res if q[0] == c and q[1] == r]
    mean = {c: {k: statistics.mean(m[k] for m in pick(c)) for k in KEYS} for c in DESIGNS}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in DESIGNS}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("FIRE2", "HAND"):
            o = job((c, 1.25, 1))[3]
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()})
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    rt, s3 = {}, {}
    for r in RATES:
        rt[r] = ratios(res, r)
        s3[r] = win_share(rt[r], KEYS[:3])
        print(f"\n=== {r*100:.0f}% ===（B0 = 1）")
        for c in DESIGNS:
            x = rt[r][c]
            print(f"{c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}")
        print("勝ち割合 3つ: " + "  ".join(f"{c} {s3[r][c]:5.1%}" for c in DESIGNS))
    h = {"H35a": rt[1.25]["FIRE2"]["press"] <= 1.3 * rt[1.25]["HAND"]["press"],
         "H35b": rt[1.5]["FIRE2"]["near"] <= 0.9 * rt[1.5]["HAND"]["near"],
         "H35c": rt[2.0]["FIRE2"]["brace"] <= 0.7 * rt[2.0]["HAND"]["brace"],
         "H35d": s3[1.5]["FIRE2"] > s3[1.5]["HAND"],
         "H35e": max(s3[2.0], key=s3[2.0].get) == "FIRE2L"}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
