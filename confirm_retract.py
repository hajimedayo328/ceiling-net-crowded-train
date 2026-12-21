"""PREREGISTER_retract_curve.md の H18。実行: python -X utf8 confirm_retract.py"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10
import sim_dir as sd

B0 = x10.B0
SEEDS = range(28000, 28020); RATES = (1.5, 2.0); SPACES = (None, 0.3, 0.5, 0.7)


def grid(s):
    out, x = [], s / 2
    while x < d.CAR_L:
        y = s / 2
        while y < d.CAR_W:
            out.append(d.Fac("strap", 1, (x, y), None, d.STRAP_REACH, False))
            y += s
        x += s
    return out


def job(a):
    s, r, seed = a
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    lay = B0 if s is None else d.Layout("R", B0.facs + grid(s), B0.panels)
    hold = d.match(pos, lay.facs)
    out = sd.simulate(pos, hold, lay, rng)
    out["dropped"] = sum(1 for h in hold if h >= len(B0.facs))
    return s, r, seed, out


if __name__ == "__main__":
    with Pool(4) as p:
        res = p.map(job, [(s, r, k) for s in SPACES for r in RATES for k in SEEDS])
    json.dump(res, open("RESULTS_retract.json", "w", encoding="utf-8"), ensure_ascii=False)
    m = lambda s, r, k="stumble": statistics.mean(q[3][k] for q in res if q[0] == s and q[1] == r)
    for r in RATES:
        print(f"\n=== {r*100:.0f}% ===")
        for s in SPACES:
            lab = "今の車両" if s is None else f"{s*100:.0f}cmおき（天井に{len(grid(s))}本）"
            print(f"{lab:24s} よろけ {m(s, r):6.1%}  つかまれない {m(s, r, 'unheld'):6.1%}  降りてきた {m(s, r, 'dropped'):5.1f}本  押される上位10% {m(s, r, 'press_top10'):5.0f}N")
    h = {"H18a": m(0.3, 2.0) <= 0.015, "H18b": m(0.5, 2.0) <= 0.03,
         "H18c": 0.03 < m(0.7, 2.0) <= 0.08, "H18d": m(0.5, 1.5) <= 0.015}
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
