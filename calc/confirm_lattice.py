"""PREREGISTER_lattice.md の H58。実行: python -X utf8 -u confirm_lattice.py"""
import json, random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st
import confirm_height as H, confirm_hang as G
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run

TAB = json.load(open("lattice_stiff.json", encoding="utf-8")); NAME = {"SPONGE": "海綿", "SQUARE": "四角", "ROD": "棒"}
SEEDS = G.SEEDS; PART = "RESULTS_lattice_part.jsonl"


def job(a: list) -> dict:
    c, r, seed = a
    sys.setrecursionlimit(20000)
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); got = G.match(pos, tall, G.ANY, G.ANY)
    hold = [k for k, _ in got]; strap = [k >= 0 and z is not None for k, z in got]
    def law(h: float) -> tuple:
        z = min(max(G.BEST*h, G.LO), G.HI); t = TAB[NAME[c]]; k = t[min(t, key=lambda q: abs(float(q)-z))]
        one = (1/(1/G.KARM+1/k), G.INF, 1.0); return one, one
    mult = [None if k < 0 else H.BARK if not q else 1.0 for k, q in zip(hold, strap)]
    o = sd.simulate(pos, hold, d.Layout(c, H.LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult,
                    hang=[law(h) if q else None for h, q in zip(tall, strap)])
    top = lambda v: S.mean(sorted(v, reverse=True)[:max(1, len(v)//10)])
    p, cm = o["pp"]["press"], [100*x for x in o["pp"]["move"]]
    return {"press": S.mean(p), "top": top(p), "move": S.mean(cm), "movetop": top(cm), "unheld": 100*S.mean(k < 0 for k in hold), "mstrap": S.mean([x for x, q in zip(cm, strap) if q] or [0.0])}


if __name__ == "__main__":
    jobs = [[c, 1.5, s] for s in SEEDS for c in NAME] + [["SPONGE", r, s] for s in SEEDS for r in (1.25, 1.75)]
    out = run(job, jobs, PART)
    if not out: sys.exit()
    R = {tuple(j): o for j, o in zip(jobs, out)}
    for k, v in (json.loads(x) for x in open(G.PART, encoding="utf-8") if x.strip()):
        c, r, s, w = json.loads(k) if isinstance(k, str) else k
        if w == 100 and c in ("NOW", "LONG1", "LONGV"): R[c, r, s] = v
    m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS)
    pct = lambda a, b, r, k: [100*x/m(b, r, k) for x in ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS])]
    f = lambda v: f"{v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）"
    for r, cs in ((1.25, ("NOW", "LONGV", "SPONGE")), (1.5, ("NOW", "LONG1", "LONGV", "ROD", "SQUARE", "SPONGE")), (1.75, ("NOW", "LONGV", "SPONGE"))):
        print(f"\n{round(r*d.CAP)}人/両（差は NOW から）")
        for c in cs: print(f"   {c:7s}", " ｜ ".join(f"{n} {m(c, r, k):.2f} {f(pct(c, 'NOW', r, k))}" for n, k in (("体のずれ", "move"), ("上位1割", "movetop"), ("押される力", "press"), ("上位1割", "top"))), f"｜ つかまれない {m(c, r, 'unheld'):.1f}%")
    q = lambda a, b, k, r=1.5: pct(a, b, r, k)
    print("\nSPONGE−LONGV 体のずれ", f(q("SPONGE", "LONGV", "move")), "押される力", f(q("SPONGE", "LONGV", "press")))
    for b in ("ROD", "SQUARE"): print(f"SPONGE−{b} 体のずれ", f(q("SPONGE", b, "move")), "押される力", f(q("SPONGE", b, "press")))
    a, b = q("SPONGE", "NOW", "move"), q("SPONGE", "NOW", "press")
    P = {"U1": a[0] <= -25 and a[2] < 0, "U2": b[0] <= -10 and b[2] < 0, "U3": q("SPONGE", "LONGV", "move")[2] < 0, "U4": q("SPONGE", "ROD", "move")[2] < 0,
         "U5": abs(q("SPONGE", "SQUARE", "move")[0]) < 10, "U6": q("SPONGE", "NOW", "press", 1.75)[2] < 0}
    for k, v in P.items(): print(k, "当たり" if v else "外れ")
    print("決め方：", "主役の候補" if P["U1"] and P["U2"] else "効いた指標だけ言う" if P["U1"] or P["U2"] else "主役にしない")
