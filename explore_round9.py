"""探索9（事前登録なし）：本当にぶっ飛んだ形。つかめる数（つり革＋ポール＋横棒）は176以下にそろえ、足りない分は座席前2列のつり革で埋める。
寄りかかり（lean）は数に入れない。カプセル・防波堤は寄りかかりの面を持つので、表に lean 数も出す。"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round5 as x5
import explore_round8 as x8

A = e.AISLE
BAYS = x8.BAYS
lay = x8.lay


def ngon(cx, cy, r, k):
    p = [(cx + r * math.cos(2 * math.pi * i / k), cy + r * math.sin(2 * math.pi * i / k)) for i in range(k)]
    return [(p[i], p[(i + 1) % k]) for i in range(k)]


def seg_len(poly):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in poly)


def rope_rail(poly, kind="strap", cap=None):
    """天井のロープ・手すりの網。どこでもつかめる（長さ0.45mごとに1人）。"""
    n = cap if cap is not None else max(1, int(seg_len(poly) / d.BAR_SLOT))
    return d.Fac(kind, n, poly[0][0], None, d.STRAP_REACH, True, None, poly)


def bay_xs(step, margin):
    xs = []
    for a, b in BAYS[1:-1]:
        x = a + margin
        while x <= b - margin + 1e-9:
            xs.append(x); x += step
    return xs


def designs():
    D = {}
    D["B0 今の車両"] = (d.strap_rows(x8.ROWS, 0.35) + d.seat_end_poles(), [])
    D["H12 縦ロープのカーテン（前回の勝ち）"] = lay(d.strap_rows((A,), 0.3, 0.6, d.CAR_L - 0.6))
    # X1 フラフープ：天井から水平の輪（半径0.35）を通路の真ん中に吊る。輪のどこでもつかめる
    hoops = [rope_rail(ngon(x, A, 0.35, 12), "strap", 5) for x in (0.9 + k * 1.25 for k in range(15))]
    D["X1 フラフープつり革（15個）"] = lay(d.seat_end_poles() + hoops)
    # X2 天井一面のうんてい：縦3本＋横19本の格子の手すり。つり革もポールも無し
    grid = [((0.3, y), (d.CAR_L - 0.3, y)) for y in (0.75, A, 2.05)]
    grid += [((x, 0.6), (x, 2.2)) for x in (0.5 + k * 1.03 for k in range(19))]
    D["X2 天井一面のうんてい（つり革・ポール無し）"] = ([rope_rail(grid, "bar", 176)], [])
    # X3 クモの巣：ドアとドアの間の天井に、放射状のロープ8本＋輪2重
    webs = []
    for cx in (4.85, 9.75, 14.65):
        poly = ngon(cx, A, 0.4, 12) + ngon(cx, A, 0.8, 16)
        for i in range(8):
            t = 2 * math.pi * i / 8
            ex, ey = math.cos(t), math.sin(t)
            s = min(1.6, 0.85 / abs(ey)) if abs(ey) > 1e-9 else 1.6
            poly.append(((cx, A), (cx + ex * s, A + ey * s)))
        webs.append(rope_rail(poly, "strap", 36))
    D["X3 クモの巣ロープ（3枚）"] = lay(d.seat_end_poles() + webs)
    # X4 防波堤：座席の前から通路へ、進行方向に直角の仕切り（通路の真ん中0.6mは空ける）。両面に寄りかかり
    for tag, step in (("a", 1.2), ("b", 0.6)):
        bw = []
        for x in bay_xs(step, 0.6):
            bw += [((x, 0.45), (x, 1.1)), ((x, 1.7), (x, 2.35))]
        D[f"X4{tag} 防波堤（直角の仕切り {step}mおき）"] = lay(d.seat_end_poles(), bw, d.panel_lean(bw))
    # X6 星空：ロープ176本を立つ場所に完全ランダムに吊る（座席端ポールも無し）
    rr = random.Random(99)
    stars = []
    while len(stars) < 176:
        x, y = rr.uniform(0.3, d.CAR_L - 0.3), rr.uniform(0.55, d.CAR_W - 0.55)
        if not d.in_seat(x, y):
            stars.append(d.Fac("strap", 1, (x, y)))
    D["X6 星空ロープ（176本ランダム）"] = (stars, [])
    # X7 カプセル立ち席：腰の高さの筒（半径0.26）に1人ずつ入る。筒の内側に寄りかかれる
    def capsules(pts):
        pan, ln = [], []
        for x, y in pts:
            pan += ngon(x, y, 0.26, 8)
            ln.append(d.Fac("lean", 1, (x, y), None, 0.05))
        return pan, ln
    pa, la = capsules([(x, A) for x in bay_xs(0.6, 0.35)])
    D["X7a カプセル立ち席（通路の真ん中1列）"] = lay(d.seat_end_poles(), pa, la)
    pts = [(x, y) for y in (0.82, 1.98) for x in bay_xs(0.6, 0.35)] + [(x + 0.3, A) for x in bay_xs(0.6, 0.35)[:-1]]
    pb, lb = capsules([p for p in pts if p[0] < d.CAR_L - 0.3])
    D["X7b カプセル立ち席（床一面）"] = lay(d.seat_end_poles(), pb, lb)
    # X9 伸びて手元まで来るつり革（ゴムひも、手の届く範囲0.6m）
    D["X9 ゴムひもつり革（届く範囲0.6m）"] = (
        [d.Fac("strap", 1, (x, y), None, 0.6) for x in [0.3 + k * 0.35 for k in range(54)] for y in x8.ROWS] + d.seat_end_poles(), [])
    return {k: (f + d.lean_facs(), p) for k, (f, p) in D.items()}


DES = designs()


def job(a):
    name, r, s = a
    f, p = DES[name]
    return name, r, s, d.run(d.Layout(name, f, p), r, s)


if __name__ == "__main__":
    rates = (1.5, 2.0); seeds = range(20000, 20020)
    for k, (f, p) in DES.items():
        L = d.Layout(k, f, p)
        print(f"{k}: つかめる{L.slots()}  寄りかかり{sum(x.cap for x in f if x.kind == 'lean')}  仕切り{len(p)}", flush=True)
    if "--list" in sys.argv:
        sys.exit()
    with Pool(8) as pool:
        res = pool.map(job, [(n, r, s) for n in DES for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_9.json", "w", encoding="utf-8"), ensure_ascii=False)
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（20通り） ===\nよろけ(±SE)   つかまれない  押される上位10%  3人以上と接触  形")
        rows = []
        for name in DES:
            v = [x[3] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            rows.append((m["stumble"], statistics.stdev(q["stumble"] for q in v) / 20 ** 0.5, m, name))
        for st, se, m, name in sorted(rows, key=lambda x: x[0]):
            print(f"{st:6.1%}±{se:4.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['touch3']:10.1%}  {name}")
