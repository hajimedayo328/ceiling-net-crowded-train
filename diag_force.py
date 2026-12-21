"""探索：目的を「一人一人の受ける力を小さく、1割への集中を減らす」に置いた時の、折り紙の持ち手（ワイヤー＋軸）の本数。
硬さは下の輪に64Nで6.3mm（diag_shaft2.py）をどの高さにも当て、同じ持ち手を持つ人数で割る（厳しめ）。種は H57・H58 と同じ。
E110：今のつり革と同じ110本を3列に均等。E84：70cmおき。P101・P125：diag_place_tube.py の順。E110S：E110 で持ち手が今の振り子のつり革と同じ揺れ方。"""
import json, random, statistics as S, sys, time
from collections import Counter
from dataclasses import replace
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st
import confirm_height as H, confirm_hang as G, diag_tube_count as T, diag_place_tube as P
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run
KH = 64/.0063; ORD = (("横", 0), ("中", 1.05), ("中", 0), ("横", 1.75), ("中", 2.45), ("中", 1.75), ("中", .35), ("横", .7), ("横", 1.4), ("横", 2.45), ("中", 2.1), ("横", .35), ("中", 1.4))
even = lambda n, m: T.row(.75, d.CAR_L/n, 3)+T.row(2.05, d.CAR_L/n, 3)+T.row(1.4, d.CAR_L/m, 3)
place = lambda q: [replace(T.S0, a=p, cap=3) for e in ORD[:q] for p in P.spots(e)]
CASES = {"P55": lambda: place(7), "E84": lambda: even(28, 28), "P101": lambda: place(11), "E110": lambda: even(37, 36), "E110S": lambda: even(37, 36), "P125": lambda: place(13)}
def job(a):
    c, r, seed = a; sys.setrecursionlimit(20000); tubes = CASES[c](); H.LINE = tubes+T.POLE; H.NB = len(H.LINE)
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); got = G.match(pos, tall, G.ANY, G.ANY); hold = [k for k, _ in got]; strap = [k >= 0 and z is not None for k, z in got]; cnt = Counter(k for k, q in zip(hold, strap) if q)
    def law(h, k):
        if c == "E110S": return G.law(min(max(G.BEST*h, G.LO), G.HI), "one", 100)
        one = (1/(1/G.KARM+cnt[k]/KH), G.INF, 1.0); return one, one
    o = sd.simulate(pos, hold, d.Layout(c, H.LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=[None if k < 0 else H.BARK if not q else 1.0 for k, q in zip(hold, strap)], hang=[law(h, k) if q else None for h, k, q in zip(tall, hold, strap)])
    top = lambda v: S.mean(sorted(v, reverse=True)[:max(1, len(v)//10)]); p = o["pp"]["press"]
    return {"press": S.mean(p), "top": top(p), "move": 100*S.mean(o["pp"]["move"]), "unheld": 100*S.mean(k < 0 for k in hold), "n": len(tubes), "share": S.mean(cnt.values()), "over50": 100*S.mean(x > 50 for x in p)}
if __name__ == "__main__":
    if sys.argv[1:] == ["smoke"]:
        for c in CASES: t = time.time(); print(c, {k: round(v, 2) for k, v in job([c, 1.5, 73000]).items()}, f"{time.time()-t:.0f}秒", flush=True)
        sys.exit()
    jobs = [[c, r, s] for s in G.SEEDS for r in (1.5, 1.75) for c in CASES]; out = run(job, jobs, "EXPLORE_force_part.jsonl")
    if not out: sys.exit()
    R = {tuple(j): o for j, o in zip(jobs, out)}; old = {tuple(json.loads(k)): v for k, v in (json.loads(x) for x in open(G.PART, encoding="utf-8") if x.strip())}
    for r in (1.5, 1.75):
        N = {s: old["NOW", r, s, 100] for s in G.SEEDS}; m = lambda k: S.mean(N[s][k] for s in G.SEEDS); print(f"\n{round(r*d.CAP)}人（今：平均 {m('press'):.1f}N 上位1割 {m('top'):.0f}N つかまれない {m('unheld'):.1f}%）")
        for c in CASES:
            f = lambda k: "{:.1f} {:+.1f}%（{:+.1f}〜{:+.1f}）".format(S.mean(R[c, r, s][k] for s in G.SEEDS), *(100*x/m(k) for x in ci([R[c, r, s][k]-N[s][k] for s in G.SEEDS])))
            print(f"{c:6s} {R[c, r, 73000]['n']}本 平均 {f('press')} ｜ 上位1割 {f('top')} ｜ 体のずれ {f('move')} ｜ つかまれない {S.mean(R[c, r, s]['unheld'] for s in G.SEEDS):.1f}%")
