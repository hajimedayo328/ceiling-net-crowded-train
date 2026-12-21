"""PREREGISTER_tako_grid.md の H33（タコの足も 25cm 格子からしか降りられない）。
実行: python -X utf8 -u confirm_tako_grid.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_feet as tf
from confirm_retract import grid
from confirm_tako_hip import LEG_R, LEG_GAP, LEG_SOFT_T, LEG_SOFT_K, D_HEAD
from confirm_fatigue3 import person_means, win_share, GAPS, GAP_MAIN

B0 = tf.B0
SEEDS = range(43000, 43020); RATES = (1.25, 1.5, 1.75, 2.0)
# 名前: (足の出る長さ, 足の分の場所も要るか, 腕を使うか, タコの足を格子に縛るか)
DES = {"B0": None, "HAND": (None, False, True, False), "MIXEDL": (0.08, True, True, False),
       "MIXEDLg": (0.08, True, True, True)}
DESIGNS = tuple(DES)
KEYS = ("near", "press", "brace", "stand")
HIP_REACH = 0.10                     # 体に触れる位置からさらに 0.10m まで離れた格子点を使える
GRID_PTS = [f.a for f in grid(0.25)]
OUT = "RESULTS_tako_grid.json"


def leg_off(i: int, pos: list, legs: list, lf: float, need_foot: bool, on_grid: bool):
    """人 i のタコの足の位置（人の中心からのずれ）。置けなければ None。"""
    x0, y0 = pos[i]
    if not on_grid:
        u = tf.leg_dir(i, pos, legs, lf, need_foot)
        return None if u is None else ((d.R + LEG_R) * u[0], (d.R + LEG_R) * u[1])
    best, best_c = None, -1.0
    lo, hi = d.R + LEG_R, d.R + LEG_R + HIP_REACH
    for gx, gy in GRID_PTS:
        if abs(gx - x0) > hi or abs(gy - y0) > hi:
            continue
        dist = math.hypot(gx - x0, gy - y0)
        if not lo <= dist <= hi:
            continue
        p = (gx, gy)
        if not tf.in_car(p, LEG_R) or tf.on_seat(p, LEG_R):
            continue
        c = tf.clearance(p, i, pos, legs)
        if c < LEG_GAP:
            continue
        u = ((gx - x0) / dist, (gy - y0) / dist)
        if need_foot:
            f = (x0 - lf * u[0], y0 - lf * u[1])
            if not tf.in_car(f, tf.RF) or tf.clearance(f, i, pos, []) < tf.FOOT_GAP:
                continue
        if c > best_c:
            best, best_c = (gx - x0, gy - y0), c
    return best


def place_legs(pos: list, need: list, lf: float, need_foot: bool, on_grid: bool) -> dict:
    """足りない人ごとにタコの足のずれを決める（順番に、前の人の足も避ける）。"""
    offs, legs0 = {}, []
    for i in need:
        o = leg_off(i, pos, legs0, lf, need_foot, on_grid)
        if o is not None:
            offs[i] = o
            legs0.append((pos[i][0] + o[0], pos[i][1] + o[1]))
    return offs


def add_arms(pos: list, rest: list, legs: list, facs: list, hold: list) -> int:
    """手の高さの腕（25cm 格子、頭と足を避ける）を、まだつかまれない人に割り当てる。"""
    arms = [f for f in grid(0.25) if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)
            and all(math.hypot(lx - f.a[0], ly - f.a[1]) >= LEG_R + 0.03 for lx, ly in legs)]
    sub = d.match([pos[i] for i in rest], arms)
    base = len(facs); facs += arms
    for i, h in zip(rest, sub):
        if h >= 0:
            hold[i] = base + h
    return sum(1 for h in sub if h >= 0)


def job(a):
    c, r, seed = a[:3]
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    kw, sitters, legs = {"near_gaps": GAPS}, [], []
    if DES[c] is not None:
        lf, need_foot, use_arm, on_grid = DES[c]
        offs = place_legs(pos, need, lf or 0.0, need_foot, on_grid) if lf is not None else {}
        sitters = list(offs)
        unit = {i: (o[0] / math.hypot(*o), o[1] / math.hypot(*o)) for i, o in offs.items()}
        attach = [(i, o[0], o[1], LEG_R) for i, o in offs.items()]
        attach += [(i, -lf * unit[i][0], -lf * unit[i][1], tf.RF) for i in sitters]
        if sitters:
            tf.relax_groups(pos, attach, B0)
        fac_col = {}
        for i in sitters:
            p = (pos[i][0] + offs[i][0], pos[i][1] + offs[i][1])
            fac_col[len(facs)] = len(legs); hold[i] = len(facs)
            facs.append(d.Fac("pole", 1, p, None, 0.30, False, "pole"))
            legs.append(p)
        if use_arm:
            add_arms(pos, [i for i in need if hold[i] < 0], legs, facs, hold)
        if legs:
            kw["columns"] = dict(pos=legs, fac_col=fac_col, r=LEG_R, k=None, m=1.0, soft_t=LEG_SOFT_T,
                                 soft_k=LEG_SOFT_K, n_static=len(B0.panels), contact=True)
            off = [None] * n
            for i in sitters:
                off[i] = (-lf * unit[i][0], -lf * unit[i][1])
            kw["feet"] = dict(off=off, r=tf.RF)
    out = sd.simulate(pos, hold, d.Layout(c, facs, B0.panels), rng, **kw)
    sit = set(sitters)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [1 if i in sit else 0 for i in range(n)]
    out["sit_rate"] = len(sitters) / len(need) if need else 0.0
    return c, r, seed, out


def ratios(res: list, r: float, designs: tuple) -> dict:
    pick = lambda c: [person_means(q[3], GAP_MAIN) for q in res if q[0] == c and q[1] == r]
    mean = {c: {k: statistics.mean(m[k] for m in pick(c)) for k in KEYS} for c in designs}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in designs}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("MIXEDL", "MIXEDLg"):
            o = job((c, 2.0, 1))[3]
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()}, "sit_rate", round(o["sit_rate"], 2))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    sr = lambda c, r: statistics.mean(q[3]["sit_rate"] for q in res if q[0] == c and q[1] == r)
    rt, s3, s3o = {}, {}, {}
    for r in RATES:
        rt[r] = ratios(res, r, DESIGNS)
        s3[r] = win_share(rt[r], KEYS[:3])
        s3o[r] = win_share(ratios(res, r, ("B0", "HAND", "MIXEDL")), KEYS[:3])
        s4 = win_share(rt[r], KEYS)
        print(f"\n=== {r*100:.0f}% ===（B0 = 1）")
        for c in DESIGNS:
            x = rt[r][c]
            print(f"{c:7s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  立ちっぱなし {x['stand']:.3f}  腰掛け {sr(c, r):4.0%}")
        print("勝ち割合 3つ（主）       : " + "  ".join(f"{c} {s3[r][c]:5.1%}" for c in DESIGNS))
        print("勝ち割合 3つ・MIXEDLg 抜き: " + "  ".join(f"{c} {v:5.1%}" for c, v in s3o[r].items()))
        print("勝ち割合 4つ（補助）     : " + "  ".join(f"{c} {s4[c]:5.1%}" for c in DESIGNS))
    h = {"H33a": rt[2.0]["MIXEDLg"]["brace"] >= 1.5 * rt[2.0]["MIXEDL"]["brace"],
         "H33b": sr("MIXEDLg", 2.0) < sr("MIXEDL", 2.0),
         "H33c": s3[2.0]["MIXEDLg"] > s3[2.0]["HAND"],
         "H33d": s3[1.5]["HAND"] >= 0.90,
         "H33e": s3o[2.0]["MIXEDL"] > s3o[2.0]["HAND"]}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
