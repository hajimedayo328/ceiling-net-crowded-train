"""探索：「今のつり革」を本物に近づけても、網（D1W、118か所）の効果は残るか（2026-12-22、チームの質問から）。
今まで（NOW）：つり革110個が全部163cm、仕切りに寄りかかる人にも163cmの高さの条件がかかっていた。
REAL：110個のうち車両の端（座席の端の列）は158cm、ほかは163cm。ドアの前の真ん中に180cmを40個足して150個。寄りかかりは高さの条件なし。
BEST：REAL の座席前を1つおきに158cmへ（今のつり革に一番有利な並び）。
高さ：E233系の一般席163・優先席158cm（二次情報）、メトロ17000系166・158cm［文82、未確認］、通路は180cm以上の目安。数：JRの4ドア車で150個前後（記事）。40個の置き方は仮定。
種・体・揺れは H65（RESULTS_doortip.json）と同じ。網の値はそこから読む（網側には寄りかかりが入っていないので、網に不利な比べ方）。"""
import json, random, statistics as S, sys
from dataclasses import replace
from multiprocessing import Pool
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_hang as G, confirm_height as H, confirm_tip as T62
from confirm_fatigue3 import GAPS
from confirm_grip import ci
BASE = H.BASE; ST = next(f for f in BASE if f.kind == "strap")
EXTRA = [replace(ST, a=(c+dx, y)) for c in d.DOORS for dx in (-.5, -.25, 0., .25, .5) for y in (1.2, 1.6)]
SEEDS, RS = range(84000, 84012), (1.5, 1.75)
def layout(c):
    if c == "NOW": return BASE, [None if f.kind == "pole" else 163. for f in BASE]
    end = lambda x: x < 1.45 or x > d.CAR_L-1.45
    low = lambda f: end(f.a[0]) or (c == "BEST" and round((f.a[0]-.3)/.35) % 2 == 0)
    return BASE+EXTRA, [(158. if low(f) else 163.) if f.kind == "strap" else None for f in BASE]+[180.]*len(EXTRA)
def match(pos, tall, facs, ht):
    ok = lambda k, h: ht[k] is None or H.GOOD[0]*h <= ht[k] <= H.GOOD[1]*h; slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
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
def job(a):
    c, r, s = a; sys.setrecursionlimit(20000); pos = H.board(r, s); tall = H.people(len(pos), s, .5); facs, ht = layout(c); hold = match(pos, tall, facs, ht)
    q = [k >= 0 and (facs[k].kind == "strap" or (c == "NOW" and facs[k].kind == "lean")) for k in hold]   # つり革＝振れるひも（H57 と同じ決まり）
    mult = [None if k < 0 else H.BARK if facs[k].kind == "pole" else 1.0 if z else H.STRAP for k, z in zip(hold, q)]
    o = sd.simulate(pos, hold, d.Layout(c, facs, tf.B0.panels), random.Random(s+500000), near_gaps=GAPS, stiff_mult=mult, hang=[G.law(ht[k], "one", 100) if z else None for k, z in zip(hold, q)]); return T62.out(o["pp"]["press"], hold, tall)
if __name__ == "__main__":
    R0 = json.load(open("RESULTS_doortip.json"))["force"]; chk = job(("NOW", 1.5, 84000)); print("確かめ：NOW が H65 と同じ", abs(chk["top"]-R0["NOW_1.5_84000"]["top"]) < 1e-9, flush=True); assert abs(chk["top"]-R0["NOW_1.5_84000"]["top"]) < 1e-9
    C = ("REAL", "BEST"); J = [(c, r, s) for c in C for r in RS for s in SEEDS]
    with Pool(4) as p: R = dict(zip(J, p.map(job, J)))
    json.dump({"_".join(map(str, k)): v for k, v in R.items()}, open("EXPLORE_realnow.json", "w"))
    g = lambda c, r, s: R[c, r, s] if c in C else R0[f"{c}_{r}_{s}"]; m = lambda c, r, k: S.mean(g(c, r, s)[k] for s in SEEDS)
    for r in RS:
        print(f"\n{round(r*d.CAP)}人")
        for c in ("NOW", *C, "D1W"): print(f"  {c:5s} 平均 {m(c, r, 'press'):.1f}N 上位1割 {m(c, r, 'top'):.1f}N つかまれない {m(c, r, 'unheld'):.1f}%（155cm未満 {m(c, r, 'short'):.0f}%）")
        for b in ("NOW", *C): print(f"  網−{b}：" + " ｜ ".join("{} {:+.1f}%（{:+.1f}〜{:+.1f}）".format(n, *[100*x/m(b, r, k) for x in ci([g("D1W", r, s)[k]-g(b, r, s)[k] for s in SEEDS])]) for n, k in (("平均", "press"), ("上位1割", "top"))))
