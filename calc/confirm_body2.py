"""PREREGISTER_body2.md の H42（s² × 混雑率でそろうかを別の体格で確かめる）。
実行: python -X utf8 -u confirm_body2.py [judge]"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import confirm_body as cb

SEEDS = range(50000, 50020)
PLAN = {0.95: (1.5, 1.75, 2.0), 1.05: (1.25, 1.5, 1.75)}
OUT = "RESULTS_body2.json"


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(cb.job, [(c, r, s, sd) for s, rs in PLAN.items() for c in cb.DESIGNS for r in rs for sd in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    top = {}
    for s, rs in PLAN.items():
        print(f"\n##### s={s} #####")
        for r in rs:
            rt, ws, mean = cb.table(res, r, s)
            top[(s, r)] = max(ws, key=ws.get)
            print(f"{r*100:.0f}%（日本の体に直すと {s*s*r*100:.0f}%）  一番 {top[(s, r)]:6s}  "
                  + "  ".join(f"{c} {ws[c]:5.1%}" for c in cb.DESIGNS)
                  + f"  | B0 押される力 {mean['B0']['press']:.1f} N  押される力比 "
                  + " ".join(f"{c} {rt[c]['press']:.3f}" for c in cb.DESIGNS[1:]))
    h = {"H42a": top[(0.95, 1.75)] != "FIRE2L", "H42b": top[(0.95, 2.0)] == "FIRE2L",
         "H42c": top[(1.05, 1.75)] == "FIRE2L", "H42d": top[(1.05, 1.25)] != "FIRE2L"}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
    print("（予想しない）s=1.05・150% の一番:", top[(1.05, 1.5)])


if __name__ == "__main__":
    main()
