"""PREREGISTER_force.md の H59。"""
import sys, statistics as S
import car_dyn as d, confirm_hang as G, diag_force as F, confirm_height as H
from confirm_grip import ci
from resume_pool import run
SEEDS = range(78000, 78012); LINE0, NB0 = H.LINE, H.NB
def job(a):
    if a[0] != "NOW": return F.job(a)
    H.LINE, H.NB = LINE0, NB0; return G.job([*a, 100])
if __name__ == "__main__":
    jobs = [[c, r, s] for s in SEEDS for r in (1.5, 1.75) for c in ("NOW", "E110", "E110S")]; out = run(job, jobs, "RESULTS_force_part.jsonl")
    if not out: sys.exit()
    R = {tuple(j): o for j, o in zip(jobs, out)}; m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS); q = lambda c, r, k: [100*x/m("NOW", r, k) for x in ci([R[c, r, s][k]-R["NOW", r, s][k] for s in SEEDS])]
    for r in (1.5, 1.75):
        print(f"\n{round(r*d.CAP)}人 今：平均 {m('NOW', r, 'press'):.1f}N 上位1割 {m('NOW', r, 'top'):.1f}N つかまれない {m('NOW', r, 'unheld'):.1f}%")
        for c in ("E110", "E110S"): print(c, " ｜ ".join("{} {:.1f} {:+.1f}%（{:+.1f}〜{:+.1f}）".format(n, m(c, r, k), *q(c, r, k)) for n, k in (("平均", "press"), ("上位1割", "top"), ("体のずれ", "move"))), f"｜ つかまれない {m(c, r, 'unheld'):.1f}%")
    ok = lambda r, k, lim: q("E110", r, k)[0] <= -lim and q("E110", r, k)[2] < 0
    V = {"V1": ok(1.5, "press", 15), "V2": ok(1.5, "top", 10), "V3": ok(1.75, "press", 10) and ok(1.75, "top", 10), "V4": all(q("E110S", r, "top")[0] > q("E110", r, "top")[0]/2 for r in (1.5, 1.75))}
    print(); [print(k, "当たり" if v else "外れ") for k, v in V.items()]
