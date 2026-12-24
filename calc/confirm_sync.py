"""PREREGISTER_sync.md の H55。実行: python -X utf8 -u confirm_sync.py"""
import random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import GAPS
from confirm_grip import LINE, NB, STRAP, BARK, A1, A2, ci
from confirm_brace import SLOW
from resume_pool import run

# 形: (前から踏ん張る割合, 倍率 b, 残りの人は揺れてから踏ん張るか)
CASES = {"NONE": (0.0, 1.6, False), **{f"F{f}": (f/100, 1.6, False) for f in (50, 60, 70, 80, 90, 100)},
         **{f"G{f}": (f/100, 1.2, False) for f in (50, 80, 100)}, "LATE": (0.0, 1.6, True), "L50": (0.5, 1.6, True), "L80": (0.8, 1.6, True)}
RATES = (1.5, 1.75); SEEDS = range(70000, 70012); PART = "RESULTS_sync_part.jsonl"


def job(a: list) -> dict:
    c, r, seed = a
    sys.setrecursionlimit(20000)
    f, b, rest = CASES[c]
    rng = random.Random(seed); pos = d.board(round(r*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    hold = d.match(pos, LINE); held = [h >= 0 for h in hold]
    coin = random.Random(seed+900000); early = [h and coin.random() < f for h in held]
    pole = [h >= 0 and h < NB and LINE[h].kind == "pole" for h in hold]
    mult = [None if not h else (BARK if p else STRAP) + (b-1 if e else 0.0) for h, p, e in zip(held, pole, early)]
    grip = [dict(a1=A1, a2=A2, delay=SLOW, k=[(b-1)*d.K_A if h and not e else 0.0 for h, e in zip(held, early)])] if rest else None
    o = sd.simulate(pos, hold, d.Layout(c, LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, grip=grip)
    p = o["pp"]["press"]; t = sorted(p, reverse=True)[:max(1, len(p)//10)]
    un = [x for x, h in zip(p, held) if not h]
    return {"press": S.mean(p), "top": S.mean(t), "move": o["move_top10"], "un": S.mean(un) if un else 0.0, "share": S.mean(early)}


def judge(R: dict) -> None:
    m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS)
    D = lambda a, b, r, k: ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS])
    pct = lambda a, b, r, k: [100*x/m(b, r, k) for x in D(a, b, r, k)]
    f = lambda v: f"{v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）"
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両")
        for c in CASES:
            print(f"   {c:5s} 平均 {m(c, r, 'press'):6.2f} N  対NONE {f(pct(c, 'NONE', r, 'press'))}  上位1割 {f(pct(c, 'NONE', r, 'top'))}  対LATE {f(pct(c, 'LATE', r, 'press'))}  つかまれない人 {m(c, r, 'un'):5.1f} N")
        for name, pre, fs in (("1.6倍", "F", (50, 60, 70, 80, 90, 100)), ("1.2倍", "G", (50, 80, 100))):
            y = [pct(f"{pre}{x}", "NONE", r, "press")[0] for x in fs]
            cross = [x0+(x1-x0)*y0/(y0-y1) for x0, x1, y0, y1 in zip(fs, fs[1:], y, y[1:]) if y0 > 0 >= y1]
            print(f"   境目 f*（{name}）= {[round(x, 1) for x in cross] or 'なし'}")
            if pre == "F" and r == 1.5: star = cross[-1] if cross else (0 if y[0] <= 0 else 101)
    q = lambda a, b, k: pct(a, b, 1.5, k)
    P = {"R1": q("F50", "NONE", "press")[1] > 0, "R2": star >= 80, "R3": q("F80", "NONE", "press")[2] >= 0,
         "R4": q("G50", "NONE", "press")[0] <= q("F50", "NONE", "press")[0]/2, "R5": q("L80", "LATE", "press")[1] > 0, "R6": q("F90", "NONE", "top")[2] < 0}
    print()
    for k, v in P.items(): print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    jobs = [[c, r, s] for s in SEEDS for r in RATES for c in CASES]
    out = run(job, jobs, PART)
    if out: judge({tuple(j): o for j, o in zip(jobs, out)})
