"""探索：一番押される1割の約半分はドアの前の人（EXPLORE_top.txt）。ドアの前の人の8割は、手の届く範囲（35cm）に網の先が無い（ドアの前は壁から0.7mまで、網の列は0.9m）。
そこで、ドアの前の壁寄り（y＝0.45／2.35m）に先を足す。D3＝ドア1か所に3つ（ドアの中心と±45cm）、+24。D2＝ドアの両端だけ（中心±50cm）、+16、真ん中は通り道として空ける。
比べる相手：MID16＝同じ16か所を真ん中の列の間に均等に足す（置き場所が効くのか、数が効くのかを分ける）。
力は H62/H64 と同じ手順（下の端155cm・1か所3人・網 K＝64/0.001219・種80000〜80011）。乗り降りは diag_door.py と同じ手順（種82000〜82019、頭ずらし0と6cm）。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, net_shape as NS, confirm_tip as T62, diag_door as D
from confirm_grip import ci
BASE = list(NS.TIPS); A = NS.A; W = d.CAR_W
VAR = {"D3": BASE+[(c+dx, y) for c in d.DOORS for y in (.45, W-.45) for dx in (-.45, 0., .45)],
       "D2": BASE+[(c+dx, y) for c in d.DOORS for y in (.45, W-.45) for dx in (-.5, .5)],
       "D1": BASE+[(c, y) for c in d.DOORS for y in (.45, W-.45)],
       "D3R": [t for t in BASE if not (t[1] in (NS.ROWS[0], NS.ROWS[2]) and min(abs(t[0]-c) for c in d.DOORS) < .5)]+[(c+dx, y) for c in d.DOORS for y in (.45, W-.45) for dx in (-.45, 0., .45)],
       "D1W": BASE+[(c, y) for c in d.DOORS for y in (.30, W-.30)],
       "D1I": BASE+[(c, y) for c in d.DOORS for y in (.60, W-.60)],
       "MID16": BASE+[(A*(k+.5), 1.4) for k in np.linspace(1, NS.NX-2, 16).round().astype(int)]}
def use(v):
    NS.TIPS = VAR[v]; D.TIPS = np.array([t for t in VAR[v] if D.X0-.3 <= t[0] <= D.X1+.3]); D.FIELDS.clear()
def force(a):
    v, r, s = a; use(v); T62.K = 64/.001219; return T62.job(["N155", r, s])
def door(a):
    v, r, f, s, l = a; use(v); return D.run(True, r, f, s, l)
if __name__ == "__main__":
    import sys; RUN = sys.argv[1].split(",") if len(sys.argv) > 1 else list(VAR); DV = [v for v in RUN if v != "MID16"]
    print("先の数", {k: len(v) for k, v in VAR.items()}, flush=True)
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(v, r, s) for v in RUN for r in RS for s in SEEDS]
    with Pool(4) as p: R = p.map(force, jobs)
    F = dict(zip(jobs, R)); json.dump({"_".join(map(str, k)): o for k, o in F.items()}, open(f"EXPLORE_doortips_force_{'_'.join(RUN)}.json", "w"))
    PH = json.load(open("EXPLORE_plainhold.json")); from resume_pool import load; from pathlib import Path
    OLD = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}
    print("押される力（今のつり革との差、12回の平均と95%の幅）／ 今の網との差 ／ つかまれない人")
    for r in RS:
        now = lambda k: St.mean(OLD["NOW", r, s][k] for s in SEEDS); base = lambda s: PH[f"網（今の形）_{r}_{s}"]
        print(f" {round(r*d.CAP)}人：今の網 平均{100*(St.mean(base(s)['press'] for s in SEEDS)/now('press')-1):+.1f}%・上位1割{100*(St.mean(base(s)['top'] for s in SEEDS)/now('top')-1):+.1f}%・つかまれない{St.mean(base(s)['unheld'] for s in SEEDS):.1f}%")
        for v in RUN:
            row = []
            for k in ("press", "top"):
                a_ = [100*x/now(k) for x in ci([F[v, r, s][k]-OLD["NOW", r, s][k] for s in SEEDS])]; b_ = [100*x/now(k) for x in ci([F[v, r, s][k]-base(s)[k] for s in SEEDS])]
                row.append(f"{'平均' if k == 'press' else '上位1割'} {a_[0]:+.1f}%（{a_[1]:+.1f}〜{a_[2]:+.1f}）／ 今の網との差 {b_[0]:+.1f}%（{b_[1]:+.1f}〜{b_[2]:+.1f}）")
            print(f"  {v}：" + " ｜ ".join(row) + f" ｜ つかまれない {St.mean(F[v, r, s]['unheld'] for s in SEEDS):.1f}%", flush=True)
    rates, fracs, seeds, leans = (1.5, 1.75, 2.0), (.2, .4), range(82000, 82020), (0., .06)
    dj = [(v, r, f, s, l) for v in DV for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: RD = p.map(door, dj)
    M = {}
    for (v, r, f, s, l), o in zip(dj, RD): M.setdefault((v, l, r, f), []).append(o)
    json.dump({f"{v}_{l}_{r}_{f}": o for (v, l, r, f), o in M.items()}, open(f"EXPLORE_doortips_door_{'_'.join(RUN)}.json", "w"))
    OLDD = json.load(open("EXPLORE_door.json")); RS_ = json.load(open("EXPLORE_rowshift.json"))
    print("\nドア1か所（20回）：乗り降り全体の時間の真ん中の値 秒 ／ 150秒で終わらない回。並び：今のつり革・今の網・" + "・".join(DV))
    tot = {"網": 0, **{v: 0 for v in DV}}
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [OLDD[f"0_0.0_{r}_{f}"], RS_[f"R90_{l}_{r}_{f}"]]+[M[v, l, r, f] for v in DV]
                for nm, Y in zip(["網"]+DV, L[1:]): tot[nm] += sum(x["stuck"] for x in Y)
                print(f"  {r*100:.0f}%・降りる{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in Y):.1f}" for Y in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L), flush=True)
    print("終わらない回の合計（240回中）", tot)
