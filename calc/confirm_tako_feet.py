"""PREREGISTER_tako_feet.md の H30（腰掛けると足が前に出る）。実行: python -X utf8 -u confirm_tako_feet.py [smoke]"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10
import sim_dir as sd
from confirm_retract import grid
from confirm_tako_hip import LEG_R, LEG_GAP, LEG_SOFT_T, LEG_SOFT_K, D_HEAD
from stumble_density import perm_p

B0 = x10.B0
SEEDS = range(40000, 40020); RATES = (1.25, 1.5, 1.75, 2.0)
RF, FOOT_GAP = 0.12, 0.28
# 名前: (足の出る長さ LF（None＝出ない）, 足の分のすき間も要るか, 腕を使うか)
DESIGNS = {"B0": None, "HAND": (None, False, True), "HIP": (None, False, False), "HIPF": (0.22, False, False),
           "HIPFs": (0.15, False, False), "MIXEDF": (0.22, True, True)}


def in_car(p, r):
    return r <= p[0] <= d.CAR_L - r and r <= p[1] <= d.CAR_W - r


def on_seat(p, r):
    return any(a < p[0] < b and (p[1] < d.SEAT_D + r or p[1] > d.CAR_W - d.SEAT_D - r) for a, b in d.SEATS)


def clearance(p, i, pos, legs):
    c = min([math.hypot(px - p[0], py - p[1]) for j, (px, py) in enumerate(pos) if j != i] + [9.0])
    return min([c] + [math.hypot(lx - p[0], ly - p[1]) - 2 * LEG_R + LEG_GAP for lx, ly in legs])


def leg_dir(i, pos, legs, lf, need_foot):
    """人 i のタコの足の向き（単位ベクトル）。すき間が無ければ None。"""
    best, best_c = None, -1.0
    x0, y0 = pos[i]
    for k in range(16):
        t = 2 * math.pi * k / 16
        u = (math.cos(t), math.sin(t))
        p = (x0 + (d.R + LEG_R) * u[0], y0 + (d.R + LEG_R) * u[1])
        if not in_car(p, LEG_R) or on_seat(p, LEG_R):
            continue
        c = clearance(p, i, pos, legs)
        if c < LEG_GAP:
            continue
        if need_foot:
            f = (x0 - lf * u[0], y0 - lf * u[1])
            if not in_car(f, RF) or clearance(f, i, pos, []) < FOOT_GAP:
                continue
        if c > best_c:
            best, best_c = u, c
    return best


def relax_groups(pos, attach, lay, iters=400):
    """体と、体にくっついた円（タコの足・前に出た足）をまとめて、重ならないように押し広げる。
    attach: [(持ち主, dx, dy, 半径)]。car_dyn.relax と同じく、重なりの半分ずつ両側を動かす。"""
    poles = lay.poles()
    cell = 2 * d.R
    for _ in range(iters):
        discs = [(i, x, y, d.R) for i, (x, y) in enumerate(pos)] + [(o, pos[o][0] + dx, pos[o][1] + dy, r) for o, dx, dy, r in attach]
        g = {}
        for k, (_, x, y, _) in enumerate(discs):
            g.setdefault((int(x / cell), int(y / cell)), []).append(k)
        moved = 0.0
        for (gx, gy), mem in g.items():
            near = [k for ex in (-1, 0, 1) for ey in (-1, 0, 1) for k in g.get((gx + ex, gy + ey), ())]
            for a in mem:
                oa, xa, ya, ra = discs[a]
                for b in near:
                    if b <= a:
                        continue
                    ob, xb, yb, rb = discs[b]
                    if oa == ob:
                        continue
                    dx, dy = xb - xa, yb - ya
                    dd = math.hypot(dx, dy)
                    if dd >= ra + rb:
                        continue
                    if dd == 0:
                        dx, dy, dd = 1e-3, 0.0, 1e-3
                    push = (ra + rb - dd) / 2 * 1.02
                    pos[oa][0] -= dx / dd * push; pos[oa][1] -= dy / dd * push
                    pos[ob][0] += dx / dd * push; pos[ob][1] += dy / dd * push
                    moved += push
        for o, dx, dy, r in attach:                  # くっついた円は車内に
            x, y = pos[o][0] + dx, pos[o][1] + dy
            pos[o][0] += max(0.0, r - x) - max(0.0, x - (d.CAR_L - r))
            pos[o][1] += max(0.0, r - y) - max(0.0, y - (d.CAR_W - r))
        for q in pos:
            q[0], q[1] = d.project_out(q[0], q[1], poles, lay.panels)
        if moved < 1e-4:
            break


def job(a):
    """a = (形, 混雑率, seed) か (形, 混雑率, seed, near_gaps)。near_gaps を与えると一人ずつの記録も返す（H31）。"""
    c, r, seed = a[:3]
    near_gaps = a[3] if len(a) > 3 else None
    rng = random.Random(seed)
    n = round(r * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    out_extra = dict(need=len(need), legs=0, arms=0)
    kw = {} if near_gaps is None else {"near_gaps": near_gaps}
    sitters = []
    if DESIGNS[c] is not None:
        lf, need_foot, use_arm = DESIGNS[c]
        sitters, dirs, legs0 = [], {}, []
        if c != "HAND":                              # HAND は腕だけ
            for i in need:
                u = leg_dir(i, pos, legs0, lf or 0.0, need_foot)
                if u is not None:
                    sitters.append(i); dirs[i] = u
                    legs0.append((pos[i][0] + (d.R + LEG_R) * u[0], pos[i][1] + (d.R + LEG_R) * u[1]))
        attach = [(i, (d.R + LEG_R) * dirs[i][0], (d.R + LEG_R) * dirs[i][1], LEG_R) for i in sitters]
        if lf is not None:
            attach += [(i, -lf * dirs[i][0], -lf * dirs[i][1], RF) for i in sitters]
        if sitters:
            relax_groups(pos, attach, B0)
        legs, fac_col = [], {}
        for i in sitters:
            p = (pos[i][0] + (d.R + LEG_R) * dirs[i][0], pos[i][1] + (d.R + LEG_R) * dirs[i][1])
            fac_col[len(facs)] = len(legs); hold[i] = len(facs)
            facs.append(d.Fac("pole", 1, p, None, 0.30, False, "pole"))
            legs.append(p)
        if use_arm:
            rest = [i for i in need if hold[i] < 0]
            arms = [f for f in grid(0.25) if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)
                    and all(math.hypot(lx - f.a[0], ly - f.a[1]) >= LEG_R + 0.03 for lx, ly in legs)]
            sub = d.match([pos[i] for i in rest], arms)
            base = len(facs); facs += arms
            for i, h in zip(rest, sub):
                if h >= 0:
                    hold[i] = base + h
            out_extra["arms"] = sum(1 for h in sub if h >= 0)
        out_extra["legs"] = len(legs)
        if legs:
            kw["columns"] = dict(pos=legs, fac_col=fac_col, r=LEG_R, k=None, m=1.0, soft_t=LEG_SOFT_T, soft_k=LEG_SOFT_K,
                                 n_static=len(B0.panels), contact=True)
        if lf is not None and sitters:
            off = [None] * n
            for i in sitters:
                off[i] = (-lf * dirs[i][0], -lf * dirs[i][1])
            kw["feet"] = dict(off=off, r=RF)
    lay = d.Layout(c, facs, B0.panels)
    out = sd.simulate(pos, hold, lay, rng, **kw)
    out.update(out_extra)
    if near_gaps is not None:
        sit = set(sitters)
        out["pp"]["held"] = [1 if h >= 0 else 0 for h in hold]
        out["pp"]["sit"] = [1 if i in sit else 0 for i in range(n)]
    out["sit_rate"] = out_extra["legs"] / len(need) if need else 0.0
    return c, r, seed, out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        for c in ("HIP", "HIPF", "MIXEDF"):
            for r in (1.5, 2.0):
                o = job((c, r, 1))[3]
                print(c, r, {k: round(v, 3) for k, v in o.items() if k in ("stumble", "unheld", "need", "legs", "arms", "press_top10", "pres_top10")})
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == "judge":      # 保存した結果から判定だけやり直す
        res = json.load(open("RESULTS_tako_feet.json", encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open("RESULTS_tako_feet.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = lambda c, r, k="stumble": [q[3][k] for q in res if q[0] == c and q[1] == r]
    m = lambda c, r, k="stumble": statistics.mean(g(c, r, k))
    rel = lambda c, r, k: m(c, r, k) / m("B0", r, k)
    for r in RATES:
        print(f"\n=== brake {r*100:.0f}% ===（押される力・一番痛いは B0 比）")
        for c in DESIGNS:
            ps = perm_p(g("B0", r), g(c, r)) if c != "B0" else float("nan")
            print(f"{c:6s} よろけ {m(c, r):5.1%}（p {ps:.4f}）  足りない {m(c, r, 'need'):5.1f}人  足 {m(c, r, 'legs'):5.1f}本"
                  f"  腕 {m(c, r, 'arms'):5.1f}本  つかまれない {m(c, r, 'unheld'):5.1%}"
                  f"  押される力 {rel(c, r, 'press_top10'):.2f}  一番痛い {rel(c, r, 'pres_top10'):.2f}  触れる人数 {m(c, r, 'touch_mean'):.2f}")
    p = {"a": perm_p(g("HIPF", 2.0), g("HIP", 2.0))}     # HIP が HIPF より低いか＝HIPF が高いか（初版は向きが逆だった）
    h = {"H30a": p["a"] < 0.05,
         "H30b": m("HIPF", 2.0, "press_top10") > m("HIP", 2.0, "press_top10"),
         "H30c": m("HIPF", 1.5) <= m("HAND", 1.5) + 0.01,
         "H30d": m("HIPF", 2.0) >= m("HAND", 2.0) + 0.01,
         "H30e": all(m("MIXEDF", r) <= 0.03 for r in RATES),
         "H30f": m("MIXEDF", 2.0, "sit_rate") < m("MIXEDF", 1.5, "sit_rate")}
    print("\n腰掛けられた割合（MIXEDF）：" + "  ".join(f"{r*100:.0f}% {m('MIXEDF', r, 'sit_rate'):.0%}" for r in RATES))
    print("p（HIPF が HIP より高いか）: " + "  ".join(f"{k} {v:.4f}" for k, v in p.items()))
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
