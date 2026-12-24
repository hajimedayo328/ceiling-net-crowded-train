"""探索：ドアの前だけ網を下げない形。A＝ドアに近い列（壁から75cm）でドアの中心から75cm以内の網を抜く（110→86か所）、B＝さらに真ん中の列でドアの中心から50cm以内も抜く（→78か所）。
1) ドア1か所の乗り降り（diag_door.py と同じ手順・同じ乱数、網なし・全部ありは EXPLORE_door.json を使う）
2) 押される力・つかまれない人（H63 と同じ手順・同じ乱数・同じ固さ。網を抜いても1か所あたりの固さは変えない＝仮定）。比べる相手は RESULTS_tip_part.jsonl の NOW と RESULTS_tipfinal_part.jsonl の N155（全部あり）。"""
import sys, json, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, net_shape as NS, diag_door as D, confirm_tip as T62
from confirm_grip import ci
from resume_pool import load
from pathlib import Path
T62.K = 64/.00183; FULL = list(NS.TIPS); R_ = NS.ROWS
near = lambda t, w: min(abs(t[0]-x) for x in d.DOORS) < w
VAR = {"A": [t for t in FULL if not (t[1] in (R_[0], R_[2]) and near(t, .75))]}
VAR["B"] = [t for t in VAR["A"] if not (t[1] == R_[1] and near(t, .5))]
def use(v):
    NS.TIPS = VAR[v]; D.TIPS = np.array([t for t in VAR[v] if D.X0-.3 <= t[0] <= D.X1+.3]); D.FIELDS.clear()
def door_job(a):
    v, r, f, s, l = a; use(v); return D.run(True, r, f, s, l)
def force_job(a):
    v, r, s = a; use(v); return T62.job(["N155", r, s])
if __name__ == "__main__":
    print(f"網の数：全部 {len(FULL)}、A {len(VAR['A'])}、B {len(VAR['B'])}", flush=True)
    rates, fracs, seeds, leans = (1.5, 1.75, 2.0), (.2, .4), range(82000, 82020), (0., .06)
    jobs = [(v, r, f, s, l) for v in "AB" for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: RD = p.map(door_job, jobs)
    M = {}
    for (v, r, f, s, l), o in zip(jobs, RD): M.setdefault((v, l, r, f), []).append(o)
    OLDD = json.load(open("EXPLORE_door.json")); base = lambda c, l, r, f: OLDD[f"{c}_{l}_{r}_{f}"]
    rng = np.random.default_rng(0)
    def train(L):                                          # 40ドアの一番遅いドア（真ん中の値）
        v = np.array([x["tot"] for x in L]); return np.median(v[rng.integers(0, len(v), (20000, 40))].max(1))
    print("\n1) ドア1か所（20回）：乗り降り全体の時間の真ん中の値 秒 ／ 150秒で終わらない回 ／ 電車1本（40ドアの一番遅いドア）秒")
    print("   並び：網なし・全部あり・A・B")
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [base(0, 0., r, f), base(1, l, r, f), M["A", l, r, f], M["B", l, r, f]]
                print(f"  {r*100:.0f}%・{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in X):.1f}" for X in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in X)) for X in L) + " ／ " + "・".join(f"{train(X):.0f}" for X in L), flush=True)
    json.dump({f"{v}_{l}_{r}_{f}": o for (v, l, r, f), o in M.items()}, open("EXPLORE_doorfree.json", "w"))
    SEEDS = T62.SEEDS; RS = (1.5, 1.75); fj = [(v, r, s) for v in "AB" for r in RS for s in SEEDS]
    with Pool(4) as p: RF = p.map(force_job, fj)
    F = {k: o for k, o in zip(fj, RF)}
    OLD = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}; NEW = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tipfinal_part.jsonl")).items()}
    print("\n2) 押される力（今の車両との差、12回の平均と95%の幅）・つかまれない人・155cm未満でつかまれない人")
    for r in RS:
        now = lambda k: St.mean(OLD["NOW", r, s][k] for s in SEEDS); print(f" {round(r*d.CAP)}人（今の車両：つかまれない {now('unheld'):.1f}%、155cm未満 {now('short'):.0f}%）")
        for name, get in (("全部あり", lambda s: NEW["N155", r, s]), ("A", lambda s: F["A", r, s]), ("B", lambda s: F["B", r, s])):
            row = []
            for k in ("press", "top"):
                c = [100*x/now(k) for x in ci([get(s)[k]-OLD["NOW", r, s][k] for s in SEEDS])]; row.append(f"{c[0]:+.1f}%（{c[1]:+.1f}〜{c[2]:+.1f}）")
            print(f"  {name}：平均 {row[0]}、上位1割 {row[1]}、つかまれない {St.mean(get(s)['unheld'] for s in SEEDS):.1f}%、155cm未満 {St.mean(get(s)['short'] for s in SEEDS):.0f}%", flush=True)
    json.dump({f"{v}_{r}_{s}": o for (v, r, s), o in F.items()}, open("EXPLORE_doorfree_force.json", "w"))
