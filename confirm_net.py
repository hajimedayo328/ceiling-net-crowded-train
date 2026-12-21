"""PREREGISTER_net.md の H60。"""
import sys, random, time, statistics as S
from collections import Counter
from dataclasses import replace
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_station as st, confirm_hang as G, confirm_height as H, diag_tube_count as T, net_shape as NS
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run
SEEDS = range(79000, 79012); LINE0, NB0, LO0, HI0 = H.LINE, H.NB, G.LO, G.HI; KNET = {"NET": 64/.0023, "NETL": 64/.0098}
def job(a):
    c, r, seed = a; sys.setrecursionlimit(20000)
    if c == "NOW": H.LINE, H.NB, G.LO, G.HI = LINE0, NB0, LO0, HI0; return G.job([c, r, seed, 100])
    G.LO, G.HI = 150., 180.; tips = [replace(T.S0, a=p, cap=3) for p in NS.TIPS]; H.LINE = tips+T.POLE; H.NB = len(H.LINE)
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); got = G.match(pos, tall, G.ANY, G.ANY); hold = [k for k, _ in got]; strap = [k >= 0 and z is not None for k, z in got]; cnt = Counter(k for k, q in zip(hold, strap) if q)
    def law(h, k):
        if c == "NETS": return G.law(min(max(G.BEST*h, G.LO), G.HI), "one", 100)
        one = (1/(1/G.KARM+cnt[k]/KNET[c]), G.INF, 1.0); return one, one
    o = sd.simulate(pos, hold, d.Layout(c, H.LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=[None if k < 0 else H.BARK if not q else 1.0 for k, q in zip(hold, strap)], hang=[law(h, k) if q else None for h, k, q in zip(tall, hold, strap)])
    top = lambda v: S.mean(sorted(v, reverse=True)[:max(1, len(v)//10)]); p = o["pp"]["press"]
    return {"press": S.mean(p), "top": top(p), "move": 100*S.mean(o["pp"]["move"]), "unheld": 100*S.mean(k < 0 for k in hold), "n": len(tips), "share": S.mean(cnt.values()), "maxshare": max(cnt.values())}
if __name__ == "__main__":
    if sys.argv[1:] == ["smoke"]:
        for c in ("NOW", "NET", "NETL", "NETS"): t = time.time(); o = job([c, 1.5, 70999]); print(c, sorted(o), f"{time.time()-t:.0f}秒", flush=True)
        sys.exit()
    C = ("NET", "NETL", "NETS"); jobs = [[c, r, s] for s in SEEDS for r in (1.5, 1.75) for c in ("NOW", *C)]; out = run(job, jobs, "RESULTS_net_part.jsonl")
    if not out: sys.exit()
    R = {tuple(j): o for j, o in zip(jobs, out)}; m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS); q = lambda c, r, k: [100*x/m("NOW", r, k) for x in ci([R[c, r, s][k]-R["NOW", r, s][k] for s in SEEDS])]
    for r in (1.5, 1.75):
        print(f"\n{round(r*d.CAP)}人 今：平均 {m('NOW', r, 'press'):.1f}N 上位1割 {m('NOW', r, 'top'):.1f}N つかまれない {m('NOW', r, 'unheld'):.1f}%")
        for c in C: print(f"{c:5s}", " ｜ ".join("{} {:.1f} {:+.1f}%（{:+.1f}〜{:+.1f}）".format(n, m(c, r, k), *q(c, r, k)) for n, k in (("平均", "press"), ("上位1割", "top"), ("体のずれ", "move"))), f"｜ つかまれない {m(c, r, 'unheld'):.1f}% ｜ 1か所の人数 平均 {m(c, r, 'share'):.1f}")
    ok = lambda c, r, k, lim: q(c, r, k)[0] <= -lim and q(c, r, k)[2] < 0
    V = {"V1": ok("NET", 1.5, "press", 15) and ok("NET", 1.5, "top", 10), "V2": ok("NET", 1.75, "press", 10) and ok("NET", 1.75, "top", 10), "V3": all(ok("NETL", r, k, 10) for r in (1.5, 1.75) for k in ("press", "top")),
         "V4": all(q("NETS", r, "top")[0] > q("NET", r, "top")[0]/2 for r in (1.5, 1.75)), "V5": all(m("NET", r, "unheld") <= 10 for r in (1.5, 1.75))}
    print(); [print(k, "当たり" if v else "外れ") for k, v in V.items()]
