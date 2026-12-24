"""PREREGISTER_tipfinal.md の H63。H62 の155cmを最終形の固さ（1.83mm）で回し直す。"""
import sys, statistics as S
import car_dyn as d, confirm_tip as T62
from confirm_grip import ci
from resume_pool import run, load
from pathlib import Path
T62.K = 64/.00183                                         # 子プロセスでもここが読まれる
OLD = {tuple(__import__("json").loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}
def job(a): return T62.job(a)
if __name__ == "__main__":
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [["N155", r, s] for s in SEEDS for r in RS]; R = run(job, jobs, "RESULTS_tipfinal_part.jsonl")
    if not R: sys.exit()
    NEW = {tuple(j): o for j, o in zip(jobs, R)}
    m = lambda D, c, r, k: S.mean(D[c, r, s][k] for s in SEEDS)
    pct = lambda D, r, k: [100*x/m(OLD, "NOW", r, k) for x in ci([D["N155", r, s][k]-OLD["NOW", r, s][k] for s in SEEDS])]
    V = {"Y1": True, "Y2": True, "Y3": True, "Y4": True}
    for r in RS:
        print(f"\n{round(r*d.CAP)}人")
        for n, k in (("平均", "press"), ("上位1割", "top")):
            a, b = pct(OLD, r, k), pct(NEW, r, k); print(f"  {n}：H62 {a[0]:+.1f}%（{a[1]:+.1f}〜{a[2]:+.1f}） → 最終形 {b[0]:+.1f}%（{b[1]:+.1f}〜{b[2]:+.1f}）")
            V["Y2"] &= abs(b[0]-a[0]) <= 3; V["Y4"] &= b[0] <= -10 and b[2] < 0
            if k == "top": V["Y3"] &= b[0] <= a[0]
        for k in ("unheld", "short"):
            o, w = m(OLD, "N155", r, k), m(NEW, "N155", r, k); print(f"  {k}：H62 {o:.1f}% → 最終形 {w:.1f}%"); V["Y1"] &= all(abs(OLD["N155", r, s][k]-NEW["N155", r, s][k]) < 1e-9 for s in SEEDS)
        V["Y4"] &= m(NEW, "N155", r, "unheld") <= 10 and m(NEW, "N155", r, "short") <= m(OLD, "NOW", r, "short")
    print(); [print(k, "当たり" if v else "外れ") for k, v in V.items()]
