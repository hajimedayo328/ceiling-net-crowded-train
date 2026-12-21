"""H30 の MIXEDF（場所があれば腰掛け、無ければ腕）の配置を書き出す（立体図用）。
実行（計算フォルダの python で）: python -X utf8 viz/export_tako.py 1.5 viz/tako_150.json [seed]"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import car_dyn as d
from confirm_retract import grid
from confirm_tako_feet import B0, leg_dir, relax_groups, LEG_R, RF, D_HEAD

LF = 0.22


def export(rate, seed):
    rng = random.Random(seed)
    n = round(rate * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    facs = list(B0.facs)
    hold = d.match(pos, facs)
    need = [i for i, h in enumerate(hold) if h < 0]
    sitters, dirs, legs0 = [], {}, []
    for i in need:
        u = leg_dir(i, pos, legs0, LF, True)
        if u is not None:
            sitters.append(i); dirs[i] = u
            legs0.append((pos[i][0] + (d.R + LEG_R) * u[0], pos[i][1] + (d.R + LEG_R) * u[1]))
    attach = [(i, (d.R + LEG_R) * dirs[i][0], (d.R + LEG_R) * dirs[i][1], LEG_R) for i in sitters]
    attach += [(i, -LF * dirs[i][0], -LF * dirs[i][1], RF) for i in sitters]
    if sitters:
        relax_groups(pos, attach, B0)
    kind = [facs[h].kind if h >= 0 else "none" for h in hold]
    xy = [list(facs[h].a) if h >= 0 else None for h in hold]
    foot = [None] * n
    legs = []
    for i in sitters:
        p = [pos[i][0] + (d.R + LEG_R) * dirs[i][0], pos[i][1] + (d.R + LEG_R) * dirs[i][1]]
        kind[i] = "leg"; xy[i] = p; foot[i] = [pos[i][0] - LF * dirs[i][0], pos[i][1] - LF * dirs[i][1]]
        legs.append(p)
    rest = [i for i in need if kind[i] == "none"]
    arms = [f for f in grid(0.25) if all(math.hypot(px - f.a[0], py - f.a[1]) >= D_HEAD for px, py in pos)
            and all(math.hypot(lx - f.a[0], ly - f.a[1]) >= LEG_R + 0.03 for lx, ly in legs)]
    sub = d.match([pos[i] for i in rest], arms)
    for i, h in zip(rest, sub):
        if h >= 0:
            kind[i] = "arm"; xy[i] = list(arms[h].a)
    return dict(CAR_L=d.CAR_L, CAR_W=d.CAR_W, SEAT_D=d.SEAT_D, SEATS=[list(s) for s in d.SEATS], DOORS=list(d.DOORS),
                R=d.R, people=[list(p) for p in pos], hold_kind=kind, hold_xy=xy, foot=foot,
                grid=[list(f.a) for f in grid(0.25)],
                straps=[list(f.a) for f in B0.facs if f.kind == "strap"],
                poles=[list(f.a) for f in B0.facs if f.kind == "pole" and f.obstacle], rate=rate, seed=seed)


if __name__ == "__main__":
    S = export(float(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 40000)
    json.dump(S, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    k = S["hold_kind"]
    print(sys.argv[2], "立つ人", len(k), {t: k.count(t) for t in sorted(set(k))})
