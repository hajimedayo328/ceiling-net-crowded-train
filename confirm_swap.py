"""PREREGISTER_swap.md の H43（隣どうしの譲り合いで取りこぼしが消えるか）。
実行: python -X utf8 -u confirm_swap.py [smoke|judge]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import confirm_local as lc

RATES = (1.25, 1.5, 1.75, 2.0)
SEEDS = range(52000, 52100)
SWAP_SALT = 555
RESERVED = -2
OUT = "RESULTS_swap.json"


def reach_lists(pos: list, rest: list, arms: list) -> dict:
    """人ごとに届く腕の番号（近い順）。"""
    out = {}
    for i in rest:
        x, y = pos[i]
        cand = [(math.hypot(f.a[0] - x, f.a[1] - y), k) for k, f in enumerate(arms)
                if abs(f.a[0] - x) <= f.reach and abs(f.a[1] - y) <= f.reach]
        out[i] = [k for dd, k in sorted(cand) if dd <= arms[k].reach]
    return out


def augment(u: int, can: dict, owner: dict, mine: dict, depth: int, seen: set) -> bool:
    """人 u に腕を渡せるか。空いた腕を探し、無ければ持っている人に（depth 段まで）移ってもらう。"""
    for k in can[u]:
        if k not in owner:
            owner[k] = u; mine[u] = k
            return True
    if depth == 0:
        return False
    for k in can[u]:
        v = owner[k]
        if v == RESERVED or v in seen:
            continue
        seen.add(v)
        old = mine.pop(v)
        owner[old] = RESERVED              # u に渡す予定の腕。ほかの人には空いて見せない
        can_v = {v: [q for q in can[v] if q != old]}
        if augment(v, can | can_v, owner, mine, depth - 1, seen):
            owner[old] = u; mine[u] = old
            return True
        owner[old] = v; mine[v] = old
    return False


def job(a: tuple) -> tuple:
    r, seed = a
    _, n, pos, facs, hold, rest = lc.setup(r, seed)
    arms = lc.free_arms(pos)
    cen = d.match([pos[i] for i in rest], arms)
    pul = lc.pull(pos, rest, arms, seed)
    can = reach_lists(pos, rest, arms)
    out = {"B0": len(rest) / n, "CENTRAL": (len(rest) - sum(1 for h in cen if h >= 0)) / n,
           "PULL": (len(rest) - sum(1 for h in pul if h >= 0)) / n}
    for name, depth in (("SWAP1", 1), ("SWAP2", 2)):
        mine = {i: k for i, k in zip(rest, pul) if k >= 0}
        owner = {k: i for i, k in mine.items()}
        lost = [i for i, k in zip(rest, pul) if k < 0]
        random.Random(seed + SWAP_SALT).shuffle(lost)
        for u in lost:
            augment(u, can, owner, mine, depth, {u})
        assert len(set(mine.values())) == len(mine) and all(k in can[i] for i, k in mine.items())
        assert all(owner[k] == i for i, k in mine.items()) and len(owner) == len(mine)
        out[name] = (len(rest) - len(mine)) / n
    return r, seed, out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for r in (1.75, 2.0):
            print(job((r, 1)))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(r, s) for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    m = lambda r, k: statistics.mean(q[2][k] for q in res if q[0] == r)
    names = ("B0", "CENTRAL", "PULL", "SWAP1", "SWAP2")
    print("混雑率  つかまれない人の割合 " + " / ".join(names))
    for r in RATES:
        print(f"{r*100:.0f}%   " + " / ".join(f"{m(r, k):.4f}" for k in names))
    gap = lambda r, k: m(r, k) - m(r, "CENTRAL")
    h = {"H43a": all(gap(r, "SWAP1") <= 0.005 for r in RATES),
         "H43b": all(gap(r, "SWAP2") <= 0.002 for r in RATES),
         "H43c": gap(2.0, "SWAP1") <= 0.5 * gap(2.0, "PULL")}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
