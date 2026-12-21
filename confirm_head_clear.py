"""PREREGISTER_head_clear.md の H27（降りてくる腕を頭に当てない）。実行: python -X utf8 -u confirm_head_clear.py [smoke]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10
import sim_dir as sd
from confirm_retract import grid
from stumble_density import perm_p

B0 = x10.B0
SEEDS = range(37000, 37020); RATES = (1.5, 2.0)
DESIGNS = {"B0": None, "G50": (0.5, 0.0), "G50h12": (0.5, 0.12), "G50h18": (0.5, 0.18), "G25h18": (0.25, 0.18)}


def near_head(pt, pos, D):
    return any(math.hypot(px - pt[0], py - pt[1]) < D for px, py in pos)


def job(a):
    c, r, seed = a
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    nb = len(B0.facs)
    if DESIGNS[c] is None:
        lay = B0
    else:
        space, D = DESIGNS[c]
        g = [f for f in grid(space) if D <= 0 or not near_head(f.a, pos, D)]
        lay = d.Layout("R", B0.facs + g, B0.panels)
    hold = d.match(pos, lay.facs)
    used = [lay.facs[h].a for h in hold if h >= nb]
    out = sd.simulate(pos, hold, lay, rng)
    out["dropped"] = len(used)
    out["hit12"] = sum(1 for p in used if near_head(p, pos, 0.12)) / len(used) if used else 0.0
    return c, r, seed, out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        for c in ("G50h18", "G25h18"):
            print(c, {k: v for k, v in job((c, 2.0, 1))[3].items() if k in ("stumble", "unheld", "dropped", "hit12")})
        sys.exit()
    with Pool(4) as pool:
        res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_head_clear.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    rel = lambda c, r, k: m(c, r, k) / m("B0", r, k)
    for r in RATES:
        print(f"\n=== brake {r*100:.0f}% ===（押される力・一番痛いは B0 比）")
        for c in DESIGNS:
            ps = perm_p(g("B0", r), g(c, r)) if c != "B0" else float("nan")
            print(f"{c:7s} よろけ {m(c, r):5.1%}（p {ps:.4f}）  降りてきた {m(c, r, 'dropped'):5.1f}本"
                  f"  頭に当たる腕 {m(c, r, 'hit12'):5.1%}  つかまれない {m(c, r, 'unheld'):5.1%}"
                  f"  押される力 {rel(c, r, 'press_top10'):.2f}  一番痛い {rel(c, r, 'pres_top10'):.2f}")
    p = {"b": perm_p(g("G50h18", 2.0), g("G50", 2.0)), "c": perm_p(g("B0", 2.0), g("G50h18", 2.0)),
         "f": perm_p(g("B0", 1.5), g("G50h12", 1.5))}
    h = {"H27a": m("G50", 2.0, "hit12") >= 0.25, "H27b": p["b"] < 0.05, "H27c": p["c"] < 0.05,
         "H27d": m("G25h18", 2.0) <= 0.03, "H27e": m("G25h18", 2.0, "unheld") <= m("G50h18", 2.0, "unheld"),
         "H27f": p["f"] < 0.05}
    print("\np: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
