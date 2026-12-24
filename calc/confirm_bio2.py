"""PREREGISTER_bio2.md の H34（生き物モチーフ第2弾：カメレオンの舌・ホタルの誘導・魚の側線）。
実行: python -X utf8 -u confirm_bio2.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_feet as tf
import confirm_tako_grid as tg
from confirm_retract import grid
from confirm_tako_hip import D_HEAD
from confirm_fatigue3 import person_means, win_share, GAPS, GAP_MAIN

B0 = tf.B0
SEEDS = range(44000, 44020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "TAKO_G", "CHAM", "FIRE", "LAT", "LAT0")
KEYS = ("near", "press", "brace", "stand")
CHAM_GRID, CHAM_REACH = 0.50, 0.60
FIRE_RAD, FIRE_STEP, FIRE_ITERS = 0.9, 0.02, 150
OUT = "RESULTS_bio2.json"


def spread(pos: list) -> None:
    """ホタルの誘導：0.9m 以内の人どうしで弱く押し合い、混んだ所から空いた所へ少しずつ動かす（その場で書き換える）。"""
    for _ in range(FIRE_ITERS):
        g = {}
        for i, (x, y) in enumerate(pos):
            g.setdefault((int(x / FIRE_RAD), int(y / FIRE_RAD)), []).append(i)
        moves = []
        for i, (x, y) in enumerate(pos):
            gx, gy = int(x / FIRE_RAD), int(y / FIRE_RAD)
            fx = fy = 0.0
            for ex in (-1, 0, 1):
                for ey in (-1, 0, 1):
                    for j in g.get((gx + ex, gy + ey), ()):
                        if j == i:
                            continue
                        dx, dy = x - pos[j][0], y - pos[j][1]
                        dd = math.hypot(dx, dy)
                        if 0 < dd < FIRE_RAD:
                            w = (FIRE_RAD - dd) / FIRE_RAD
                            fx += w * dx / dd; fy += w * dy / dd
            f = math.hypot(fx, fy)
            moves.append((fx / f * FIRE_STEP * min(1.0, f), fy / f * FIRE_STEP * min(1.0, f)) if f > 0 else (0.0, 0.0))
        for (x, y), (mx, my), q in zip([tuple(p) for p in pos], moves, pos):
            p = (x + mx, y + my)
            if tf.in_car(p, d.R) and not tf.on_seat(p, d.R):
                q[0], q[1] = p


def cham_arms(pos: list) -> list:
    """カメレオンの舌：50cm 格子から、届く距離 0.60m の腕（頭を避ける）。"""
    return [d.Fac("strap", 1, f.a, None, CHAM_REACH, False) for f in grid(CHAM_GRID)
            if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)]


def job(a):
    c, r, seed = a[:3]
    if c in ("B0", "TAKO_G"):                         # H33 と同じ中身
        out = tg.job(("MIXEDLg" if c == "TAKO_G" else "B0", r, seed))[3]
        return c, r, seed, out
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    if c == "FIRE":
        spread(pos)
        d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    kw = {"near_gaps": GAPS}
    if c == "CHAM":
        arms = cham_arms(pos)
        sub = d.match([pos[i] for i in need], arms)
        base = len(facs); facs += arms
        for i, h in zip(need, sub):
            if h >= 0:
                hold[i] = base + h
    elif c != "LAT0":                                 # HAND・FIRE・LAT は手の高さの腕（LAT0 は今の車両のまま）
        tg.add_arms(pos, need, [], facs, hold)
    if c in ("LAT", "LAT0"):
        kw["brace_unheld"] = d.HOLD_STIFF
    out = sd.simulate(pos, hold, d.Layout(c, facs, B0.panels), rng, **kw)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    return c, r, seed, out


def ratios(res: list, r: float, designs: tuple = DESIGNS) -> dict:
    pick = lambda c: [person_means(q[3], GAP_MAIN) for q in res if q[0] == c and q[1] == r]
    mean = {c: {k: statistics.mean(m[k] for m in pick(c)) for k in KEYS} for c in designs}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in designs}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("CHAM", "FIRE", "LAT", "HAND"):
            o = job((c, 1.5, 1))[3]
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()}, "stumble", round(o["stumble"], 3))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    stb = lambda c, r: statistics.mean(q[3]["stumble"] for q in res if q[0] == c and q[1] == r)
    rt, s3 = {}, {}
    for r in RATES:
        rt[r] = ratios(res, r)
        s3[r] = win_share(rt[r], KEYS[:3])
        s4 = win_share(rt[r], KEYS)
        print(f"\n=== {r*100:.0f}% ===（B0 = 1）")
        for c in DESIGNS:
            x = rt[r][c]
            print(f"{c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  立ちっぱなし {x['stand']:.3f}  よろけ {stb(c, r):5.1%}")
        print("勝ち割合 3つ（主）  : " + "  ".join(f"{c} {s3[r][c]:5.1%}" for c in DESIGNS))
        print("勝ち割合 4つ（補助）: " + "  ".join(f"{c} {s4[c]:5.1%}" for c in DESIGNS))
    h = {"H34a": rt[2.0]["CHAM"]["brace"] <= 1.2 * rt[2.0]["HAND"]["brace"],
         "H34b": rt[1.5]["FIRE"]["near"] <= 0.95 * rt[1.5]["HAND"]["near"],
         "H34c": rt[2.0]["FIRE"]["press"] <= rt[2.0]["HAND"]["press"],
         "H34d": rt[2.0]["LAT"]["press"] <= 0.95 * rt[2.0]["HAND"]["press"] and stb("LAT", 2.0) < stb("HAND", 2.0),
         "H34e": s3[1.5]["FIRE"] >= 0.50,
         "H34f": all(s3[r]["B0"] == 0.0 for r in RATES),
         "H34g": rt[2.0]["LAT0"]["press"] <= 0.95 and stb("LAT0", 2.0) < stb("B0", 2.0)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
