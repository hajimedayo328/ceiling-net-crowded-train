"""PREREGISTER_hang.md の H57。実行: python -X utf8 -u confirm_hang.py [check|smoke]"""
import random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
import confirm_height as H
from confirm_fatigue3 import GAPS
from confirm_grip import ci
from resume_pool import run

PIPE, HALF, KARM, INF = 1.905, 0.16, 0.64*d.K_A, 1e9     # パイプの高さ（m）、三角形の開き（片側 m）、腕の硬さ（N/m）
LO, HI, BEST = 145.0, 185.0, 0.99
ANY = "long"
# 形: (横の列の高さ, 真ん中の高さ（None は無し）, つり方 old/one/tri)
CASES = {"OLD": (163.0, None, "old"), "NOW": (163.0, None, "one"), "NOWV": (163.0, None, "tri"),
         "LONG1": (ANY, ANY, "one"), "LONGV": (ANY, ANY, "tri"), "SIDEV": (ANY, 175.0, "tri")}
RATES = (1.25, 1.5, 1.75); SEEDS = range(73000, 73012); PART = "RESULTS_hang_part.jsonl"; EXTRA = ("NOW", "LONG1", "LONGV")


def law(h: float, how: str, w: float) -> tuple:
    """高さ h（cm）を持つ人への (前後, 左右) の力の決まり。"""
    L = PIPE - h/100; kp = 1/(1/KARM + L/w)
    one = (kp, INF, kp)
    return ((KARM, w*HALF/L, kp), one) if how == "tri" else (one, one)


def match(pos: list, tall: list, side, mid) -> list:
    facs = H.LINE if mid else H.BASE
    ht = [None if k < H.NB and f.kind == "pole" else side if k < H.NB else mid for k, f in enumerate(facs)]
    ok = lambda z, h: z is None or (LO <= H.GOOD[1]*h and H.GOOD[0]*h <= HI if z == ANY else H.GOOD[0]*h <= z <= H.GOOD[1]*h)
    slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
    adj = [[s for s, k in enumerate(slots) if facs[k].near(x, y) and ok(ht[k], h)] for (x, y), h in zip(pos, tall)]
    own = [-1]*len(slots)
    def aug(i: int, seen: set) -> bool:
        for s in adj[i]:
            if s not in seen:
                seen.add(s)
                if own[s] < 0 or aug(own[s], seen):
                    own[s] = i; return True
        return False
    for i in range(len(pos)): aug(i, set())
    hold = [-1]*len(pos)
    for s, i in enumerate(own):
        if i >= 0: hold[i] = slots[s]
    return [(k, None if k < 0 else ht[k]) for k in hold]


def job(a: list) -> dict:
    c, r, seed, w = a
    sys.setrecursionlimit(20000)
    side, mid, how = CASES[c]
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); got = match(pos, tall, side, mid)
    hold = [k for k, _ in got]; facs = H.LINE if mid else H.BASE
    strap = [k >= 0 and z is not None for k, z in got]
    grip_h = [min(max(BEST*h, LO), HI) if z == ANY else z for (_, z), h in zip(got, tall)]
    mult = [None if k < 0 else H.BARK if not q else H.STRAP if how == "old" else 1.0 for k, q in zip(hold, strap)]
    hang = None if how == "old" else [law(z, how, w) if q else None for z, q in zip(grip_h, strap)]
    o = sd.simulate(pos, hold, d.Layout(c, facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, hang=hang)
    top = lambda v: S.mean(sorted(v, reverse=True)[:max(1, len(v)//10)])
    p, m = o["pp"]["press"], o["pp"]["move"]; cm = [100*x for x in m]
    return {"press": S.mean(p), "top": top(p), "move": S.mean(cm), "movetop": top(cm), "unheld": 100*S.mean(k < 0 for k in hold),
            "mstrap": S.mean([x for x, q in zip(cm, strap) if q] or [0.0])}


def judge(R: dict) -> None:
    m = lambda c, r, k, w=100: S.mean(R[c, r, s, w][k] for s in SEEDS)
    pct = lambda a, b, r, k, w=100: [100*x/m(b, r, k, w) for x in ci([R[a, r, s, w][k]-R[b, r, s, w][k] for s in SEEDS])]
    f = lambda v: f"{v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）"
    def show(c: str, r: float, w: int) -> None:
        print(f"   {c:6s} 体のずれ 平均 {m(c, r, 'move', w):5.2f} cm {f(pct(c, 'NOW', r, 'move', w))} 上位1割 {m(c, r, 'movetop', w):5.2f} cm {f(pct(c, 'NOW', r, 'movetop', w))}"
              f" ｜ 押される力 平均 {m(c, r, 'press', w):5.2f} N {f(pct(c, 'NOW', r, 'press', w))} 上位1割 {f(pct(c, 'NOW', r, 'top', w))} ｜ つかまれない {m(c, r, 'unheld', w):.1f}% ｜ つり革の人のずれ {m(c, r, 'mstrap', w):.2f} cm")
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両（W＝100 N、差は NOW から）")
        for c in CASES: show(c, r, 100)
        print(f"      三角形の分 LONGV−LONG1：体のずれ {f(pct('LONGV', 'LONG1', r, 'move'))}  押される力 {f(pct('LONGV', 'LONG1', r, 'press'))}")
    for w in (50, 200):
        print(f"\n267人/両（W＝{w} N）")
        for c in EXTRA: show(c, 1.5, w)
    tri = pct("LONGV", "LONG1", 1.5, "move"); pick = "LONGV" if tri[0] <= -10 and tri[2] < 0 else "LONG1"
    q = lambda a, b, k: pct(a, b, 1.5, k)
    P = {"T1": q("NOW", "OLD", "move")[1] > 0, "T2": tri[2] < 0, "T3": q("LONGV", "NOW", "press")[2] < 0, "T4": q("LONG1", "NOW", "press")[2] < 0,
         "T5": abs(q("LONGV", "LONG1", "press")[0]) < 10, "T6": all(m("NOW", 1.5, "move", w) > m("LONG1", 1.5, "move", w) > m("LONGV", 1.5, "move", w) for w in (50, 200))}
    print()
    for k, v in P.items(): print(k, "当たり" if v else "外れ")
    good = [k for k in ("move", "press") if q(pick, "NOW", k)[0] <= -10 and q(pick, "NOW", k)[2] < 0]
    print("決め方：採る形", pick, "／主役の候補" if good else "／主役とは呼ばない", good)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        import json, confirm_brace as B
        old = {tuple(json.loads(k)): v for k, v in (json.loads(x) for x in open("RESULTS_brace_part.jsonl", encoding="utf-8") if x.strip())}
        for j in (("STRAP", 1.5, 68000), ("SIG1.6", 1.25, 68001)): n = B.job(list(j)); print(j, all(n[k] == old[j][k] for k in n))
        sys.exit()
    if sys.argv[1:] == ["smoke"]:
        for c in CASES: print(c, {k: round(v, 2) for k, v in job([c, 1.5, 2, 100]).items()}, flush=True)
        sys.exit()
    jobs = [[c, r, s, 100] for s in SEEDS for r in RATES for c in CASES] + [[c, 1.5, s, w] for s in SEEDS for w in (50, 200) for c in EXTRA]
    out = run(job, jobs, PART)
    if out: judge({tuple(j): o for j, o in zip(jobs, out)})
