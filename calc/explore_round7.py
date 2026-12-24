"""探索7（事前登録なし）：レールの上を動く「回るつり革」。
- ロックあり：ふだんはレールを滑って人のいる所へ動き、ブレーキ（急な減速）でその場に止まる（シートベルトの仕組みの考え方）
- ロックなし：滑ったまま。ブレーキの向き（車両の長さ方向）に走るレールでは支えにならないので、横向き（幅方向）の部分だけ支えになる
つり革の本数は基準と同じ110本。"""
import statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round5 as x5

BAYS = [(0.3, 1.75), (3.05, 6.65), (7.95, 11.55), (12.85, 16.45), (17.75, 19.2)]
Y0, Y1 = 0.75, 2.05

def rail(poly, n):
    return d.Fac("strap", n, poly[0][0], None, d.STRAP_REACH, True, None, poly)

def split(total, lens):
    raw = [total * l / sum(lens) for l in lens]
    out = [int(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: raw[i] - out[i], reverse=True)[: total - sum(out)]:
        out[i] += 1
    return out

def loops(total, lock=True, cross_every=None):
    facs, polys = [], []
    for a, b in BAYS:
        long_ = [((a, Y0), (b, Y0)), ((a, Y1), (b, Y1))]
        cross = [((a, Y0), (a, Y1)), ((b, Y0), (b, Y1))]
        if cross_every:
            k = int((b - a) / cross_every)
            cross += [((a + (b - a) * i / (k + 1), Y0), (a + (b - a) * i / (k + 1), Y1)) for i in range(1, k + 1)]
        polys.append(long_ + cross if lock else cross)
    lens = [sum(((q[1][0] - q[0][0]) ** 2 + (q[1][1] - q[0][1]) ** 2) ** 0.5 for q in p) for p in polys]
    return [rail(p, n) for p, n in zip(polys, split(total, lens))]

seatp = d.seat_end_poles()
lean = d.lean_facs()
LAYS = {
    "B0 今の車両（つり革は固定）": d.strap_rows((Y0, Y1), 0.35) + seatp,
    "L3 通路の森（固定）": e.fill_straps(x5.line(16, e.AISLE), (Y0, Y1)),
    "R1 今の2列をレールに（ロックあり）": [rail([((0.3, y), (d.CAR_L - 0.3, y))], 55) for y in (Y0, Y1)] + seatp,
    "R2 ドア間ごとの輪っかレール（ロックあり）": loops(110) + seatp,
    "R2u 輪っかレール（ロックなし）": loops(110, lock=False) + seatp,
    "R3 輪っか＋1.2mおきの横レール（ロックあり）": loops(110, cross_every=1.2) + seatp,
    "R3u 輪っか＋横レール（ロックなし）": loops(110, lock=False, cross_every=1.2) + seatp,
    "R4 輪っか＋横レール（ロックあり）＋通路の森": loops(110, cross_every=1.2) + x5.line(16, e.AISLE),
}
LAYS = {k: v + lean for k, v in LAYS.items()}

def job(a):
    name, r, s = a
    return name, r, s, d.run(d.Layout(name, LAYS[name]), r, s)

if __name__ == "__main__":
    import json
    rates = (1.5, 2.0); seeds = range(20000, 20020)
    for k, v in LAYS.items():
        print(f"{k}: 容量{d.Layout(k, v).slots()}", flush=True)
    with Pool(8) as p:
        res = p.map(job, [(n, r, s) for n in LAYS for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_7.json", "w", encoding="utf-8"), ensure_ascii=False)
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（20通り） ===\nよろけ(±SE)   つかまれない  押される上位10%  3人以上と接触  レイアウト")
        for name in LAYS:
            v = [x[3] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            se = statistics.stdev(q["stumble"] for q in v) / len(v) ** 0.5
            print(f"{m['stumble']:6.1%}±{se:4.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['touch3']:10.1%}  {name}")
