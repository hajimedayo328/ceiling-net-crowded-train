"""探索：駅に止まっている間だけ、網全体を天井へ持ち上げる（網の上は2.10m、天井2.28mなので最大18cm）。下の端は155→173cm。
背の高い人の頭がよける距離は「身長−18cm の人」と同じになる（diag_space.rex を18cmずらす）。手順・種は H65 の乗り降りと同じ。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import net_shape as S, diag_door as D, diag_space as Sp
LIFT = 18.; ORIG = Sp.rex
def job(a):
    r, f, s, l = a; D.Sp.rex = lambda h: ORIG(h-LIFT); S.TIPS = list(S.ALL); D.TIPS = np.array([t for t in S.ALL if D.X0-.3 <= t[0] <= D.X1+.3]); D.FIELDS.clear(); return D.run(True, r, f, s, l)
if __name__ == "__main__":
    import confirm_height as H
    g = [h for s in range(50) for h in H.people(1000, 900000+s, .5)]; print(f"頭の上が173cmより高い人 {100*St.mean(h > 173 for h in g):.0f}%（155cmなら {100*St.mean(h > 155 for h in g):.0f}%）", flush=True)
    rates, fracs, leans, seeds = (1.5, 1.75, 2.0), (.2, .4), (0., .06), range(85000, 85020)
    jobs = [(r, f, s, l) for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {}
    for (r, f, s, l), o in zip(jobs, R): M.setdefault((l, r, f), []).append(o)
    json.dump({f"LIFT_{l}_{r}_{f}": o for (l, r, f), o in M.items()}, open("EXPLORE_doorlift.json", "w"))
    Rd = json.load(open("RESULTS_doortip.json"))["door"]; g = lambda c, r, f, l: [Rd[f"{c}_{r}_{f}_{s}_{l}"] for s in seeds]
    print("ドア1か所（20回）：時間の真ん中の値 秒 ／ 終わらない回。並び：今のつり革・網118・網118を18cm持ち上げ")
    tot = {"D1W": 0, "LIFT": 0}
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [g("NONE", r, f, 0.0), g("D1W", r, f, l), M[l, r, f]]; tot["D1W"] += sum(x["stuck"] for x in L[1]); tot["LIFT"] += sum(x["stuck"] for x in L[2])
                print(f"  {r*100:.0f}%・降りる{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in Y):.1f}" for Y in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L), flush=True)
    print("終わらない回（240回中）", tot)
