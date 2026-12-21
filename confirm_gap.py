"""PREREGISTER_gap.md の H44（持ち替えのすき間に揺れが来たら）。
実行: python -X utf8 -u confirm_gap.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import sim_dir as sd
import confirm_tako_grid as tg
import confirm_local as lc
import confirm_swap as cs
from confirm_fatigue3 import person_means, GAPS, GAP_MAIN

RATES = (1.5, 1.75, 2.0)
SEEDS_A = range(53000, 53100); SEEDS_D = range(53000, 53020)
DESIGNS = ("CENTRAL", "PULL", "SWAP2", "MID")
OUT = "RESULTS_gap.json"


def plan(pos: list, rest: list, seed: int) -> tuple:
    """(腕の一覧, PULL の割り当て {人: 腕}, SWAP2 の割り当て {人: 腕})。confirm_swap.job と同じ手順。"""
    arms = lc.free_arms(pos)
    pul = lc.pull(pos, rest, arms, seed)
    can = cs.reach_lists(pos, rest, arms)
    p_mine = {i: k for i, k in zip(rest, pul) if k >= 0}
    mine = dict(p_mine)
    owner = {k: i for i, k in mine.items()}
    lost = [i for i, k in zip(rest, pul) if k < 0]
    random.Random(seed + cs.SWAP_SALT).shuffle(lost)
    for u in lost:
        cs.augment(u, can, owner, mine, 2, {u})
    assert len(set(mine.values())) == len(mine) and all(k in can[i] for i, k in mine.items())
    assert all(i in mine for i in p_mine)          # 譲り合いで腕を外される人はいない
    return arms, p_mine, mine


def movers(p_mine: dict, mine: dict) -> list:
    return [i for i, k in p_mine.items() if mine[i] != k]


def count(a: tuple) -> tuple:
    r, seed = a
    _, n, pos, facs, hold, rest = lc.setup(r, seed)
    _, p_mine, mine = plan(pos, rest, seed)
    return r, seed, {"movers": len(movers(p_mine, mine)), "rescued": len(mine) - len(p_mine), "n": n}


def dyn(a: tuple) -> tuple:
    c, r, seed = a
    rng, n, pos, facs, hold, rest = lc.setup(r, seed)
    if c == "CENTRAL":
        tg.add_arms(pos, rest, [], facs, hold)
    else:
        arms, p_mine, mine = plan(pos, rest, seed)
        base = len(facs); facs += arms
        use = mine if c == "SWAP2" else p_mine
        gone = set(movers(p_mine, mine)) if c == "MID" else set()
        for i, k in use.items():
            if i not in gone:
                hold[i] = base + k
    out = sd.simulate(pos, hold, d.Layout(c, facs, lc.B0.panels), rng, near_gaps=GAPS)
    out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
    out["pp"]["sit"] = [0] * n
    return c, r, seed, {"press": person_means(out, GAP_MAIN)["press"], "unheld": out["unheld"]}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        print(count((2.0, 1)))
        print("H41 の PULL と同じか:", lc.dyn(("PULL", 1.5, 1))[3], dyn(("PULL", 1.5, 1))[3])
        for c in DESIGNS:
            print(dyn((c, 2.0, 1)))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
        rc, rd = res["count"], res["dyn"]
    else:
        with Pool(4) as pool:
            rc = pool.map(count, [(r, s) for r in RATES for s in SEEDS_A])
            rd = pool.map(dyn, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS_D])
        json.dump({"count": rc, "dyn": rd}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    mc = lambda r, k: statistics.mean(q[2][k] for q in rc if q[0] == r)
    p = lambda c, r, k="press": statistics.mean(q[3][k] for q in rd if q[0] == c and q[1] == r)
    print("混雑率  移る人 / 助かる人（1両平均）   押される力 N " + " / ".join(DESIGNS) + "   つかまれない人の割合 " + " / ".join(DESIGNS))
    for r in RATES:
        print(f"{r*100:.0f}%   {mc(r,'movers'):5.2f} / {mc(r,'rescued'):5.2f}     "
              + " / ".join(f"{p(c, r):.2f}" for c in DESIGNS) + "     "
              + " / ".join(f"{p(c, r, 'unheld'):.4f}" for c in DESIGNS))
    print()
    for r in RATES:
        print(f"{r*100:.0f}%  SWAP2/CENTRAL {p('SWAP2', r)/p('CENTRAL', r):.3f}  MID/PULL {p('MID', r)/p('PULL', r):.3f}"
              f"  PULL/CENTRAL {p('PULL', r)/p('CENTRAL', r):.3f}  MID/CENTRAL {p('MID', r)/p('CENTRAL', r):.3f}")
    h = {"H44a": mc(2.0, "movers") <= 8,
         "H44b": all(p("SWAP2", r) <= 1.02 * p("CENTRAL", r) for r in RATES),
         "H44c": all(p("MID", r) <= 1.05 * p("PULL", r) for r in RATES)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
