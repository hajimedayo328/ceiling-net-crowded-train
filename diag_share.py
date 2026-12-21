"""探索：84本（70cmおき3列、1本3人まで）で満員の車両を計算。同じ筒を持つ人数で硬さを割る（全員が同じ向きに引く、厳しめの置き方）。種は H57・H58 と同じ。"""
import json, random, statistics as S, sys
from collections import Counter
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st
import confirm_height as H, confirm_hang as G, confirm_lattice as C, diag_tube_count as T
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run
def job(a):
    r, seed = a; sys.setrecursionlimit(20000)
    side = T.row(.75, .70, 3)+T.row(2.05, .70, 3); mid = T.row(1.4, .70, 3); facs = side+T.POLE+mid; H.LINE = facs; H.NB = len(side)+len(T.POLE)
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); got = G.match(pos, tall, G.ANY, G.ANY)
    hold = [k for k, _ in got]; strap = [k >= 0 and z is not None for k, z in got]; cnt = Counter(k for k, q in zip(hold, strap) if q); tab = C.TAB["海綿"]
    def law(h, k):
        z = min(max(G.BEST*h, G.LO), G.HI); e = tab[min(tab, key=lambda q: abs(float(q)-z))]/cnt[k]
        one = (1/(1/G.KARM+1/e), G.INF, 1.0); return one, one
    o = sd.simulate(pos, hold, d.Layout("S84", facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS,
                    stiff_mult=[None if k < 0 else H.BARK if not q else 1.0 for k, q in zip(hold, strap)], hang=[law(h, k) if q else None for h, k, q in zip(tall, hold, strap)])
    return {"press": S.mean(o["pp"]["press"]), "move": 100*S.mean(o["pp"]["move"]), "unheld": 100*S.mean(k < 0 for k in hold), "share": S.mean(cnt.values()), "used": len(cnt)}
if __name__ == "__main__":
    jobs = [[r, s] for s in G.SEEDS for r in (1.5, 1.75)]; out = run(job, jobs, "EXPLORE_share_part.jsonl"); R = {tuple(j): o for j, o in zip(jobs, out)}
    old = {tuple(json.loads(k)): v for k, v in (json.loads(x) for x in open(G.PART, encoding="utf-8") if x.strip())}
    for r in (1.5, 1.75):
        N = {s: old["NOW", r, s, 100] for s in G.SEEDS}; t = []
        for k in ("move", "press"):
            b = S.mean(N[s][k] for s in G.SEEDS); v = [100*x/b for x in ci([R[r, s][k]-N[s][k] for s in G.SEEDS])]; t.append(f"{k} {b:.2f}→{S.mean(R[r, s][k] for s in G.SEEDS):.2f} {v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）")
        print(round(r*d.CAP), "人", " ｜ ".join(t), f"｜ つかまれない {S.mean(N[s]['unheld'] for s in G.SEEDS):.1f}→{S.mean(R[r, s]['unheld'] for s in G.SEEDS):.1f}% ｜ 1本あたり {S.mean(R[r, s]['share'] for s in G.SEEDS):.2f}人")
