"""探索3（事前登録なし）：通路を横切る仕切り板（家畜輸送車の仕切りの考え方）で押し合いの連鎖を切れるか。"""
import statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e

def panels(xs, inner=1.1):
    out = []
    for x in xs:
        out += [((x, d.SEAT_D), (x, inner)), ((x, d.CAR_W - inner), (x, d.CAR_W - d.SEAT_D))]
    return out

X3 = [4.85, 9.75, 14.65]
X6 = [3.9, 5.8, 8.8, 10.7, 13.7, 15.6]
def lays():
    lean = d.lean_facs(); seatp = d.seat_end_poles()
    base = d.strap_rows((0.75, 2.05), 0.35) + seatp
    aisle = e.fill_straps(d.strap_rows((e.AISLE,), (d.CAR_L - 1.8) / 63, 0.9, d.CAR_L - 0.9), (0.75, 2.05))
    L = {}
    L["B0 基準"] = (base, [])
    L["L3d 通路中央つり革"] = (aisle, [])
    L["P1 基準＋仕切り3か所（寄りかかり無し）"] = (base, panels(X3))
    L["P1L 基準＋仕切り3か所（寄りかかり有り）"] = (base + d.panel_lean(panels(X3)), panels(X3))
    L["P2 基準＋仕切り6か所（寄りかかり無し）"] = (base, panels(X6))
    L["P2L 基準＋仕切り6か所（寄りかかり有り）"] = (base + d.panel_lean(panels(X6)), panels(X6))
    L["P3 通路中央つり革＋仕切り6か所（寄りかかり有り）"] = (aisle + d.panel_lean(panels(X6)), panels(X6))
    L["P4 短い仕切り6か所（座席端から0.4m）"] = (base, panels(X6, 0.85))
    return {k: (f + lean, p) for k, (f, p) in L.items()}

LAYS = lays()
def job(a):
    name, r, s = a
    f, p = LAYS[name]
    return name, r, d.run(d.Layout(name, f, p), r, s)

if __name__ == "__main__":
    rates = [1.5, 2.0]; seeds = range(20000, 20010)
    with Pool(8) as p:
        res = p.map(job, [(n, r, s) for n in LAYS for r in rates for s in seeds])
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}% ===\nよろけ  支えなし  つかまれない  押される上位10%  硬い物への最大力  レイアウト")
        for name in LAYS:
            v = [x[2] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            print(f"{m['stumble']:6.1%} {m['stumble_free']:8.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['pole_peak']:9.0f}N  {name}")
