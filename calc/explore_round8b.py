"""探索8b：天井クッション（サンドバッグ）を、寄りかかりも数に入れて176にそろえた版（H6f）。"""
import statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round8 as x8

sb = [d.Fac("lean", 2, (x, x8.A), None, 0.30) for x in [0.6 + k * 0.6 for k in range(32)]]
used = 64 + sum(f.cap for f in d.seat_end_poles())
facs = d.seat_end_poles() + sb + d.strap_rows(x8.ROWS, (d.CAR_L - 0.6) / ((176 - used) // 2 - 1))
x8.DES["H6f クッション（数そろえ）"] = (facs + d.lean_facs(), [])

if __name__ == "__main__":
    print("つかめる＋クッション", sum(f.cap for f in facs))
    with Pool(8) as p:
        res = p.map(x8.job, [("H6f クッション（数そろえ）", r, s) for r in (1.5, 2.0) for s in range(20000, 20020)])
    for r in (1.5, 2.0):
        v = [q[3] for q in res if q[1] == r]
        print(r, {k: round(statistics.mean(q[k] for q in v), 3) for k in ("stumble", "unheld", "press_top10", "touch3")})

# H6g：座席端ポールの代わりにクッション（L3 と同じ入れ替え方）
facs_g = sb + d.strap_rows(x8.ROWS, (d.CAR_L - 0.6) / 55)
x8.DES["H6g クッション（座席端ポールと入れ替え）"] = (facs_g + d.lean_facs(), [])
if __name__ == "__main__":
    print("H6g 数", sum(f.cap for f in facs_g))
    with Pool(8) as p:
        res = p.map(x8.job, [("H6g クッション（座席端ポールと入れ替え）", r, s) for r in (1.5, 2.0) for s in range(20000, 20020)])
    for r in (1.5, 2.0):
        v = [q[3] for q in res if q[1] == r]
        print(r, {k: round(statistics.mean(q[k] for q in v), 3) for k in ("stumble", "unheld", "press_top10", "touch3")})
