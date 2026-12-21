"""探索10（事前登録なし）：SFの設備。車両は今の車両（B0：座席前つり革2列＋座席端ポール）が土台。
- S1 呼ぶと降りてくるつり革：乗った後、立っている全員の手元につり革が現れる（数の制限なし）
- S2 自走するつり革：つり革の数は176本のまま。誰も持っていないつり革が、つかめない人の頭上へ動いていく。ブレーキ中はロック
- S3 床から生えるポール：S1 と同じく全員の手元に現れるが、縦ポール（上限0.27g、手の分）。床で押されはしないと置く
- S4 床が光って立ち位置を案内：ドアから一番近い設備ではなく、空いている設備にばらばらに案内する
- S5 慣性ダンパー：ブレーキのかけ始めを2.0秒かけてなめらかにする（ブレーキの強さ1.3m/s²は同じ）
- S6 エアバッグ服：全員が柔らかい服を着て、ぶつかったときの硬さが半分
値はすべて仮置き（UNVERIFIED）。"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round8 as x8

B0 = d.Layout("B0", d.strap_rows(x8.ROWS, 0.35) + d.seat_end_poles() + d.lean_facs())


def board_guided(n, rng, lay):
    """空いている設備にばらばらに案内する（ドアからの近さは見ない）。"""
    d.PANELS = lay.panels
    facs, poles = lay.facs, lay.poles()
    geo = [f.center() for f in facs]
    left = [f.cap for f in facs]
    pos, grid, d0 = [], {}, 2 * d.R
    for _ in range(n):
        order = [k for k in range(len(facs)) if left[k] > 0]
        rng.shuffle(order)
        spot = None
        for k in order:
            cx, cy, hx, hy = geo[k]
            for _ in range(d.TRIES):
                x, y = cx + rng.uniform(-hx, hx), cy + rng.uniform(-hy, hy)
                if facs[k].near(x, y) and d.free_spot(x, y, pos, grid, poles):
                    spot = (x, y); left[k] -= 1; break
            if spot:
                break
        while spot is None:
            x, y = rng.uniform(d.R, d.CAR_L - d.R), rng.uniform(d.R, d.CAR_W - d.R)
            if not d.in_seat(x, y):
                spot = (x, y)
        pos.append([spot[0], spot[1]])
        grid.setdefault((int(spot[0] / d0), int(spot[1] / d0)), []).append(len(pos) - 1)
    return pos


def summoned(pos, kind):
    return [d.Fac(kind, 1, (x, y), None, 0.05, False) for x, y in pos]


def smart(pos, lay):
    """持たれていないつり革を、つかめない人の頭上へ動かす（数は同じ）。"""
    hold = d.match(pos, lay.facs)
    cnt = {}
    for h in hold:
        if h >= 0:
            cnt[h] = cnt.get(h, 0) + 1
    facs, spare = [], 0
    for k, f in enumerate(lay.facs):
        if f.kind in ("strap", "pole", "bar"):
            u = cnt.get(k, 0)
            spare += f.cap - u
            if u > 0 or (f.kind == "pole" and f.obstacle):   # ポールの柱は残る（持ち手の数だけ減る）
                facs.append(d.Fac(f.kind, u, f.a, f.b, f.reach, f.obstacle, f.lim_kind, f.poly))
        else:
            facs.append(f)
    unheld = [i for i, h in enumerate(hold) if h < 0]
    facs += [d.Fac("strap", 1, tuple(pos[i]), None, 0.05, False) for i in unheld[:spare]]
    return d.Layout(lay.name, facs, lay.panels)


def run_sf(mode, rate, seed):
    rng = random.Random(seed)
    n = round(rate * d.CAP) - d.N_SEATS
    lay = B0
    pos = board_guided(n, rng, lay) if mode == "S4" else d.board(n, rng, lay)
    d.relax(pos, lay)
    if mode == "S1":
        lay = d.Layout("S1", lay.facs + summoned(pos, "strap"), lay.panels)
    elif mode == "S3":
        lay = d.Layout("S3", lay.facs + summoned(pos, "pole"), lay.panels)
    elif mode == "S2":
        lay = smart(pos, lay)
    hold = d.match(pos, lay.facs)
    if mode == "S6":
        d.K_C = 1.0e4
    ramp = 2.0 if mode == "S5" else d.RAMP
    out = d.simulate(pos, hold, lay, rng, d.A_BRAKE, ramp)
    d.K_C = 2.0e4
    return out


MODES = {
    "B0": "今の車両",
    "S1": "呼ぶと降りてくるつり革（全員）",
    "S2": "自走するつり革（176本のまま）",
    "S3": "床から生えるポール（全員）",
    "S4": "床が光って立ち位置を案内",
    "S5": "慣性ダンパー（かけ始め2秒）",
    "S6": "エアバッグ服（ぶつかりの硬さ半分）",
}


def job(a):
    m, r, s = a
    return m, r, s, run_sf(m, r, s)


if __name__ == "__main__":
    rates = (1.5, 2.0); seeds = range(20000, 20020)
    with Pool(8) as pool:
        res = pool.map(job, [(m, r, s) for m in MODES for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_10.json", "w", encoding="utf-8"), ensure_ascii=False)
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（20通り） ===\nよろけ(±SE)   つかまれない  押される上位10%  3人以上と接触  形")
        rows = []
        for mo in MODES:
            v = [x[3] for x in res if x[0] == mo and x[1] == r]
            mm = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            rows.append((mm["stumble"], statistics.stdev(q["stumble"] for q in v) / 20 ** 0.5, mm, mo))
        for st, se, mm, mo in sorted(rows, key=lambda x: x[0]):
            print(f"{st:6.1%}±{se:4.1%} {mm['unheld']:10.1%} {mm['press_top10']:12.0f}N {mm['touch3']:10.1%}  {mo} {MODES[mo]}")
