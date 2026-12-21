"""PREREGISTER_rowfinal.md の H64。列を90cmに変えた今の形（net_shape の標準）で、今の固さ（1.278mm）で155cmを回し直す。
python confirm_rowfinal.py check で回す前の確かめ（固さ1.83mmで探索 R90 と同じ値か）。"""
import sys, json, statistics as S
import car_dyn as d, net_shape as NS, confirm_tip as T62
from confirm_grip import ci
from resume_pool import run, load
from pathlib import Path
assert NS.ROWS == (.9, 1.4, 1.9), NS.ROWS
T62.K = 64/.001278                                       # 子プロセスでもここが読まれる
OLD = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}
H63 = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tipfinal_part.jsonl")).items()}
EXP = json.load(open("EXPLORE_rowshift_force.json"))
def job(a): return T62.job(a)
if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        T62.K = 64/.00183; o = T62.job(["N155", 1.5, 80000]); e = EXP["R90_1.5_80000"]; print("探索と同じ", o["top"] == e["top"], o["top"], e["top"]); sys.exit()
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [["N155", r, s] for s in SEEDS for r in RS]; R = run(job, jobs, "RESULTS_rowfinal_part.jsonl")
    if not R: sys.exit()
    NEW = {tuple(j): o for j, o in zip(jobs, R)}; ex = lambda r, s: EXP[f"R90_{r}_{s}"]
    m = lambda D, c, r, k: S.mean(D[c, r, s][k] for s in SEEDS); now = lambda r, k: m(OLD, "NOW", r, k)
    pct = lambda get, r, k: [100*x/now(r, k) for x in ci([get(s)[k]-OLD["NOW", r, s][k] for s in SEEDS])]
    V = {"Y1": True, "Y2": True, "Y3": True, "Y4": True}
    for r in RS:
        print(f"\n{round(r*d.CAP)}人（今のつり革：つかまれない {now(r, 'unheld'):.1f}%、155cm未満 {now(r, 'short'):.0f}%）")
        for n, k in (("平均", "press"), ("上位1割", "top")):
            h, e, b = pct(lambda s: H63["N155", r, s], r, k), pct(lambda s: ex(r, s), r, k), pct(lambda s: NEW["N155", r, s], r, k)
            print(f"  {n}：H63（前の列）{h[0]:+.1f}%（{h[1]:+.1f}〜{h[2]:+.1f}） ／ 探索 R90 {e[0]:+.1f}% ／ 今の形 {b[0]:+.1f}%（{b[1]:+.1f}〜{b[2]:+.1f}）")
            V["Y2"] &= abs(b[0]-e[0]) <= 3; V["Y3"] &= b[0] <= -10 and b[2] < 0
            if k == "top" and r == 1.75: V["Y4"] &= b[0] > h[0]
        for k in ("unheld", "short"):
            w = m(NEW, "N155", r, k); print(f"  {k}：H63 {m(H63, 'N155', r, k):.1f}% ／ 今の形 {w:.1f}%"); V["Y1"] &= all(abs(ex(r, s)[k]-NEW["N155", r, s][k]) < 1e-9 for s in SEEDS)
        V["Y3"] &= m(NEW, "N155", r, "unheld") <= 10 and m(NEW, "N155", r, "short") <= now(r, "short")
    print(); [print(k, "当たり" if v else "外れ") for k, v in V.items()]
