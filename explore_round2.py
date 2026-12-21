"""探索2（事前登録なし）：L3 ポールの森の効き方を分ける＋森の本数・上限なしの容量を振る。"""
import statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e

def forest(n, cap=4, **kw):
    step = (d.CAR_L - 1.8) / (n - 1)
    return [d.pole(0.9 + i * step, e.AISLE, cap, **kw) for i in range(n)]

def lays():
    lean = d.lean_facs(); seatp = d.seat_end_poles()
    L = {}
    L["B0 基準"] = d.strap_rows((0.75, 2.05), 0.35) + seatp
    L["L3 森16本"] = e.fill_straps(forest(16), (0.75, 2.05))
    L["L3a 森16本・床で押し返さない"] = e.fill_straps(forest(16, obstacle=False), (0.75, 2.05))
    L["L3b 森16本・上限をつり革と同じに"] = e.fill_straps(forest(16, lim_kind="strap"), (0.75, 2.05))
    L["L3c 森16本・押し返さない＋上限つり革"] = e.fill_straps(forest(16, obstacle=False, lim_kind="strap"), (0.75, 2.05))
    L["L3d 森の代わりに通路中央のつり革（64本）"] = e.fill_straps(d.strap_rows((e.AISLE,), (d.CAR_L - 1.8) / 63, 0.9, d.CAR_L - 0.9), (0.75, 2.05))
    for n in (8, 24):
        e.BUDGET = 176
        L[f"L3 森{n}本"] = e.fill_straps(forest(n), (0.75, 2.05))
    # 上限なし：基準に足していく
    L["U1 基準＋森16本（容量240）"] = d.strap_rows((0.75, 2.05), 0.35) + seatp + forest(16)
    L["U2 基準＋森16本＋格子2列（容量≈350）"] = d.strap_rows((0.75, 2.05), 0.35) + seatp + forest(16) + d.strap_rows((1.08, 1.72), 0.35)
    return {k: v + lean for k, v in L.items()}

LAYS = lays()
def job(a):
    name, r, s = a
    return name, r, d.run(d.Layout(name, LAYS[name]), r, s)

if __name__ == "__main__":
    rates = [1.5, 2.0]; seeds = range(20000, 20010)
    for k, v in LAYS.items():
        print(f"{k}: 容量{d.Layout(k, v).slots()}", flush=True)
    with Pool(8) as p:
        res = p.map(job, [(n, r, s) for n in LAYS for r in rates for s in seeds])
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}% ===\nよろけ  支えなし  つかまれない  押される上位10%  ポール最大  レイアウト")
        for name in LAYS:
            v = [x[2] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            print(f"{m['stumble']:6.1%} {m['stumble_free']:8.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['pole_peak']:9.0f}N  {name}")
