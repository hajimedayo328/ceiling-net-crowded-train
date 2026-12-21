"""PREREGISTER_tip.md の H62。"""
import sys, random, statistics as S
from collections import Counter
from dataclasses import replace
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_station as st, confirm_hang as G, confirm_height as H, diag_tube_count as T, net_shape as NS
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run
SEEDS = range(80000, 80012); LINE0, NB0 = H.LINE, H.NB; K = 64/.0024; CAP, SHORT = 180., 155.
LOW = {"N150": lambda k: 150., "N155": lambda k: 155., "N160": lambda k: 160., "MIX": lambda k: 150. if k % 2 else 160.}
def match(pos, tall, facs, low):                        # G.match と同じ割り当て。持ち手ごとに下の端の高さを変えられる
    ok = lambda k, h: low[k] is None or (low[k] <= H.GOOD[1]*h and H.GOOD[0]*h <= CAP); slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
    adj = [[s for s, k in enumerate(slots) if facs[k].near(x, y) and ok(k, h)] for (x, y), h in zip(pos, tall)]; own = [-1]*len(slots)
    def aug(i, seen):
        for s in adj[i]:
            if s not in seen:
                seen.add(s)
                if own[s] < 0 or aug(own[s], seen): own[s] = i; return True
        return False
    for i in range(len(pos)): aug(i, set())
    hold = [-1]*len(pos)
    for s, i in enumerate(own):
        if i >= 0: hold[i] = slots[s]
    return hold
def out(p, hold, tall, h150=None):
    top = S.mean(sorted(p, reverse=True)[:max(1, len(p)//10)]); sh = [k < 0 for k, h in zip(hold, tall) if h < SHORT]; return {"press": S.mean(p), "top": top, "unheld": 100*S.mean(k < 0 for k in hold), "short": 100*S.mean(sh), "nshort": len(sh)}
def job(a):
    c, r, seed = a; sys.setrecursionlimit(20000); pos = H.board(r, seed); tall = H.people(len(pos), seed, .5)
    if c == "NOW":
        H.LINE, H.NB = LINE0, NB0; got = G.match(pos, tall, 163.0, None); o = G.job([c, r, seed, 100]); q = out([0.]*len(pos), [k for k, _ in got], tall); assert abs(q["unheld"]-o["unheld"]) < 1e-9; return {**q, "press": o["press"], "top": o["top"]}
    tips = [replace(T.S0, a=p, cap=3) for p in NS.TIPS]; facs = tips+T.POLE; n = len(tips); low = [LOW[c](k) for k in range(n)]+[None]*len(T.POLE); hold = match(pos, tall, facs, low); net = [0 <= k < n for k in hold]; cnt = Counter(k for k, q in zip(hold, net) if q)
    law = lambda k: ((1/(1/G.KARM+cnt[k]/K), G.INF, 1.0),)*2
    o = sd.simulate(pos, hold, d.Layout(c, facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=[None if k < 0 else 1.0 if q else H.BARK for k, q in zip(hold, net)], hang=[law(k) if q else None for k, q in zip(hold, net)]); return out(o["pp"]["press"], hold, tall)
if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:                       # H60 の NET と同じ割り当てになるか
        import confirm_net as N
        sys.setrecursionlimit(20000); G.LO, G.HI = 150., 180.; facs = [replace(T.S0, a=p, cap=3) for p in NS.TIPS]+T.POLE; H.LINE, H.NB = facs, len(facs); pos = H.board(1.5, 79000); tall = H.people(len(pos), 79000, .5)
        a = [k for k, _ in G.match(pos, tall, G.ANY, G.ANY)]; b = match(pos, tall, facs, [None if f.kind == "pole" else 150. for f in facs]); print("割り当てが同じ", a == b); sys.exit()
    g = [h for s in range(200) for h in H.people(1000, 900000+s, .5)]; print("下の端 ／ 頭のてっぺんより低い人 ／ 目の高さより低い人 ／ 高さが合わずつかめない人")
    for z in (150, 155, 160, 165, 170, 175, 180): print(f"{z}cm  {100*S.mean(h+2.5 > z for h in g):.0f}%  {100*S.mean(.93*h+2.5 > z for h in g):.0f}%  {100*S.mean(1.05*h < z for h in g):.0f}%")
    C = list(LOW); jobs = [[c, r, s] for s in SEEDS for r in (1.5, 1.75) for c in ("NOW", *C)]; R = run(job, jobs, "RESULTS_tip_part.jsonl")
    if not R: sys.exit()
    R = {tuple(j): o for j, o in zip(jobs, R)}; m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS); q = lambda c, r, k, b="NOW": [100*x/m("NOW", r, k) for x in ci([R[c, r, s][k]-R[b, r, s][k] for s in SEEDS])]
    for r in (1.5, 1.75):
        print(f"\n{round(r*d.CAP)}人 今：平均 {m('NOW', r, 'press'):.1f}N 上位1割 {m('NOW', r, 'top'):.1f}N つかまれない {m('NOW', r, 'unheld'):.1f}%（155cm未満 {m('NOW', r, 'short'):.0f}%、約{m('NOW', r, 'nshort'):.0f}人）")
        for c in C: print(f"{c:5s}", " ｜ ".join("{} {:.1f} {:+.1f}%（{:+.1f}〜{:+.1f}）".format(n, m(c, r, k), *q(c, r, k)) for n, k in (("平均", "press"), ("上位1割", "top"))), f"｜ つかまれない {m(c, r, 'unheld'):.1f}%（155cm未満 {m(c, r, 'short'):.0f}%）｜ N150との差 平均 {q(c, r, 'press', 'N150')[0]:+.1f} 上位1割 " + "{:+.1f}（{:+.1f}〜{:+.1f}）".format(*q(c, r, "top", "N150")))
    f = lambda c: all(q(c, r, k)[0] <= -10 and q(c, r, k)[2] < 0 for r in (1.5, 1.75) for k in ("press", "top")); V = {"X1": m("N160", 1.5, "unheld")-m("N150", 1.5, "unheld") >= 5, "X2": f("N160"), "X3": m("N160", 1.5, "short") >= 50, "X4": all(abs(m("MIX", r, "unheld")-m("N150", r, "unheld")) <= 3 for r in (1.5, 1.75))}
    print(); [print(k, "当たり" if v else "外れ") for k, v in V.items()]
    for c in ("N160", "MIX", "N155"): print("決め方", c, "合格" if f(c) and all(m(c, r, "unheld") <= 10 and m(c, r, "short") <= m("NOW", r, "short") for r in (1.5, 1.75)) else "不合格")
