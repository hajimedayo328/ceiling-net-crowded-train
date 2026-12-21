"""探索：ドア前の乗り降りを、今のつり革（網なしと同じ扱い）・鋼のパイプ・網で比べる。手順・乱数（82000〜82019）・混み具合は diag_door.py / diag_rowshift.py と同じ。
パイプ：網と同じ110か所（列 0.9・1.4・1.9m）に直径25mm、1.55mから天井まで。身長が155cmを超える人は、頭の中心をパイプの軸から 1.25cm＋頭の半径（diag_space.RHEAD）離す（網は円すいの太さ＋頭の半径）。
頭ずらし（lean）は網と同じく 0 と 6cm を引く。今のつり革は、人が当たると揺れてよけるので障害物にしない（仮定）。肩や手がパイプに当たることは、網と同じく入れていない。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import net_shape as NS, diag_door as D, diag_space as Sp
PIPE_R = .0125
def pipe_rex(h): return 0. if h/100 <= 1.55 else PIPE_R+Sp.RHEAD
def job(a):
    kind, r, f, s, l = a
    if kind == "PIPE": D.Sp.rex = pipe_rex
    D.FIELDS.clear(); return D.run(True, r, f, s, l)
if __name__ == "__main__":
    print("網の位置の数（この区間）", len(D.TIPS), "／ 全体", len(NS.TIPS), flush=True)
    rates, fracs, seeds, leans = (1.5, 1.75, 2.0), (.2, .4), range(82000, 82020), (0., .06)
    chk = job(("NET", 1.5, .2, 82000, 0.)); RS = json.load(open("EXPLORE_rowshift.json"))
    print("網の1回目が前の結果と同じ:", abs(chk["tot"]-RS["R90_0.0_1.5_0.2"][0]["tot"]) < 1e-9, chk["tot"], RS["R90_0.0_1.5_0.2"][0]["tot"], flush=True)
    jobs = [("PIPE", r, f, s, l) for l in leans for r in rates for f in fracs for s in seeds]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {}
    for (k, r, f, s, l), o in zip(jobs, R): M.setdefault((l, r, f), []).append(o)
    json.dump({f"PIPE_{l}_{r}_{f}": o for (l, r, f), o in M.items()}, open("EXPLORE_doorpipe.json", "w"))
    OLD = json.load(open("EXPLORE_door.json")); rng = np.random.default_rng(0)
    def train(L):
        v = np.array([x["tot"] for x in L]); return np.median(v[rng.integers(0, len(v), (20000, 40))].max(1))
    print("\nドア1か所（20回）：乗り降り全体の時間の真ん中の値 秒 ／ 150秒で終わらない回 ／ 電車1本（40ドアの一番遅いドア）秒")
    print("並び：今のつり革・鋼のパイプ・網（列0.9m）")
    tot = {"PIPE": 0, "NET": 0}
    for l in leans:
        print(f" 頭ずらし {l*100:.0f}cm")
        for r in rates:
            for f in fracs:
                L = [OLD[f"0_0.0_{r}_{f}"], M[l, r, f], RS[f"R90_{l}_{r}_{f}"]]
                tot["PIPE"] += sum(x["stuck"] for x in L[1]); tot["NET"] += sum(x["stuck"] for x in L[2])
                print(f"  {r*100:.0f}%・降りる{f*100:.0f}% ／ " + "・".join(f"{St.median(x['tot'] for x in Y):.1f}" for Y in L) + " ／ " + "・".join(str(sum(x['stuck'] for x in Y)) for Y in L) + " ／ " + "・".join(f"{train(Y):.0f}" for Y in L), flush=True)
    print("終わらない回の合計（240回中）", tot)
