"""探索5（事前登録なし）：L3 ポールの森が効く理由の切り分け＋ぶっ飛んだ形の追加。緩めた（重なりを解いた）モデル。"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e

A = e.AISLE
def line(n, y, cap=4, x0=0.9, x1=d.CAR_L - 0.9, skip_doors=False, **kw):
    xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
    if skip_doors:
        xs = [x for x in xs if all(abs(x - dd) > 0.8 for dd in d.DOORS)]
    return [d.pole(x, y, cap, **kw) for x in xs]

def lays():
    lean = d.lean_facs(); seatp = d.seat_end_poles()
    L = {}
    L["B0 基準（座席前つり革2列＋座席端ポール）"] = d.strap_rows((0.75, 2.05), 0.35) + seatp
    L["D1 座席端ポールを無くして、つり革を密に（2列）"] = e.fill_straps([], (0.75, 2.05))
    L["L3 通路の真ん中にポールの森16本"] = e.fill_straps(line(16, A), (0.75, 2.05))
    L["L3d 通路の真ん中につり革64本"] = e.fill_straps(d.strap_rows((A,), (d.CAR_L - 1.8) / 63, 0.9, d.CAR_L - 0.9), (0.75, 2.05))
    L["W2 森を2列の互い違い（16本）"] = e.fill_straps([p for i, p in enumerate(line(16, 0))] and
        [d.pole(0.9 + i * (d.CAR_L - 1.8) / 15, 1.15 if i % 2 else 1.65, 4) for i in range(16)], (0.75, 2.05))
    L["W4 森・ドアの前だけ空ける"] = e.fill_straps(line(20, A, skip_doors=True), (0.75, 2.05))
    L["W5 つり革ゼロ・全部ポール（通路3列）"] = line(15, 0.95, 4) + line(14, A, 4) + line(15, 1.85, 4)
    L["W6 森＋ポールに大きな輪（1本6人・手が届く0.55m）"] = e.fill_straps(line(11, A, 6, reach=0.55), (0.75, 2.05))
    L["U1 基準＋森16本（数を増やす）"] = d.strap_rows((0.75, 2.05), 0.35) + seatp + line(16, A)
    L["U2 天井一面つり革4列＋森16本（数を最大に）"] = d.strap_rows((0.75, 1.18, 1.62, 2.05), 0.35) + seatp + line(16, A)
    return {k: v + lean for k, v in L.items()}

LAYS = lays()
def job(a):
    name, r, s = a
    return name, r, s, d.run(d.Layout(name, LAYS[name]), r, s)

if __name__ == "__main__":
    rates = [1.5, 2.0]; seeds = range(20000, 20020)
    for k, v in LAYS.items():
        print(f"{k}: 容量{d.Layout(k, v).slots()}", flush=True)
    with Pool(8) as p:
        res = p.map(job, [(n, r, s) for n in LAYS for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_5.json", "w", encoding="utf-8"), ensure_ascii=False)
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（20通り） ===\nよろけ(±SE)   支えなし  つかまれない  押される上位10%  3人以上と接触  レイアウト")
        rows = []
        for name in LAYS:
            v = [x[3] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            se = statistics.stdev(q["stumble"] for q in v) / len(v) ** 0.5
            rows.append((m["stumble"], se, m, name))
        for st, se, m, name in sorted(rows, key=lambda x: x[0]):
            print(f"{st:6.1%}±{se:4.1%} {m['stumble_free']:8.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['touch3']:10.1%}  {name}")
