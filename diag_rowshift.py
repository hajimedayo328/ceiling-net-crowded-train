"""探索：座席に近い2列の網を座席から離す形。R90＝列を壁から 0.9・1.4・1.9m（今は 0.75・1.4・2.05m）、R100＝1.0・1.4・1.8m。並びの間隔（52.7cm）と数（110）はそのまま。
座席の端＋体の半径＝0.63m なので、背の高い人（網から15〜18cm離れる）の体の中心が座席の前を横に動ける道の幅は、今 0cm、R90 約11cm、R100 約21cm。
手順・乱数・比べる相手は diag_doorfree.py と同じ（乗り降り：diag_door.py、押される力：H63）。網1か所の固さは変えない、網の模様（六角の形）の作り直しと骨の強さは見ていない＝仮定。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, net_shape as NS, diag_door as D, confirm_tip as T62, diag_doorfree as X
from confirm_grip import ci
from resume_pool import load
from pathlib import Path
A, NX = NS.A, NS.NX
mk = lambda rows: [(A*(k+.5), y) for y in (rows[0], rows[2]) for k in range(NX)]+[(A*(k+1), rows[1]) for k in range(NX-1)]
X.VAR.update({"R90": mk((.9, 1.4, 1.9)), "R100": mk((1.0, 1.4, 1.8))}); VS = ("R90", "R100")
if __name__ == "__main__":
    print(f"網の数：{ {v: len(X.VAR[v]) for v in VS} }", flush=True)
    rates, fracs, seeds, leans = (1.5, 1.75, 2.0), (.2, .4), range(82000, 82020), (0., .06)
    jobs = [(v, r, f, s, l) for v in VS for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: RD = p.map(X.door_job, jobs)
    M = {}
    for (v, r, f, s, l), o in zip(jobs, RD): M.setdefault((v, l, r, f), []).append(o)
    OLDD = json.load(open("EXPLORE_door.json")); base = lambda c, l, r, f: OLDD[f"{c}_{l}_{r}_{f}"]
    rng = np.random.default_rng(0)
    def train(L):
        v = np.array([x["tot"] for x in L]); return np.median(v[rng.integers(0, len(v), (20000, 40))].max(1))
    print("\n1) ドア1か所（20回）：乗り降り全体の時間の真ん中の値 秒 ／ 150秒で終わらない回 ／ 電車1本（40ドアの一番遅いドア）秒")
    print("   並び：網なし・今の列・R90・R100")
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [base(0, 0., r, f), base(1, l, r, f), M["R90", l, r, f], M["R100", l, r, f]]
                print(f"  {r*100:.0f}%・{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in Y):.1f}" for Y in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L) + " ／ " + "・".join(f"{train(Y):.0f}" for Y in L), flush=True)
    json.dump({f"{v}_{l}_{r}_{f}": o for (v, l, r, f), o in M.items()}, open("EXPLORE_rowshift.json", "w"))
    SEEDS = T62.SEEDS; RS = (1.5, 1.75); fj = [(v, r, s) for v in VS for r in RS for s in SEEDS]
    with Pool(4) as p: RF = p.map(X.force_job, fj)
    F = {k: o for k, o in zip(fj, RF)}
    OLD = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tip_part.jsonl")).items()}; NEW = {tuple(json.loads(k)): v for k, v in load(Path("RESULTS_tipfinal_part.jsonl")).items()}
    print("\n2) 押される力（今の車両との差、12回の平均と95%の幅）・つかまれない人・155cm未満でつかまれない人")
    for r in RS:
        now = lambda k: St.mean(OLD["NOW", r, s][k] for s in SEEDS); print(f" {round(r*d.CAP)}人（今の車両：つかまれない {now('unheld'):.1f}%、155cm未満 {now('short'):.0f}%）")
        for name, get in (("今の列", lambda s: NEW["N155", r, s]), ("R90", lambda s: F["R90", r, s]), ("R100", lambda s: F["R100", r, s])):
            row = []
            for k in ("press", "top"):
                c = [100*x/now(k) for x in ci([get(s)[k]-OLD["NOW", r, s][k] for s in SEEDS])]; row.append(f"{c[0]:+.1f}%（{c[1]:+.1f}〜{c[2]:+.1f}）")
            print(f"  {name}：平均 {row[0]}、上位1割 {row[1]}、つかまれない {St.mean(get(s)['unheld'] for s in SEEDS):.1f}%、155cm未満 {St.mean(get(s)['short'] for s in SEEDS):.0f}%", flush=True)
    json.dump({f"{v}_{r}_{s}": o for (v, r, s), o in F.items()}, open("EXPLORE_rowshift_force.json", "w"))
