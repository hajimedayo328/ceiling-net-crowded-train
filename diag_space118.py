"""探索：今の主案（118か所＝net_shape.ALL）で、乗れる人数・隣の人との距離・目の高さで網が間に入る割合。手順は diag_space.py と同じ（頭の半径8cm・押し広げ400回、仮定）。
網なし（今のつり革）と比べる。種 81000〜81007。"""
import json, statistics as St, numpy as np
from multiprocessing import Pool
import car_dyn as d, diag_space as Sp, net_shape as S
def job(a):
    Sp.TIPS = np.array(S.ALL); return Sp.job(a)
if __name__ == "__main__":
    rates = [1.50, 1.75, 2.00, 2.10, 2.20, 2.30, 2.40, 2.50, 2.60]; seeds = range(81000, 81008)
    jobs = [(c, round(r*d.CAP)-d.N_SEATS, s) for c in (False, True) for r in rates for s in seeds]
    with Pool(4) as p: R = p.map(job, jobs)
    M = {}
    for (c, n, s), o in zip(jobs, R): M.setdefault((c, n), []).append(o)
    json.dump({f"{int(c)}_{n}": v for (c, n), v in M.items()}, open("EXPLORE_space118.json", "w"))
    print("混雑率（立つ人）／ 押し合いの強さ cm/人：網なし・網あり ／ 一番近い人まで（体の中心どうし）cm：網なし・網あり ／ 網の中に頭が残る人 ／ 近い2人のうち目の高さで網が間に入る割合")
    m = lambda L, k: St.mean(x[k] for x in L); ns, base, cone = [], [], []
    for r in rates:
        n = round(r*d.CAP)-d.N_SEATS; a, b = M[False, n], M[True, n]; ns.append(n); base.append(m(a, "sq")); cone.append(m(b, "sq"))
        print(f"{r*100:.0f}%（{n}人）／ {m(a, 'sq'):.2f}・{m(b, 'sq'):.2f} ／ {m(a, 'nn'):.1f}・{m(b, 'nn'):.1f} ／ {m(b, 'viol'):.1f}% ／ {m(b, 'faces'):.0f}%（1人あたり近い相手 {m(b, 'pairs'):.1f}人）", flush=True)
    print("\n今と同じ押し合いで乗れる人数（diag_space3.py と同じ考え方。押し合いが0の混み方では差が出ない）")
    for rate in (2.10, 2.20, 2.30, 2.40, 2.50):
        n0 = round(rate*d.CAP)-d.N_SEATS; s0 = float(np.interp(n0, ns, base)); c = np.maximum.accumulate(np.array(cone)); n1 = float(np.interp(s0, c, ns)); lost = n0-n1
        print(f"{rate*100:.0f}%（1両{n0+d.N_SEATS}人）：今の押し合い {s0:.2f}cm → 網ありで同じ押し合いは {n1+d.N_SEATS:.0f}人、1両で乗れない人 {lost:.1f}人（{100*lost/(n0+d.N_SEATS):.1f}%）")
