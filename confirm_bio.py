"""PREREGISTER_bio.md の H28（生き物をまねた持ち手）。実行: python -X utf8 -u confirm_bio.py [smoke]"""
import json, math, random, statistics, sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10
import sim_dir as sd
from confirm_retract import grid
from stumble_density import perm_p

B0 = x10.B0
SEEDS = range(38000, 38020); RATES = (1.5, 2.0); D_HEAD = 0.18
PHI = (math.sqrt(5) - 1) / 2


def arm(x, y):
    return d.Fac("strap", 1, (x, y), None, d.STRAP_REACH, False)


def hex_pts(s):
    out, sy, row = [], s * math.sqrt(3) / 2, 0
    y = sy / 2
    while y < d.CAR_W:
        x = s / 2 + (s / 2 if row % 2 else 0.0)
        while x < d.CAR_L:
            out.append((x, y)); x += s
        y += sy; row += 1
    return out


N_SQ = len(grid(0.5))
S_HEX = min((0.45 + 0.001 * k for k in range(151)), key=lambda s: abs(len(hex_pts(s)) - N_SQ))
HEX = [arm(x, y) for x, y in hex_pts(S_HEX)]
SUN = [arm((k + 0.5) * d.CAR_L / N_SQ, ((k * PHI) % 1.0) * d.CAR_W) for k in range(N_SQ)]


def bird(f):
    return replace(f, lim_kind="pole") if f.kind == "strap" else f


def gecko(f):
    return replace(f, lim_kind="pole", reach=0.35) if f.kind == "lean" else f


DESIGNS = {
    "B0": dict(base=lambda f: f, arms=None),
    "BIRD": dict(base=bird, arms=None),
    "GECKO": dict(base=gecko, arms=None),
    "SQ50h18": dict(base=lambda f: f, arms=lambda: grid(0.5)),
    "HEXh18": dict(base=lambda f: f, arms=lambda: HEX),
    "SUNh18": dict(base=lambda f: f, arms=lambda: SUN),
    "SQ25h18": dict(base=lambda f: f, arms=lambda: grid(0.25)),
    "MIX": dict(base=lambda f: gecko(bird(f)), arms=lambda: [bird(f) for f in HEX]),
}


def free(f, pos):
    return all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)


def job(a):
    c, r, seed = a
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    spec = DESIGNS[c]
    facs = [spec["base"](f) for f in B0.facs]
    nb = len(facs)
    if spec["arms"] is not None:
        facs += [f for f in spec["arms"]() if free(f, pos)]
    lay = d.Layout(c, facs, B0.panels)
    hold = d.match(pos, lay.facs)
    out = sd.simulate(pos, hold, lay, rng)
    out["dropped"] = sum(1 for h in hold if h >= nb)
    out["wall"] = sum(1 for h in hold if 0 <= h < nb and facs[h].kind == "lean")
    return c, r, seed, out


if __name__ == "__main__":
    print(f"腕の本数：正方 {N_SQ}、六角 {len(HEX)}（間隔 {S_HEX:.3f}m）、ひまわり {len(SUN)}、25cm {len(grid(0.25))}")
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        for c in ("BIRD", "GECKO", "HEXh18", "SUNh18", "MIX"):
            o = job((c, 2.0, 1))[3]
            print(c, {k: round(v, 3) for k, v in o.items() if k in ("stumble", "unheld", "dropped", "wall")})
        sys.exit()
    with Pool(4) as pool:
        res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_bio.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    rel = lambda c, r, k: m(c, r, k) / m("B0", r, k)
    for r in RATES:
        print(f"\n=== brake {r*100:.0f}% ===（押される力・一番痛いは B0 比）")
        for c in DESIGNS:
            ps = perm_p(g("B0", r), g(c, r)) if c != "B0" else float("nan")
            print(f"{c:8s} よろけ {m(c, r):5.1%}（p {ps:.4f}）  降りてきた {m(c, r, 'dropped'):5.1f}本"
                  f"  壁をつかむ {m(c, r, 'wall'):4.1f}人  つかまれない {m(c, r, 'unheld'):5.1%}"
                  f"  押される力 {rel(c, r, 'press_top10'):.2f}  一番痛い {rel(c, r, 'pres_top10'):.2f}")
    p = {"a": perm_p(g("B0", 2.0), g("BIRD", 2.0)), "c": perm_p(g("SQ50h18", 2.0), g("HEXh18", 2.0)),
         "f": perm_p(g("B0", 1.5), g("BIRD", 1.5))}
    M = lambda c: m(c, 2.0)
    h = {"H28a": p["a"] < 0.05, "H28b": 0.0 < M("B0") - M("GECKO") < 0.02, "H28c": p["c"] < 0.05,
         "H28d": M("HEXh18") <= M("SUNh18") and M("HEXh18") <= M("SQ50h18"), "H28e": M("MIX") <= 0.03,
         "H28f": p["f"] < 0.05}
    print("\np: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
