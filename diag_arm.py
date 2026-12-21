"""探索：腕の固さ（confirm_hang.KARM、今は 0.64×K_A＝1920 N/m・仮定）を 0.5倍・1倍・2倍にしても、今のつり革・鋼のパイプ・網の順と差が保つか。
腕の固さは、今のつり革（G.job の law）にも網・パイプ（confirm_tip の law）にも入る。つかまっていない人の足の踏ん張り（K_A）は変えない。
位置・人・乱数は H62/H64 と同じ（種80000〜80011、267人・312人）。網 K＝64/0.001219、パイプ K＝14,850。"""
import json, statistics as St
from multiprocessing import Pool
import car_dyn as d, confirm_hang as G, confirm_tip as T62
from confirm_grip import ci
K0 = G.KARM; MULT = (.5, 1., 2.); KS = {"PIPE": 14850., "NET": 64/.001219}
def job(a):
    c, m, r, s = a; G.KARM = K0*m
    if c == "NOW": return T62.job(["NOW", r, s])
    T62.K = KS[c]; return T62.job(["N155", r, s])
if __name__ == "__main__":
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(c, m, r, s) for m in MULT for c in ("NOW", "PIPE", "NET") for r in RS for s in SEEDS]
    with Pool(4) as p: R = p.map(job, jobs)
    M = dict(zip(jobs, R)); json.dump({"_".join(map(str, k)): o for k, o in M.items()}, open("EXPLORE_arm.json", "w"))
    print("押される力：今のつり革（同じ腕の固さ）との差、12回の平均と95%の幅。最後の列は上位1割の網とパイプの差（＋なら網が良い）")
    for m in MULT:
        print(f"\n腕の固さ {K0*m:.0f} N/m（{m}倍）")
        for r in RS:
            now = lambda k: St.mean(M["NOW", m, r, s][k] for s in SEEDS); row = []
            for c in ("PIPE", "NET"):
                for k in ("press", "top"):
                    x = [100*v/now(k) for v in ci([M[c, m, r, s][k]-M["NOW", m, r, s][k] for s in SEEDS])]; row.append(f"{c} {'平均' if k == 'press' else '上位1割'} {x[0]:+.1f}%（{x[1]:+.1f}〜{x[2]:+.1f}）")
            g = [100*v/now("top") for v in ci([M["PIPE", m, r, s]["top"]-M["NET", m, r, s]["top"] for s in SEEDS])]
            print(f" {round(r*d.CAP)}人：今のつり革 平均{now('press'):.1f}N・上位1割{now('top'):.1f}N ／ " + " ／ ".join(row) + f" ／ 網−パイプ {g[0]:+.1f}%（{g[1]:+.1f}〜{g[2]:+.1f}）", flush=True)
