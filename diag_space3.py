"""探索：EXPLORE_space2.txt の押し合いの強さから「今と同じ押し合いで乗れる人数」を出し、乗れない人の待ち時間をおおまかに見積もる。
仮定（未確認）：10両編成、1時間に24本（2.5分おき）、朝の一番混む1時間で乗りたい人の数は一定、乗れなかった人は次の電車を待つ（列の長さ＝足りない分の積み上がり）。"""
import json, statistics as St, numpy as np, car_dyn as d
M = {}
for f in ("EXPLORE_space.json", "EXPLORE_space2.json"):
    for k, v in json.load(open(f)).items(): c, n = k.split("_"); M[(c == "1", int(n))] = St.mean(x["sq"] for x in v)
ns = sorted({n for _, n in M}); base = np.array([M[False, n] for n in ns]); cone = np.array([M[True, n] for n in ns])
CARS, TPH = 10, 24
print("今の混み方 ／ 今の押し合い ／ 網ありで同じ押し合いになる人数 ／ 1両で乗れない人 ／ 1本で ／ 1時間で ／ 待ちが増える時間（平均・最後の人）")
for rate in (2.10, 2.20, 2.30, 2.40, 2.50):
    n0 = round(rate*d.CAP)-d.N_SEATS; s0 = float(np.interp(n0, ns, base)); n1 = float(np.interp(s0, cone, ns)); lost = n0-n1; tot = n0+d.N_SEATS
    f = lost/tot; avg, last = 30*f/(1-f), 60*f/(1-f)
    print(f"{rate*100:.0f}%（1両{tot}人）／ {s0:.2f}cm ／ {n1+d.N_SEATS:.0f}人 ／ {lost:.1f}人（{100*f:.1f}%）／ {CARS*lost:.0f}人 ／ {CARS*TPH*lost:.0f}人 ／ {avg:.1f}分・{last:.1f}分")
print("\n全員が乗り込んだ場合（乗れない人は出さず、そのぶん押し合いが強くなる）")
for rate in (2.00, 2.20, 2.40, 2.50):
    n0 = round(rate*d.CAP)-d.N_SEATS; print(f"{rate*100:.0f}%：押し合い {M[False, n0]:.2f} → {M[True, n0]:.2f} cm/人（{100*(M[True, n0]/M[False, n0]-1) if M[False, n0] > 0 else float('inf'):+.0f}%）")
