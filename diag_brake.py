"""探索：急ブレーキへの強さ。今のつり革（NOW）・鋼のパイプ（PIPE、K 14,850）・網（NET、K 52,502）を、同じ位置の人・同じ乱数（種80000〜80011）で比べる。
揺れ方：STATION＝今までの1駅分（発車0.83・カーブ0.6・ブレーキ1.3m/s²を0.5秒で立ち上げ）、SUDDEN＝ブレーキだけ 1.3m/s² を0.2秒で立ち上げ、STRONG＝1.45m/s² を0.2秒で立ち上げ（強さは仮定、未確認）。
見る数：押される力（平均・上位1割）、よろけた人の割合（支える力が限界を超えた人）、体のずれ（平均・上位1割、cm）。"""
import sys, json, functools, statistics as St
from multiprocessing import Pool
import car_dyn as d, confirm_station as cs, sim_dir as sd, confirm_tip as T62
from confirm_grip import ci
BR = lambda mag, up: ({"name": "ブレーキ", "dir": (1.0, 0.0), "mag": mag, "up": up, "hold": 2.5, "down": 0.5, "after": 1.5, "gap": 1.0},)
PROF = {"STATION": cs.PROFILE, "SUDDEN": BR(1.3, .2), "STRONG": BR(1.45, .2)}
KS = {"PIPE": 14850., "NET": 64/.001219}
LAST = {}
def job(a):
    c, prof, r, s = a; base = functools.partial(sd._simulate_one, profile=PROF[prof])
    def cap(*x, **k): o = base(*x, **k); LAST["o"] = o; return o
    sd.simulate = cap
    if c == "NOW": o = T62.job(["NOW", r, s])
    else: T62.K = KS[c]; o = T62.job(["N155", r, s])
    q = LAST["o"]; m = [100*x for x in q["pp"]["move"]]; top = lambda v: St.mean(sorted(v, reverse=True)[:max(1, len(v)//10)])
    return {**o, "stumble": 100*q["stumble"], "move": St.mean(m), "movetop": top(m)}
if __name__ == "__main__":
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(c, p, r, s) for c in ("NOW", "PIPE", "NET") for p in PROF for r in RS for s in SEEDS]
    with Pool(4) as pl: R = pl.map(job, jobs)
    M = {k: o for k, o in zip(jobs, R)}; json.dump({"_".join(map(str, k)): o for k, o in M.items()}, open("EXPLORE_brake.json", "w"))
    m = lambda c, p, r, k: St.mean(M[c, p, r, s][k] for s in SEEDS)
    print("値は12回の平均。押される力は今のつり革との差（95%の幅）、よろけは%、体のずれはcm")
    for p in PROF:
        for r in RS:
            print(f"\n{p}・{round(r*d.CAP)}人：今のつり革 押される力 平均{m('NOW', p, r, 'press'):.1f}N・上位1割{m('NOW', p, r, 'top'):.1f}N ／ よろけ {m('NOW', p, r, 'stumble'):.1f}% ／ 体のずれ 平均{m('NOW', p, r, 'move'):.1f}・上位1割{m('NOW', p, r, 'movetop'):.1f}cm")
            for c in ("PIPE", "NET"):
                row = []
                for k in ("press", "top"):
                    x = [100*v/m("NOW", p, r, k) for v in ci([M[c, p, r, s][k]-M["NOW", p, r, s][k] for s in SEEDS])]; row.append(f"{x[0]:+.1f}%（{x[1]:+.1f}〜{x[2]:+.1f}）")
                print(f"  {c}：平均 {row[0]}・上位1割 {row[1]} ／ よろけ {m(c, p, r, 'stumble'):.1f}% ／ 体のずれ 平均{m(c, p, r, 'move'):.1f}・上位1割{m(c, p, r, 'movetop'):.1f}cm", flush=True)
