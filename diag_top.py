"""探索：一番押される1割は誰で、どこにいるか。今のつり革（NOW）と網（N155、K＝64/0.001219）で、一人ずつの押される力と、
つかまり方（網・ポール・握り棒・つり革・なし）・場所（座席の前／ドアの前／真ん中の通路）・身長・押された力のうち壁や座席から来た分を見る。種80000〜80011。"""
import sys, json, random, statistics as St
from collections import Counter
from dataclasses import replace
from multiprocessing import Pool
import car_dyn as d, sim_dir as sd, confirm_tako_feet as tf, confirm_hang as G, confirm_height as H, diag_tube_count as T, net_shape as NS, confirm_tip as T62
LAST = {}
def where(x, y):
    if any(abs(x-c) < d.DOOR_HALF+.3 for c in d.DOORS) and (y < .7 or y > d.CAR_W-.7): return "ドアの前"
    if y < .9 or y > d.CAR_W-.9: return "座席の前"
    return "真ん中"
def job(a):
    c, r, s = a; base = sd.simulate
    def cap(*x, **k): o = base(*x, **k); LAST["o"] = o; LAST["hold"] = x[1]; LAST["facs"] = x[2].facs; return o
    sd.simulate = cap
    try:
        if c == "NOW": T62.job(["NOW", r, s])
        else: T62.K = 64/.001219; T62.job(["N155", r, s])
    finally: sd.simulate = base
    o, hold, facs = LAST["o"], LAST["hold"], LAST["facs"]; pos = H.board(r, s); tall = H.people(len(pos), s, .5); pp = o["pp"]
    kind = lambda h: "なし" if h < 0 else ("網" if c != "NOW" and facs[h].kind not in ("pole",) and h < len(NS.TIPS) else str(facs[h].kind))
    return [{"press": pp["press"][i], "struct": pp["struct_at"][i], "kind": kind(h), "where": where(*pos[i]), "tall": tall[i], "x": pos[i][0], "y": pos[i][1]} for i, h in enumerate(hold)]
if __name__ == "__main__":
    SEEDS, RS = T62.SEEDS, (1.5, 1.75); jobs = [(c, r, s) for c in ("NOW", "NET") for r in RS for s in SEEDS]
    with Pool(4) as p: R = p.map(job, jobs)
    M = dict(zip(jobs, R)); json.dump({"_".join(map(str, k)): o for k, o in M.items()}, open("EXPLORE_top.json", "w"))
    for r in RS:
        for c in ("NOW", "NET"):
            tops, alls = [], []
            for s in SEEDS:
                L = M[c, r, s]; n = max(1, len(L)//10); srt = sorted(L, key=lambda q: -q["press"]); tops += srt[:n]; alls += L
            tot = sum(q["press"] for q in alls); ttop = sum(q["press"] for q in tops)
            print(f"\n{round(r*d.CAP)}人・{'今のつり革' if c == 'NOW' else '網'}：上位1割の人が全員の押される力の {100*ttop/tot:.0f}% を受ける。上位1割の平均 {St.mean(q['press'] for q in tops):.1f}N、壁・座席から来た分 {100*sum(q['struct'] for q in tops)/max(ttop,1e-9):.0f}%")
            for key in ("kind", "where"):
                ca, ct = Counter(q[key] for q in alls), Counter(q[key] for q in tops)
                print(f"  {key}：" + "、".join(f"{k} 全体{100*ca[k]/len(alls):.0f}%→上位1割{100*ct[k]/len(tops):.0f}%（平均{St.mean([q['press'] for q in alls if q[key] == k]):.1f}N）" for k in sorted(ca, key=lambda k: -ca[k])))
            print(f"  身長：全体{St.mean(q['tall'] for q in alls):.1f}cm・上位1割{St.mean(q['tall'] for q in tops):.1f}cm ／ 155cm未満の割合 全体{100*St.mean(q['tall'] < 155 for q in alls):.0f}%・上位1割{100*St.mean(q['tall'] < 155 for q in tops):.0f}%", flush=True)
