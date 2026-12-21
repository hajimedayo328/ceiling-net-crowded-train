"""
探索（事前登録なし・結論には使わない）：つり革・ポールの形を変えたレイアウトを並べ、よろけ・つかまれない割合を比べる。
比べる条件：つかめる人数（つり革＋ポール＋横棒の容量）を基準（176）にそろえる。寄りかかり（壁・ドア）はどれも同じ。
実行: python -X utf8 explore_layouts.py [rates] [n_seeds] [seed0]
"""
from __future__ import annotations

import math
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d  # noqa: E402

BUDGET = 176
AISLE = 1.4


def fill_straps(base: list[d.Fac], ys, x0=0.3, x1=d.CAR_L - 0.3) -> list[d.Fac]:
    """基準の容量になるよう、つり革の間隔を決めて足す。"""
    used = sum(f.cap for f in base if f.kind in ("strap", "pole", "bar"))
    need = max(0, BUDGET - used)
    per_row = max(1, round(need / len(ys)))
    step = (x1 - x0) / max(1, per_row - 1)
    return base + d.strap_rows(ys, step, x0, x1)


def layouts() -> dict[str, list[d.Fac]]:
    L = {}
    lean = d.lean_facs()
    seatp = d.seat_end_poles()
    L["B0 基準（座席前2列＋座席端ポール）"] = d.strap_rows((0.75, 2.05), 0.35) + seatp
    L["L1 つり革3列（通路の真ん中にも）"] = fill_straps(seatp, (0.75, AISLE, 2.05))
    L["L2 天井一面のつり革（4列格子）"] = fill_straps(seatp, (0.75, 1.18, 1.62, 2.05))
    xs = [0.9 + i * 1.18 for i in range(16)]
    L["L3 通路の真ん中にポールの森（16本×4人）"] = fill_straps([d.pole(x, AISLE, 4) for x in xs], (0.75, 2.05))
    rows = [1.6 + i * 2.7 for i in range(7)]
    L["L4 防波堤ポール（横一列3本を7か所）"] = fill_straps([d.pole(x, y, 3) for x in rows for y in (0.95, AISLE, 1.85)], (0.75, 2.05))
    L["L5 天井に縦長の横棒（通路中央・全長）"] = fill_straps(seatp + [d.bar((0.3, AISLE), (d.CAR_L - 0.3, AISLE))], (0.75, 2.05))
    xs = [0.8 + i * 1.0 for i in range(18)]
    L["L6 はしご天井（横向きの棒18本）"] = fill_straps(seatp + [d.bar((x, 0.6), (x, 2.2)) for x in xs], (0.75, 2.05))
    xs = [1.2 + i * 1.5 for i in range(13)]
    L["L7 シャンデリア（輪っか13個×6人）"] = fill_straps(seatp + [d.Fac("strap", 6, (x, AISLE), None, 0.55) for x in xs], (0.75, 2.05))
    L["L8 ドア前に三つ又ポール（6人）"] = fill_straps(seatp + [d.pole(x, AISLE, 6, 0.5) for x in d.DOORS], (0.75, 2.05))
    zz = []
    x, k = 0.3, 0
    while x <= d.CAR_L - 0.3:
        zz += [d.Fac("strap", 1, (x, 0.75 + (0.3 if k % 2 else 0.0))), d.Fac("strap", 1, (x, 2.05 - (0.3 if k % 2 else 0.0)))]
        x += 0.35
        k += 1
    L["L9 ジグザグのつり革（座席前と通路寄りを交互）"] = zz + seatp
    return {k: v + lean for k, v in L.items()}


def job(args):
    name, rate, seed = args
    lay = d.Layout(name, LAYS[name])
    return name, rate, d.run(lay, rate, seed)


LAYS = layouts()


def main() -> None:
    rates = [float(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["1.5", "2.0"])]
    ns = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    s0 = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
    for name, facs in LAYS.items():
        lay = d.Layout(name, facs)
        print(f"{name}: 容量{lay.slots()}  つり革{sum(f.cap for f in facs if f.kind == 'strap')}  ポール{sum(f.cap for f in facs if f.kind == 'pole')}  横棒{sum(f.cap for f in facs if f.kind == 'bar')}", flush=True)
    tasks = [(n, r, s) for n in LAYS for r in rates for s in range(s0, s0 + ns)]
    with Pool(8) as p:
        res = p.map(job, tasks)
    for r in rates:
        print(f"\n=== 混雑率{r * 100:.0f}%（{ns}通り平均） ===")
        print("よろけ  うち支えなし  つかまれない  押される力上位10%  ポールへの最大力  3人以上と接触  レイアウト")
        rows = []
        for name in LAYS:
            v = [x[2] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            rows.append((m["stumble"], name, m))
        for _, name, m in sorted(rows):
            print(f"{m['stumble']:6.1%}  {m['stumble_free']:8.1%}  {m['unheld']:10.1%}  {m['press_top10']:12.0f}N  {m['pole_peak']:12.0f}N  {m['touch3']:10.1%}  {name}")


if __name__ == "__main__":
    main()
