"""PREREGISTER_brace.md の H53。実行: python -X utf8 -u confirm_brace.py [smoke|judge]"""
import random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import GAPS
from confirm_grip import LINE, NB, STRAP, BARK, A1, A2, DELAY, ci
from resume_pool import run

MUSCLE, LATE = 0.13, 0.30                     # 合図から筋肉が働くまで、合図が無い人の遅れ（秒、仮定）
FAST = DELAY + MUSCLE; SLOW = FAST + LATE
# 形: (持ち手が固まるか, 踏ん張りの倍率 b, つかまる人が踏ん張り始める時刻)。つかまれない人は合図を受けないので、いつも SLOW
CASES = {"STRAP": (False, 1.0, None), "SELF": (True, 1.0, None),
         **{f"SIG{b}": (True, b, FAST) for b in (1.1, 1.2, 1.3, 1.6)},
         **{f"LATE{b}": (False, b, SLOW) for b in (1.2, 1.6)}, **{f"BODY{b}": (False, b, FAST) for b in (1.2, 1.6)}}
RATES = (1.25, 1.5, 1.75); SEEDS = range(68000, 68012); PART = "RESULTS_brace_part.jsonl"


def job(a: list) -> dict:
    c, r, seed = a
    sys.setrecursionlimit(20000)
    hard, b, when = CASES[c]
    rng = random.Random(seed); pos = d.board(round(r*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    hold = d.match(pos, LINE); held = [h >= 0 for h in hold]
    pole = [h >= 0 and h < NB and LINE[h].kind == "pole" for h in hold]
    mult = [None if not h else BARK if p else STRAP for h, p in zip(held, pole)]
    grip = [dict(a1=A1, a2=A2, delay=DELAY, k=[(BARK-STRAP)*d.K_A if h and not p else 0.0 for h, p in zip(held, pole)])] if hard else []
    if b > 1:
        k = (b-1)*d.K_A
        grip += [dict(a1=A1, a2=A2, delay=when, k=[k if h else 0.0 for h in held]),
                 dict(a1=A1, a2=A2, delay=SLOW, k=[0.0 if h else k for h in held])]
    o = sd.simulate(pos, hold, d.Layout(c, LINE, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, grip=grip or None)
    p = o["pp"]["press"]; top = sorted(p, reverse=True)[:max(1, len(p)//10)]
    return {"press": S.mean(p), "top": S.mean(top), "move": o["move_top10"], "unheld": sum(not h for h in held)}


def judge(R: dict) -> None:
    D = lambda a, b, r, k: ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS]); m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS)
    pct = lambda a, b, r, k: [100*x/m(b, r, k) for x in D(a, b, r, k)]
    show = lambda a, b, r: "  ".join(f"{n} {x:+.1f}%（{lo:+.1f}〜{hi:+.1f}）" for n, k in (("平均", "press"), ("上位1割", "top"), ("体のずれ", "move")) for x, lo, hi in [pct(a, b, r, k)])
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両")
        for c in CASES:
            print(f"   {c:8s} 平均 {m(c, r, 'press'):6.2f} N  上位1割 {m(c, r, 'top'):6.1f} N  体のずれ {m(c, r, 'move')*100:5.2f} cm  対STRAP {show(c, 'STRAP', r)}")
        for b in (1.2, 1.6):
            print(f"      早く踏ん張る分 BODY{b}−LATE{b}：{show(f'BODY{b}', f'LATE{b}', r)}")
            print(f"      仕組み全体 SIG{b}−LATE{b}：{show(f'SIG{b}', f'LATE{b}', r)}")
            print(f"      体が自分で同じ早さに気づくなら SIG{b}−BODY{b}：{show(f'SIG{b}', f'BODY{b}', r)}")
    g = {b: pct(f"SIG{b}", "STRAP", 1.5, "press")[0] for b in (1.1, 1.2, 1.3, 1.6)}; g[1.0] = pct("SELF", "STRAP", 1.5, "press")[0]
    bs = sorted(g); need = next((x+(y-x)*(-10-g[x])/(g[y]-g[x]) for x, y in zip(bs, bs[1:]) if g[x] > -10 >= g[y]), None if g[1.0] > -10 else 1.0)
    print("\n267人で STRAP より10%減るのに要る踏ん張り b* =", None if need is None else round(need, 2))
    P = {"P1": D("SIG1.2", "STRAP", 1.5, "press")[2] < 0, "P2": need is None or need > 1.23, "P3": D("SIG1.2", "SELF", 1.5, "press")[2] < 0,
         "P4": abs(pct("BODY1.2", "LATE1.2", 1.5, "press")[0]) < 3, "P5": abs(pct("BODY1.6", "LATE1.6", 1.5, "press")[0]) < 5,
         "P6": -pct("SIG1.2", "STRAP", 1.75, "press")[0] < -pct("SIG1.2", "STRAP", 1.5, "press")[0]}
    for k, v in P.items(): print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("STRAP", "SELF", "SIG1.2", "LATE1.2", "BODY1.2", "SIG1.6"): print(c, {k: round(v, 4) for k, v in job([c, 1.5, 2]).items()}, flush=True)
        sys.exit()
    jobs = [[c, r, s] for s in SEEDS for r in RATES for c in CASES]
    out = run(job, jobs, PART)
    if out: judge({tuple(j): o for j, o in zip(jobs, out)})
