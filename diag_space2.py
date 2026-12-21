"""探索：diag_space.py の続き。180%までは人の円（36cm）のすき間に網が収まり、押し合いが網あり・なしとも0だった。
もっと混んだとき（190〜260%）に、網のせいで押し合いが始まる混雑率が早まるかを見る。手順は diag_space.py と同じ。"""
import statistics as St, json
from multiprocessing import Pool
import car_dyn as d, diag_space as Sp
if __name__ == "__main__":
    rates = [1.90, 2.00, 2.10, 2.20, 2.30, 2.40, 2.50, 2.60]; seeds = range(81000, 81004)
    jobs = [(c, round(r*d.CAP)-d.N_SEATS, s) for c in (False, True) for r in rates for s in seeds]
    with Pool(4) as p: R = p.map(Sp.job, jobs)
    M = {}
    for (c, n, s), o in zip(jobs, R): M.setdefault((c, n), []).append(o)
    print("混雑率（立つ人、1m²あたり）／ 押し合いの強さ cm/人：網なし・網あり ／ 一番近い人まで cm：網なし・網あり ／ 網の中に頭が残る人 ／ 目の高さで網が間に入る割合")
    for r in rates:
        n = round(r*d.CAP)-d.N_SEATS; a, b = M[False, n], M[True, n]; m = lambda L, k: St.mean(x[k] for x in L)
        print(f"{r*100:.0f}%（{n}人、{n/43.4:.1f}人/m²）／ {m(a, 'sq'):.2f}・{m(b, 'sq'):.2f} ／ {m(a, 'nn'):.1f}・{m(b, 'nn'):.1f} ／ {m(b, 'viol'):.1f}% ／ {m(b, 'faces'):.0f}%", flush=True)
    json.dump({f"{int(c)}_{n}": v for (c, n), v in M.items()}, open("EXPLORE_space2.json", "w"))
