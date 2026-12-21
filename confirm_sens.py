"""PREREGISTER_sens.md の H37（ホタルに従う人の割合 c・予告の踏ん張り倍率 b を変える）。
実行: python -X utf8 -u confirm_sens.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_bio2 as b2
import confirm_fire2 as f2
from confirm_fatigue3 import person_means, win_share, GAPS, GAP_MAIN

B0 = f2.B0
SEEDS = range(47000, 47020); RATES = (1.75, 2.0)
CS = (1.0, 0.75, 0.5, 0.25); BS = (1.4, 1.2, 1.1)
KEYS = ("near", "press", "brace")
FOLLOW_SALT = 777
OUT = "RESULTS_sens.json"
DESIGNS = (["B0", "HAND"] + [f"LAT|{b}" for b in BS] + [f"FIRE2|{c}" for c in CS]
           + [f"FIRE2L|{c}|{b}" for c in CS for b in BS])


def spread_part(pos: list, follow: list) -> None:
    """f2.spread2 と同じ誘導で、動くのは follow が True の人だけ（その場で書き換える）。"""
    rad = b2.FIRE_RAD
    for _ in range(b2.FIRE_ITERS):
        g = {}
        for i, (x, y) in enumerate(pos):
            g.setdefault((int(x / rad), int(y / rad)), []).append(i)
        moves = []
        for i, (x, y) in enumerate(pos):
            if not follow[i]:
                moves.append((0.0, 0.0))
                continue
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
            for dw, nx, ny in f2.walls(x, y):
                if 0 < dw < rad:
                    w = (rad - dw) / rad
                    fx += w * nx; fy += w * ny
            f = math.hypot(fx, fy)
            moves.append((fx / f * b2.FIRE_STEP * min(1.0, f), fy / f * b2.FIRE_STEP * min(1.0, f)) if f > 0 else (0.0, 0.0))
        for k, ((x, y), (mx, my), q) in enumerate(zip([tuple(p) for p in pos], moves, pos)):
            if not follow[k]:
                continue
            p = (x + mx, y + my)
            if f2.ok(p) or (not f2.ok((x, y)) and f2.tf.in_car(p, d.R) and not f2.tf.on_seat(p, d.R)):
                q[0], q[1] = p


def parse(c: str) -> tuple:
    """形の名前 → (ホタルに従う割合 or None, 踏ん張り倍率 or None)。"""
    p = c.split("|")
    if p[0] == "LAT":
        return None, float(p[1])
    if p[0] == "FIRE2":
        return float(p[1]), None
    if p[0] == "FIRE2L":
        return float(p[1]), float(p[2])
    return None, None


def job(a):
    c, r, seed = a
    if c == "B0":
        return c, r, seed, tg.job(("B0", r, seed))[3]
    cf, bb = parse(c)
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    if cf is not None:
        frng = random.Random(seed + FOLLOW_SALT)
        spread_part(pos, [frng.random() < cf for _ in range(n)])
        d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    tg.add_arms(pos, need, [], facs, hold)
    kw = {"near_gaps": GAPS}
    if bb is not None:
        kw["brace_unheld"] = bb
    out = sd.simulate(pos, hold, d.Layout(c, facs, B0.panels), rng, **kw)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    out["sit_rate"] = 0.0
    return c, r, seed, out


def scenario(res: list, r: float, cf: float, bb: float) -> tuple[dict, dict]:
    """(c, b) の組での5つの形の B0 比と勝ち割合。名前は短く B0/HAND/LAT/FIRE2/FIRE2L に戻す。"""
    names = {"B0": "B0", "HAND": "HAND", f"LAT|{bb}": "LAT", f"FIRE2|{cf}": "FIRE2", f"FIRE2L|{cf}|{bb}": "FIRE2L"}
    mean = {}
    for full, short in names.items():
        ms = [person_means(q[3], GAP_MAIN) for q in res if q[0] == full and q[1] == r]
        mean[short] = {k: statistics.mean(m[k] for m in ms) for k in KEYS}
    rt = {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in mean}
    return rt, win_share(rt, KEYS)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":                              # 種 1 で H34・H35 の job と同じ値が出るか
        for mine, ref in (("HAND", b2.job(("HAND", 1.75, 1))), ("LAT|1.4", b2.job(("LAT", 1.75, 1))),
                          ("FIRE2|1.0", f2.job(("FIRE2", 1.75, 1))), ("FIRE2L|1.0|1.4", f2.job(("FIRE2L", 1.75, 1)))):
            o = job((mine, 1.75, 1))[3]
            print(mine, "一致" if json.dumps(o, sort_keys=True) == json.dumps(ref[3], sort_keys=True) else "不一致")
        o = job(("FIRE2|0.5", 1.75, 1))[3]
        print("FIRE2|0.5", {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()})
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    top, sh = {}, {}
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===（B0 = 1。各行は (c, b) の組での5つの形の比べ合い）")
        for cf in CS:
            for bb in BS:
                rt, ws = scenario(res, r, cf, bb)
                top[(r, cf, bb)] = max(ws, key=ws.get); sh[(r, cf, bb)] = ws
                print(f"c={cf:<4} b={bb}  一番 {top[(r, cf, bb)]:6s}  " + "  ".join(f"{c} {ws[c]:5.1%}" for c in ws)
                      + "  | 押される力 " + " ".join(f"{c} {rt[c]['press']:.3f}" for c in ("HAND", "LAT", "FIRE2", "FIRE2L"))
                      + f"  近さ FIRE2 {rt['FIRE2']['near']:.3f}  身構え HAND {rt['HAND']['brace']:.3f} FIRE2 {rt['FIRE2']['brace']:.3f}")
    fire = lambda t: t in ("FIRE2", "FIRE2L")
    h = {"H37a": all(top[(r, 0.5, 1.4)] == "FIRE2L" for r in RATES),
         "H37b": all(fire(top[(r, 1.0, 1.1)]) for r in RATES),
         "H37c": not fire(top[(1.75, 0.25, 1.4)]),
         "H37d": min([cf for cf in CS if fire(top[(2.0, cf, 1.4)])], default=9.0) <= 0.5}
    keep = all(fire(top[(r, 0.5, 1.2)]) for r in RATES)
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
    print("B を残すか（c=0.5・b=1.2 で 175%・200% ともホタルのある形が一番）:", "残す" if keep else "縮める")


if __name__ == "__main__":
    main()
