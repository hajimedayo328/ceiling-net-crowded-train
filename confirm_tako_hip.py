"""PREREGISTER_tako_hip.md の H29（座れて、つかまれるタコの足）。実行: python -X utf8 -u confirm_tako_hip.py [smoke]"""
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
d.LIM["hip"] = 0.35                      # HIP35 だけが使う（根拠なしの上乗せ）
SEEDS = range(39000, 39020); RATES = (1.0, 1.25, 1.5, 1.75, 2.0)
LEG_R, LEG_GAP, LEG_SOFT_T, LEG_SOFT_K = 0.05, 0.22, 0.03, 1000.0
D_HEAD = 0.18
DESIGNS = {"B0": (False, False, None), "HAND": (False, True, None), "HIP": (True, False, "pole"),
           "HIP35": (True, False, "hip"), "MIXED": (True, True, "pole")}


def leg_spot(i, pos, legs):
    """人 i の背中側で一番すいている点（すき間が無ければ None）。"""
    best, best_c = None, -1.0
    x0, y0 = pos[i]
    for k in range(16):
        t = 2 * math.pi * k / 16
        p = (x0 + (d.R + LEG_R) * math.cos(t), y0 + (d.R + LEG_R) * math.sin(t))
        if not (LEG_R <= p[1] <= d.CAR_W - LEG_R and LEG_R <= p[0] <= d.CAR_L - LEG_R):
            continue
        if any(a < p[0] < b and (p[1] < d.SEAT_D + LEG_R or p[1] > d.CAR_W - d.SEAT_D - LEG_R) for a, b in d.SEATS):
            continue
        c = min([math.hypot(px - p[0], py - p[1]) for j, (px, py) in enumerate(pos) if j != i] + [9.0])
        cl = min([math.hypot(lx - p[0], ly - p[1]) - 2 * LEG_R + LEG_GAP for lx, ly in legs] + [9.0])
        c = min(c, cl)
        if c >= LEG_GAP and c > best_c:
            best, best_c = p, c
    return best


def job(a):
    c, r, seed = a
    use_leg, use_arm, lim = DESIGNS[c]
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    legs, fac_col = [], {}
    if use_leg:
        for i in need:
            p = leg_spot(i, pos, legs)
            if p is not None:
                fac_col[len(facs)] = len(legs)
                hold[i] = len(facs)
                facs.append(d.Fac("pole", 1, p, None, 0.30, False, lim))
                legs.append(p)
    if use_arm:
        rest = [i for i in need if hold[i] < 0]
        arms = [f for f in grid(0.25) if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)
                and all(math.hypot(lx - f.a[0], ly - f.a[1]) >= LEG_R + 0.03 for lx, ly in legs)]
        sub = d.match([pos[i] for i in rest], arms)
        base = len(facs)
        facs += arms
        for i, h in zip(rest, sub):
            if h >= 0:
                hold[i] = base + h
    lay = d.Layout(c, facs, B0.panels)
    kw = {}
    if legs:
        kw["columns"] = dict(pos=legs, fac_col=fac_col, r=LEG_R, k=None, m=1.0, soft_t=LEG_SOFT_T, soft_k=LEG_SOFT_K,
                             n_static=len(B0.panels), contact=True)
    out = sd.simulate(pos, hold, lay, rng, **kw)
    out["need"] = len(need)
    out["legs"] = len(legs)
    out["arms"] = sum(1 for h in hold if h >= len(B0.facs) + len(legs))
    out["leg_rate"] = len(legs) / len(need) if need else 0.0
    return c, r, seed, out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        for c in ("HIP", "MIXED"):
            for r in (1.5, 2.0):
                o = job((c, r, 1))[3]
                print(c, r, {k: round(v, 3) for k, v in o.items() if k in ("stumble", "unheld", "need", "legs", "arms", "pres_top10")})
        sys.exit()
    with Pool(4) as pool:
        res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
    json.dump(res, open("RESULTS_tako_hip.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    rel = lambda c, r, k: m(c, r, k) / m("B0", r, k)
    for r in RATES:
        print(f"\n=== brake {r*100:.0f}% ===（押される力・一番痛いは B0 比）")
        for c in DESIGNS:
            ps = perm_p(g("B0", r), g(c, r)) if c != "B0" else float("nan")
            print(f"{c:6s} よろけ {m(c, r):5.1%}（p {ps:.4f}）  足りない {m(c, r, 'need'):5.1f}人  足 {m(c, r, 'legs'):5.1f}本"
                  f"  腕 {m(c, r, 'arms'):5.1f}本  つかまれない {m(c, r, 'unheld'):5.1%}"
                  f"  押される力 {rel(c, r, 'press_top10'):.2f}  一番痛い {rel(c, r, 'pres_top10'):.2f}")
    p = {"a": perm_p(g("B0", 1.5), g("HIP", 1.5))}
    h = {"H29a": p["a"] < 0.05,
         "H29b": m("HIP", 2.0, "leg_rate") < m("HIP", 1.5, "leg_rate"),
         "H29c": all(m("HIP", r) <= m("HAND", r) + 0.01 for r in (1.0, 1.25, 1.5)),
         "H29d": m("HIP", 2.0) >= m("HAND", 2.0) + 0.02,
         "H29e": m("HIP", 2.0, "pres_top10") > m("B0", 2.0, "pres_top10"),
         "H29f": all(m("MIXED", r) <= 0.03 for r in RATES)}
    print("\n足が降りられた割合：" + "  ".join(f"{r*100:.0f}% {m('HIP', r, 'leg_rate'):.0%}" for r in RATES))
    print("p: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
