"""探索：ドアの先の固さを骨組みの計算の値（diag_doorframe.py、網とつながず自分の6本で天井へ：18,378 N/m）にして、H65 と同じ種（84000〜84011）で押される力を出す。"""
import json, statistics as St
from multiprocessing import Pool
import car_dyn as d, confirm_doortip as X
from confirm_grip import ci
KD = 18378.
def force(a):
    r, s = a; X.K4 = KD; return X.force(("D1W_SOFT", r, s))
if __name__ == "__main__":
    jobs = [(r, s) for r in X.RS for s in X.SEEDS]
    with Pool(4) as p: R = p.map(force, jobs)
    M = dict(zip(jobs, R)); Rd = json.load(open("RESULTS_doortip.json"))["force"]; g = lambda c, r, s: Rd[f"{c}_{r}_{s}"]
    for r in X.RS:
        now = lambda k: St.mean(g("NOW", r, s)[k] for s in X.SEEDS); row = []
        for k in ("press", "top"):
            a_ = [100*v/now(k) for v in ci([M[r, s][k]-g("NOW", r, s)[k] for s in X.SEEDS])]; b_ = [100*v/now(k) for v in ci([M[r, s][k]-g("NET", r, s)[k] for s in X.SEEDS])]
            row.append(f"{'平均' if k == 'press' else '上位1割'} {a_[0]:+.1f}%（{a_[1]:+.1f}〜{a_[2]:+.1f}）網との差 {b_[0]:+.1f}%（{b_[1]:+.1f}〜{b_[2]:+.1f}）")
        print(f"{round(r*d.CAP)}人 ドアの先 {KD:,.0f} N/m：" + " ｜ ".join(row), flush=True)
