"""PREREGISTER_foresee.md の H54。実行: python -X utf8 -u confirm_foresee.py"""
import random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import GAPS
from confirm_grip import LINE, NB, STRAP, BARK, A1, A2, DELAY, ci
from confirm_brace import SLOW
from resume_pool import run

# 形: (持ち手が固まるか, 踏ん張りの倍率 b, 踏ん張り方)
CASES = {"NONE": (False, 1.0, "none"), "LATE1.2": (False, 1.2, "late"), "LATE1.6": (False, 1.6, "late"),
         "PRE1.06": (False, 1.06, "pre"), "PRE1.2": (False, 1.2, "pre"), "PRE1.6": (False, 1.6, "pre"),
         "HALF1.6": (False, 1.6, "half"), "SELF": (True, 1.0, "none"), "SPRE1.2": (True, 1.2, "pre"), "SPRE1.6": (True, 1.6, "pre")}
RATES = (1.25, 1.5, 1.75); SEEDS = range(69000, 69012); PART = "RESULTS_foresee_part.jsonl"


def job(a: list) -> dict:
    c, r, seed = a
    sys.setrecursionlimit(20000)
    hard, b, how = CASES[c]
    rng = random.Random(seed); pos = d.board(round(r*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    hold = d.match(pos, LINE); held = [h >= 0 for h in hold]
    pole = [h >= 0 and h < NB and LINE[h].kind == "pole" for h in hold]
    coin = random.Random(seed+900000); half = [coin.random() < .5 for _ in hold]
    early = [h and (how == "pre" or (how == "half" and q)) for h, q in zip(held, half)]
    mult = [None if not h else (BARK if p else STRAP) + (b-1 if e else 0.0) for h, p, e in zip(held, pole, early)]
    grip = [dict(a1=A1, a2=A2, delay=DELAY, k=[(BARK-STRAP)*d.K_A if h and not p else 0.0 for h, p in zip(held, pole)])] if hard else []
    if how == "late": grip.append(dict(a1=A1, a2=A2, delay=SLOW, k=[(b-1)*d.K_A if h else 0.0 for h in held]))
    o = sd.simulate(pos, hold, d.Layout(c, LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, grip=grip or None)
    p = o["pp"]["press"]; t = sorted(p, reverse=True)[:max(1, len(p)//10)]
    g = lambda q: S.mean(x for x, e, h in zip(p, early, held) if h and e == q) if any(h and e == q for e, h in zip(early, held)) else 0.0
    un = [x for x, h in zip(p, held) if not h]
    return {"press": S.mean(p), "top": S.mean(t), "share": 100*sum(t)/max(sum(p), 1e-9), "move": o["move_top10"],
            "early": g(True), "noearly": g(False), "un": S.mean(un) if un else 0.0}


def judge(R: dict) -> None:
    m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS)
    D = lambda a, b, r, k: ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS])
    pct = lambda a, b, r, k: [100*x/m(b, r, k) for x in D(a, b, r, k)]
    f = lambda v, u: f"{v[0]:+.1f}{u}（{v[1]:+.1f}〜{v[2]:+.1f}）"
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両")
        for c in CASES:
            print(f"   {c:8s} 平均 {m(c, r, 'press'):6.2f} N {f(pct(c, 'NONE', r, 'press'), '%')}  上位1割 {m(c, r, 'top'):6.1f} N {f(pct(c, 'NONE', r, 'top'), '%')}"
                  f"  集中 {m(c, r, 'share'):5.1f}% {f(D(c, 'NONE', r, 'share'), 'pt')}  体のずれ {f(pct(c, 'NONE', r, 'move'), '%')}")
        print(f"      HALF1.6 の中：前から踏ん張る人 {m('HALF1.6', r, 'early'):.2f} N、踏ん張らない人 {m('HALF1.6', r, 'noearly'):.2f} N")
        print(f"      つかまれない人：NONE {m('NONE', r, 'un'):.2f} N、PRE1.6 {m('PRE1.6', r, 'un'):.2f} N")
    q = lambda a, k: pct(a, "NONE", 1.5, k)
    P = {"Q1": q("PRE1.6", "press")[2] < 0, "Q2": q("PRE1.6", "top")[2] < 0, "Q3": q("PRE1.6", "press")[0] <= -10, "Q4": q("PRE1.06", "press")[0] > -3,
         "Q5": -q("HALF1.6", "top")[0] <= -q("PRE1.6", "top")[0]/2, "Q6": abs(D("PRE1.6", "NONE", 1.5, "share")[0]) < 2}
    print()
    for k, v in P.items(): print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    jobs = [[c, r, s] for s in SEEDS for r in RATES for c in CASES]
    out = run(job, jobs, PART)
    if out: judge({tuple(j): o for j, o in zip(jobs, out)})
