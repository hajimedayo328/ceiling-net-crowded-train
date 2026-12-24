"""PREREGISTER_height.md の H56。実行: python -X utf8 -u confirm_height.py [smoke]"""
import random, statistics as S, sys
from multiprocessing import Pool
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_station as st                  # sd.simulate に1駅分の揺れが付く
from confirm_fatigue3 import GAPS
from confirm_grip import BASE, LINE, NB, STRAP, BARK, A1, A2, DELAY, ci
from resume_pool import run

# 令和5年 国民健康・栄養調査 第14表（平均, 標準偏差）cm。20・30・40・50・60代
MEN = ((170.3, 6.3), (171.5, 5.4), (171.2, 5.8), (170.5, 6.3), (168.6, 5.3))
WOMEN = ((157.6, 5.6), (158.4, 5.7), (158.5, 5.5), (157.5, 5.5), (155.0, 5.4))
SIDE, MIXED, STOW, SHOES, HALFBAR = 163.0, (150.0, 160.0, 170.0, 180.0), 180.0, 2.5, 2.0
GOOD, LOOSE = (0.90, 1.05), (0.85, 1.15)
NC = len(LINE)-NB
# 形: (真ん中の高さの並び。None は動かせる、() は真ん中無し, つかまった時の硬さ, 固まるか)
CASES = {"NOW": ((), STRAP, False), "BAR165": ((165.0,), BARK, False), "BAR180": ((180.0,), BARK, False),
         "BARMIX": (MIXED, BARK, False), "STRAPMIX": (MIXED, STRAP, False), "MOVE": (None, STRAP, True)}
RATES = (1.25, 1.5, 1.75); SEEDS = range(71000, 71040); PART = "RESULTS_height_part.jsonl"


def people(n: int, seed: int, men: float) -> list:
    g = random.Random(seed+700000)
    return [g.gauss(*(MEN if g.random() < men else WOMEN)[g.randrange(5)]) for _ in range(n)]


def match(pos: list, tall: list, case: str, band: tuple, r: float, stow: float = STOW) -> list:
    """近さと高さの両方が合う持ち手への最大の割り当て。"""
    hs = CASES[case][0]; facs = BASE if hs == () else LINE
    def fits(k: int, h: float) -> bool:
        if k < NB:
            return facs[k].kind == "pole" or band[0]*h <= SIDE <= band[1]*h
        return r*h >= stow if hs is None else band[0]*h <= hs[(k-NB) % len(hs)] <= band[1]*h
    slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
    adj = [[s for s, k in enumerate(slots) if facs[k].near(x, y) and fits(k, h)] for (x, y), h in zip(pos, tall)]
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
    return hold


def board(r: float, seed: int) -> list:
    pos = d.board(round(r*d.CAP)-d.N_SEATS, random.Random(seed), tf.B0); d.relax(pos, tf.B0); return pos


def geo(a: tuple) -> dict:
    rate, seed = a
    sys.setrecursionlimit(20000)
    pos = board(rate, seed); out = {}
    for tag, men, band, r, stow in (("主", .5, GOOD, 1.15, 180.0), ("男65%", .65, GOOD, 1.15, 180.0), ("ゆるい範囲", .5, LOOSE, 1.15, 180.0), ("r1.10", .5, GOOD, 1.10, 180.0),
                                     ("r1.20", .5, GOOD, 1.20, 180.0), ("しまう190", .5, GOOD, 1.15, 190.0), ("しまう170", .5, GOOD, 1.15, 170.0)):
        tall = people(len(pos), seed, men)
        for c in CASES:
            h = match(pos, tall, c, band, r, stow); sh = [x < 0 for x, t in zip(h, tall) if t < 155]
            out[f"{tag}|{c}"] = (100*S.mean(x < 0 for x in h), 100*S.mean(sh) if sh else 0.0)
    return out


def job(a: list) -> dict:
    c, rate, seed = a
    sys.setrecursionlimit(20000)
    pos = board(rate, seed); tall = people(len(pos), seed, .5); hold = match(pos, tall, c, GOOD, 1.15)
    hs, k, hard = CASES[c]
    mult = [None if h < 0 else (BARK if BASE[h].kind == "pole" else STRAP) if h < NB else k for h in hold]
    grip = [dict(a1=A1, a2=A2, delay=DELAY, k=[(BARK-STRAP)*d.K_A if h >= NB else 0.0 for h in hold])] if hard else None
    facs = BASE if hs == () else LINE
    o = sd.simulate(pos, hold, d.Layout(c, facs, tf.B0.panels), random.Random(seed+500000), near_gaps=GAPS, stiff_mult=mult, grip=grip)
    p = o["pp"]["press"]; t = sorted(p, reverse=True)[:max(1, len(p)//10)]
    return {"press": S.mean(p), "top": S.mean(t), "unheld": 100*S.mean(h < 0 for h in hold)}


f = lambda v, u: f"{v[0]:+.1f}{u}（{v[1]:+.1f}〜{v[2]:+.1f}）"


def judge(G: dict, R: dict) -> None:
    g = lambda r, key, i=0: [G[r, s][key][i] for s in SEEDS]
    diff = lambda r, a, b, tag="主": ci([x-y for x, y in zip(g(r, f"{tag}|{a}"), g(r, f"{tag}|{b}"))])
    for r in RATES:
        print(f"\nA {round(r*d.CAP)}人/両 つかまれない人の割合（%）")
        for tag in ("主", "男65%", "ゆるい範囲", "r1.10", "r1.20", "しまう190", "しまう170"):
            print(f"   {tag:6s}", "  ".join(f"{c} {S.mean(g(r, f'{tag}|{c}')):5.1f}" for c in CASES))
        print("   155cm未満", "  ".join(f"{c} {S.mean(g(r, f'主|{c}', 1)):5.1f}" for c in CASES))
    crowd = [h for s in range(200) for h in people(200, s, .5)]
    hit = {H: 100*S.mean(h+SHOES > H-HALFBAR for h in crowd) for H in (150, 160, 165, 170, 180, 190)}
    ok = {H: 100*S.mean(GOOD[0]*h <= H <= GOOD[1]*h for h in crowd) for H in range(145, 191, 5)}
    print("\n通路を歩く時に頭が当たる人（%）", {k: round(v, 1) for k, v in hit.items()})
    print("その高さを無理なく持てる人（%）", {k: round(v, 1) for k, v in ok.items()})
    print("しまった時に手が届く人（%、r＝1.15）", {w: round(100*S.mean(1.15*h >= w for h in crowd), 1) for w in (170, 180, 190)})
    BS = SEEDS[:12]; m = lambda c, r, k: S.mean(R[c, r, s][k] for s in BS)
    pct = lambda a, b, r, k: [100*x/m(b, r, k) for x in ci([R[a, r, s][k]-R[b, r, s][k] for s in BS])]
    for r in (1.5, 1.75):
        print(f"\nB {round(r*d.CAP)}人/両")
        for c in CASES: print(f"   {c:9s} 平均 {m(c, r, 'press'):6.2f} N  対NOW {f(pct(c, 'NOW', r, 'press'), '%')}  上位1割 {f(pct(c, 'NOW', r, 'top'), '%')}  つかまれない {m(c, r, 'unheld'):.1f}%")
    fixed = ("BAR165", "BAR180", "BARMIX", "STRAPMIX"); best = min(fixed, key=lambda c: S.mean(g(1.5, f"主|{c}"))); bp = min(fixed, key=lambda c: m(c, 1.5, "press"))
    a, b = diff(1.5, "MOVE", best), pct("MOVE", bp, 1.5, "press")
    print(f"\n267人 MOVE−{best}（つかまれない人が一番少ない固定）：{f(a, 'pt')}\n267人 MOVE−{bp}（押される力が一番小さい固定）：{f(b, '%')}")
    P = {"S1": diff(1.5, "BAR180", "BAR165")[1] > 0, "S2": hit[165] >= 50, "S3": all(diff(1.5, "MOVE", c)[2] < 0 for c in ("BARMIX", "STRAPMIX")), "S4": a[0] > -5,
         "S5": all(S.mean(g(1.5, f"主|{c}", 1)) > S.mean(g(1.5, f"主|{c}")) for c in fixed), "S6": -10 < b[0] < 0}
    for k, v in P.items(): print(k, "当たり" if v else "外れ")
    print("決め方：", "MOVE を主役の候補にする" if (a[0] <= -5 and a[2] < 0) or (b[0] <= -10 and b[2] < 0) else "固定を選ぶ")


if __name__ == "__main__":
    if sys.argv[1:] == ["smoke"]:
        print({k: [round(x, 1) for x in v] for k, v in geo((1.25, 3)).items() if k.startswith("主")}); print(NB, NC); sys.exit()
    jobs = [[c, r, s] for s in SEEDS[:12] for r in (1.5, 1.75) for c in CASES]
    out = run(job, jobs, PART)
    keys = [(r, s) for r in RATES for s in SEEDS]
    with Pool(4) as p: G = dict(zip(keys, p.map(geo, keys)))
    if out: judge(G, {tuple(j): o for j, o in zip(jobs, out)})
