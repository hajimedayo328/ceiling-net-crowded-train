"""探索6（事前登録なし）：座席なし × ブレーキの立ち上げ × 通路の森。乗っている人数（混雑率×178）をそろえて比べる。
よろけは「乗っている全員（座っている人を含む）」に対する割合。座っている人はよろけない扱い。"""
import json, math, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round5 as x5

DEFAULT_SEATS = list(d.SEATS)

def wall_lean():
    out = []
    for y in (0.0, d.CAR_W):
        k = int((d.CAR_L) / d.LEAN_SLOT)
        for i in range(k):
            out.append(d.Fac("lean", 1, (i * d.CAR_L / k, y), ((i + 1) * d.CAR_L / k, y), d.LEAN_REACH))
    for x in (0.0, d.CAR_L):
        out.append(d.Fac("lean", 1, (x, 0.3), (x, 1.4), d.LEAN_REACH))
        out.append(d.Fac("lean", 1, (x, 1.4), (x, d.CAR_W - 0.3), d.LEAN_REACH))
    return out

def wall_bar():
    return [d.bar((0.3, 0.05), (d.CAR_L - 0.3, 0.05)), d.bar((0.3, d.CAR_W - 0.05), (d.CAR_L - 0.3, d.CAR_W - 0.05))]

seatp = d.seat_end_poles()
base = d.strap_rows((0.75, 2.05), 0.35) + seatp
forest = e.fill_straps(x5.line(16, e.AISLE), (0.75, 2.05))
seated_lean = d.lean_facs()
# (名前, 設備, 座席あり?, 立ち上げ秒)
CONF = [
    ("B0 今の車両", base + seated_lean, True, 0.5),
    ("L3 森", forest + seated_lean, True, 0.5),
    ("B0r 今の車両・ブレーキ1.0秒", base + seated_lean, True, 1.0),
    ("L3r 森・ブレーキ1.0秒", forest + seated_lean, True, 1.0),
    ("S1 座席なし（設備は今と同じ）", base + wall_lean(), False, 0.5),
    ("S2 座席なし＋森", forest + wall_lean(), False, 0.5),
    ("S3 座席なし＋森＋壁一面の手すり", forest + wall_lean() + wall_bar(), False, 0.5),
    ("S3r 座席なし＋森＋壁手すり・ブレーキ1.0秒", forest + wall_lean() + wall_bar(), False, 1.0),
]

def job(a):
    k, rate, seed = a
    name, facs, seated, ramp = CONF[k]
    d.SEATS = DEFAULT_SEATS if seated else []
    lay = d.Layout(name, facs)
    total = round(rate * d.CAP)
    n = total - (d.N_SEATS if seated else 0)
    rng = random.Random(seed)
    pos = d.board(n, rng, lay)
    d.relax(pos, lay)
    hold = d.match(pos, lay.facs)
    r = d.simulate(pos, hold, lay, rng, d.A_BRAKE, ramp)
    return k, rate, seed, {"st_all": r["stumble"] * n / total, "stand": n, "unheld_n": r["unheld"] * n,
                           "touch3_n": r["touch3"] * n, "press": r["press_top10"]}

if __name__ == "__main__":
    rates = (1.5, 2.0); seeds = range(20000, 20020)
    with Pool(8) as p:
        res = p.map(job, [(k, r, s) for k in range(len(CONF)) for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_6.json", "w", encoding="utf-8"))
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（乗っている{round(r*d.CAP)}人、20通り） ===")
        print("よろける人(全員中)  よろける人数  立つ人  つかまれない人数  3人以上と触れる人数  押される上位10%  条件")
        for k, c in enumerate(CONF):
            v = [q[3] for q in res if q[0] == k and q[1] == r]
            st = statistics.mean(q["st_all"] for q in v)
            se = statistics.stdev(q["st_all"] for q in v) / len(v) ** 0.5
            tot = round(r * d.CAP)
            print(f"{st:6.1%}±{se:4.1%}  {st*tot:9.1f}人  {v[0]['stand']:5d}  {statistics.mean(q['unheld_n'] for q in v):10.1f}  {statistics.mean(q['touch3_n'] for q in v):12.1f}  {statistics.mean(q['press'] for q in v):10.0f}N  {c[0]}")
