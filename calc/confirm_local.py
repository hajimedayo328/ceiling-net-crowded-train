"""PREREGISTER_local.md の H41（カメラなしで腕ごとに決める割り当て）。
実行: python -X utf8 -u confirm_local.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
from confirm_retract import grid
from confirm_tako_hip import D_HEAD
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

B0 = tg.B0
RATES = (1.25, 1.5, 1.75, 2.0)
SEEDS_A = range(51000, 51100); SEEDS_D = range(51000, 51020)
ORDER_SALT = 999
OUT = "RESULTS_local.json"


def free_arms(pos: list) -> list:
    """頭の真上を避けた 25cm 格子の腕（confirm_tako_grid.add_arms と同じ条件、タコの足なし）。"""
    return [f for f in grid(0.25) if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)]


def pull(pos: list, rest: list, arms: list, seed: int) -> list:
    """ヒトデ型：rest の人がくじの順に、届く範囲で一番近い空いている腕を引く。人ごとの腕の番号（-1＝無し）。"""
    order = rest[:]
    random.Random(seed + ORDER_SALT).shuffle(order)
    used, got = set(), {}
    for i in order:
        x, y = pos[i]
        best, bd = -1, 9.0
        for k, f in enumerate(arms):
            if k in used or abs(f.a[0] - x) > f.reach or abs(f.a[1] - y) > f.reach:
                continue
            dd = math.hypot(f.a[0] - x, f.a[1] - y)
            if dd <= f.reach and dd < bd:
                best, bd = k, dd
        if best >= 0:
            used.add(best); got[i] = best
    return [got.get(i, -1) for i in rest]


def setup(r: float, seed: int) -> tuple:
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    rest = [i for i, h in enumerate(hold) if h < 0]
    return rng, n, pos, facs, hold, rest


def assign(a: tuple) -> tuple:
    """割り当てだけ。{方式: (つかまれない人の割合, 降りた腕の本数)}。"""
    r, seed = a
    _, n, pos, facs, hold, rest = setup(r, seed)
    arms = free_arms(pos)
    cen = d.match([pos[i] for i in rest], arms)
    pul = pull(pos, rest, arms, seed)
    near = [f for f in arms if any(f.near(x, y) for x, y in pos)]
    nsub = d.match([pos[i] for i in rest], near)
    left = lambda sub: (len(rest) - sum(1 for h in sub if h >= 0)) / n
    return r, seed, {"CENTRAL": (left(cen), sum(1 for h in cen if h >= 0)),
                     "PULL": (left(pul), sum(1 for h in pul if h >= 0)),
                     "NEAR": (left(nsub), len(near)), "B0": (len(rest) / n, 0)}


def dyn(a: tuple) -> tuple:
    """揺れ（ブレーキ1回）まで。CENTRAL は HAND と同じ中身。"""
    c, r, seed = a
    rng, n, pos, facs, hold, rest = setup(r, seed)
    if c == "CENTRAL":
        tg.add_arms(pos, rest, [], facs, hold)
    else:
        arms = free_arms(pos)
        base = len(facs); facs += arms
        for i, k in zip(rest, pull(pos, rest, arms, seed)):
            if k >= 0:
                hold[i] = base + k
    out = sd.simulate(pos, hold, d.Layout(c, facs, B0.panels), rng, near_gaps=GAPS)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    return c, r, seed, {"press": person_means(out, GAP_MAIN)["press"], "unheld": out["unheld"]}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        print(assign((1.5, 1)))
        import confirm_bio2 as b2
        ref = person_means(b2.job(("HAND", 1.5, 1))[3], GAP_MAIN)["press"]
        print(dyn(("CENTRAL", 1.5, 1)), "HAND の押される力", ref, dyn(("PULL", 1.5, 1)))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
        ra, rd = res["assign"], res["dyn"]
    else:
        with Pool(4) as pool:
            ra = pool.map(assign, [(r, s) for r in RATES for s in SEEDS_A])
            rd = pool.map(dyn, [(c, r, s) for c in ("CENTRAL", "PULL") for r in RATES for s in SEEDS_D])
        json.dump({"assign": ra, "dyn": rd}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    m = lambda r, k, j: statistics.mean(q[2][k][j] for q in ra if q[0] == r)
    p = lambda c, r: statistics.mean(q[3]["press"] for q in rd if q[0] == c and q[1] == r)
    print("混雑率  つかまれない人の割合（B0 / CENTRAL / PULL / NEAR）   降りた腕の本数（CENTRAL / PULL / NEAR）   押される力 N（CENTRAL / PULL）")
    for r in RATES:
        print(f"{r*100:.0f}%   {m(r,'B0',0):.3f} / {m(r,'CENTRAL',0):.4f} / {m(r,'PULL',0):.4f} / {m(r,'NEAR',0):.4f}"
              f"     {m(r,'CENTRAL',1):6.1f} / {m(r,'PULL',1):6.1f} / {m(r,'NEAR',1):6.1f}"
              f"     {p('CENTRAL', r):.2f} / {p('PULL', r):.2f}（{p('PULL', r)/p('CENTRAL', r):.3f} 倍）")
    worst = max(q[2]["PULL"][0] - q[2]["CENTRAL"][0] for q in ra)
    print(f"PULL と CENTRAL の差が一番大きかった回：{worst:.4f}（割合）")
    h = {"H41a": all(m(r, "PULL", 0) - m(r, "CENTRAL", 0) <= 0.01 for r in RATES),
         "H41b": m(1.5, "NEAR", 1) >= 3 * m(1.5, "CENTRAL", 1),
         "H41c": all(p("PULL", r) <= 1.03 * p("CENTRAL", r) for r in RATES)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
