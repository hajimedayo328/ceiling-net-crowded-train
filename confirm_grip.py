"""PREREGISTER_grip.md の H52。実行: python -X utf8 -u confirm_grip.py [smoke|judge]"""
import random, statistics as S, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import GAPS
from diag_pattern import chunks, hl, M
from resume_pool import run

BASE = list(tf.B0.facs); LINE = BASE + chunks([hl(M)]); NB = len(BASE)
STRAP, BARK = 1.4, 1.64
A1, A2, DELAY = 0.05*d.G, 0.10*d.G, 0.1
# 形: (真ん中に足すか, つり革の硬さ, 真ん中の硬さ, 固まった後の硬さ（None は固まらない）)
CASES = {"NOW": (False, STRAP, None, None), "STRAP": (True, STRAP, STRAP, None), "BAR": (True, STRAP, BARK, None),
         "SELF": (True, STRAP, STRAP, BARK), "ALLBAR": (True, BARK, BARK, None),
         "SELF2": (True, STRAP, STRAP, 2.0), "ALLBAR2": (True, 2.0, 2.0, None)}
RATES = (1.25, 1.5, 1.75); SEEDS = range(67000, 67020); PART = "RESULTS_grip_part.jsonl"


def job(a):
    c, r, seed = a
    sys.setrecursionlimit(20000)
    line, s0, s1, hard = CASES[c]
    rng = random.Random(seed); pos = d.board(round(r*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    facs = LINE if line else BASE; hold = d.match(pos, facs)
    pole = [h >= 0 and h < NB and facs[h].kind == "pole" for h in hold]
    mult = [None if h < 0 else BARK if p else s0 if h < NB else s1 for h, p in zip(hold, pole)]
    grip = None if hard is None else [dict(a1=A1, a2=A2, delay=DELAY, k=[0.0 if h < 0 or p else (hard-STRAP)*d.K_A for h, p in zip(hold, pole)])]
    o = sd.simulate(pos, hold, d.Layout(c, facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, grip=grip)
    p = o["pp"]["press"]; w = o["pp"]["struct_at"]
    top = sorted(range(len(p)), key=lambda i: -p[i])[:max(1, len(p)//10)]
    return {"press": S.mean(p), "top": S.mean(p[i] for i in top), "max": max(p), "unheld": S.mean(h < 0 for h in hold), "n": len(p),
            "wall": sum(w)/max(sum(p), 1e-9), "walltop": sum(w[i] for i in top)/max(sum(p[i] for i in top), 1e-9)}


def ci(v, k=10000):
    g = random.Random(7); n = len(v); b = sorted(S.mean(g.choices(v, k=n)) for _ in range(k))
    return S.mean(v), b[int(.025*k)], b[int(.975*k)]


def judge(R):
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両")
        for c in CASES:
            q = [R[c, r, s] for s in SEEDS]; m = lambda k: S.mean(x[k] for x in q)
            print(f"   平均 {m('press'):6.2f} N  一番押される1割 {m('top'):6.1f} N  つかまれない {m('unheld')*q[0]['n']:5.1f}人  壁・座席の分 {m('wall')*100:3.0f}%（上位1割 {m('walltop')*100:3.0f}%）  {c}")
        for a, b in (("SELF", "NOW"), ("STRAP", "NOW"), ("SELF", "STRAP"), ("SELF2", "STRAP"), ("BAR", "SELF"), ("BAR", "STRAP"), ("SELF", "ALLBAR"), ("ALLBAR2", "STRAP")):
            print(f"      {a}−{b}  " + "  ".join(f"{n} {x:+.2f}（{lo:+.2f}〜{hi:+.2f}）" for n, k in (("平均", "press"), ("上位1割", "top")) for x, lo, hi in [ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS])]))
    D = lambda a, b, r, k: ci([R[a, r, s][k]-R[b, r, s][k] for s in SEEDS]); m = lambda c, r, k: S.mean(R[c, r, s][k] for s in SEEDS)
    G = {"G1": all(m(c, 1.5, "unheld") <= .2*m("NOW", 1.5, "unheld") for c in ("STRAP", "BAR", "SELF", "ALLBAR")),
         "G2": D("SELF", "NOW", 1.5, "press")[2] < 0, "G3": D("SELF", "NOW", 1.5, "top")[2] < 0, "G4": D("SELF", "STRAP", 1.5, "press")[2] < 0,
         "G5": D("BAR", "SELF", 1.5, "press")[1] > 0, "G6": abs(D("SELF", "NOW", 1.75, "press")[0]) < .15*m("NOW", 1.75, "press"), "G7": D("SELF", "ALLBAR", 1.5, "press")[0] >= 0}
    print(); [print(k, "当たり" if v else "外れ") for k, v in G.items()]
    b = next(e for e in st.PROFILE if e["name"] == "ブレーキ"); t = lambda a: a/b["mag"]*b["up"]
    print(f"余裕（モデルのブレーキ）：今 0秒、固くなる持ち手 {t(.13*d.G)-t(A1)-DELAY:.2f}秒")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("NOW", "SELF"): print(c, job((c, 1.25, 1)))
        sys.exit()
    jobs = [[c, r, s] for s in SEEDS for r in RATES for c in CASES]
    out = run(job, jobs, PART)
    if out: judge({tuple(j): o for j, o in zip(jobs, out)})
