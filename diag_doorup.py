"""探索：乗り降りを楽にする仕組み。駅に止まってドアが開いている間だけ、ドアの近くの網の先を天井へ巻き上げる（その間は障害物にならないとする。30cm上げても185cmより背の高い人は当たるが、入れていない）。
巻き上げる先は網から切り離した独立の1か所（ドアの先と同じ作り、diag_doorframe.py）にする。
UP4：ドア1か所の片側につき、ドアの先＋ドアに近い列（0.9m／1.9m）でドア中心から80cm以内の3つ（1両 4×8＝32か所）。
UP6：UP4 ＋ 真ん中の列（1.4m）でドア中心から55cm以内（1両 +8、計40か所）。
手順と種は H65 の乗り降り（diag_door.py、種85000〜85019、頭ずらし0と6cm）と同じ。比べる相手は RESULTS_doortip.json の NONE（今のつり革）・NET（110）・D1W（118）。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, net_shape as S, diag_door as D
ALL = list(S.ALL); R0, R1, R2 = S.ROWS
near = lambda t, w: min(abs(t[0]-c) for c in d.DOORS) < w
UP = {"UP4": [t for t in ALL if t in S.DOOR or (t[1] in (R0, R2) and near(t, .8))]}
UP["UP6"] = UP["UP4"]+[t for t in ALL if t[1] == R1 and near(t, .55)]
def job(a):
    v, r, f, s, l = a; keep = [t for t in ALL if t not in UP[v]]
    S.TIPS = keep; D.TIPS = np.array([t for t in keep if D.X0-.3 <= t[0] <= D.X1+.3]); D.FIELDS.clear(); return D.run(True, r, f, s, l)
if __name__ == "__main__":
    print("巻き上げる先（1両）", {k: len(v) for k, v in UP.items()}, flush=True)
    rates, fracs, leans, seeds = (1.5, 1.75, 2.0), (.2, .4), (0., .06), range(85000, 85020)
    jobs = [(v, r, f, s, l) for v in UP for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {}
    for (v, r, f, s, l), o in zip(jobs, R): M.setdefault((v, l, r, f), []).append(o)
    json.dump({f"{v}_{l}_{r}_{f}": o for (v, l, r, f), o in M.items()}, open("EXPLORE_doorup.json", "w"))
    Rd = json.load(open("RESULTS_doortip.json"))["door"]; g = lambda c, r, f, l: [Rd[f"{c}_{r}_{f}_{s}_{l}"] for s in seeds]
    print("ドア1か所（20回）：乗り降りの時間の真ん中の値 秒 ／ 150秒で終わらない回。並び：今のつり革・網110・網118・UP4・UP6")
    tot = {k: 0 for k in ("NET", "D1W", "UP4", "UP6")}
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [g("NONE", r, f, 0.0), g("NET", r, f, l), g("D1W", r, f, l), M["UP4", l, r, f], M["UP6", l, r, f]]
                for k, Y in zip(("NET", "D1W", "UP4", "UP6"), L[1:]): tot[k] += sum(x["stuck"] for x in Y)
                print(f"  {r*100:.0f}%・降りる{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in Y):.1f}" for Y in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L), flush=True)
    print("終わらない回（240回中）", tot)
