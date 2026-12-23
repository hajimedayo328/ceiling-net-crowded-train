"""探索：吹き出し口の前後の間隔と、座席の前・ドアの前への風の割りふり。
間隔：四角い口を並べた時の風の広がり（Reichardt の重ね合わせ。運動量は足し算できるとする）。人・温度・壁は入れない。広がりの係数は丸い噴流の一般的な値（仮定）を幅を持たせて使う。
割りふり：人が床の広さに同じ密度で立つとして、1人あたりの風をそろえる。前後の混ざりは入れない。
実行: python -X utf8 diag_spacing.py"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.special import erf
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import tokyo_car as t, car_holding as c
from cabin import TOTAL, N_STAND, N_SIT

seats = t.tokyo_seats(); L_SEAT = sum(b-a for a, b in seats); BENCH, SEAT1 = 3.22, 0.46
RACK, UNDER = 0.5*TOTAL, 0.2*TOTAL                       # 荷棚の下5割・座席の下2割（AIR6 と同じ）
OPEN, HT = 2/3, 0.16                                     # 口の割合（残りは骨）と高さ。どの間隔でも口の合計の広さは同じ

def jets(pitch: float, d: float, cm: float = 0.080, cs: float = 0.0874):
    """口から d m 先、口の真ん中の高さでの、風の速さと「出したばかりの空気」の割合。x はベンチ1つ分"""
    n = round(BENCH/pitch); w = OPEN*BENCH/n; xc = (np.arange(n)+.5)*BENCH/n
    u0 = RACK/(2*L_SEAT*OPEN*HT); x = np.linspace(0.23, BENCH-0.23, 600)      # 両端の半席は、口が途切れる影響が出るので除く
    f = lambda k: sum(.5*(erf((x-a+w/2)/(k*d))-erf((x-a-w/2)/(k*d))) for a in xc)*erf(HT/2/(k*d))
    u = u0*np.sqrt(f(cm)); return x, u, np.clip(np.divide(u0*f(cs), u, out=np.zeros_like(u), where=u > 1e-4), 0, 1), u0

print(f"座席の長さ 片側 {L_SEAT:.2f}m（車両 {c.CAR_L}m の {100*L_SEAT/c.CAR_L:.0f}%。荷棚はここにしかない）")
print("間隔 ／ 1ベンチ(7席)の口の数・幅 ／ 30cm先（1列目の顔）：新しい空気の割合 平均・一番少ない所、風 最大 ／ 70cm先（2列目）：平均・一番少ない所")
out = {}
for p in (BENCH/14, SEAT1, 2*SEAT1, BENCH/2, BENCH):
    n = round(BENCH/p); r = {d: jets(p, d) for d in (.3, .7)}; a, b = r[.3], r[.7]
    sens = [jets(p, .3, k*.080, k*.0874)[2].min() for k in (.75, 1.25)]
    out[f"{p:.2f}"] = [float(a[2].min()/a[2].mean()), float(a[2].min())]
    print(f"{100*p:4.0f}cm ／ {n:2d}個・幅{100*OPEN*BENCH/n:3.0f}cm ／ {a[2].mean():.2f}・{a[2].min():.2f}（広がり方を±25%変えると {sens[0]:.2f}〜{sens[1]:.2f}）、{a[1].max():.2f}m/s ／ {b[2].mean():.2f}・{b[2].min():.2f}")
print(f"口から出る速さ {a[3]:.2f} m/s（どの間隔でも同じ）")

w_stand = c.CAR_W-2*c.SEAT_D; A_s, A_d = L_SEAT*w_stand, (c.CAR_L-L_SEAT)*c.CAR_W
d_st = N_STAND*A_d/(A_s+A_d); s_st = N_STAND-d_st; tot = N_STAND+N_SIT; per = 60000*TOTAL/tot
print(f"\n立つ人 {N_STAND:.0f}・座る人 {N_SIT:.0f}：ドアの前 {d_st:.0f}人（全体の {100*d_st/tot:.0f}%）、座席の前と座席 {s_st+N_SIT:.0f}人 ／ 平均 {per:.0f}L/分/人")
def share(name, rack, under, top_even, top_door):
    lf = L_SEAT/c.CAR_L; s = rack+under+top_even*lf; d = top_even*(1-lf)+top_door
    print(f"{name}：座席の前 {60000*TOTAL*s/(s_st+N_SIT):.0f}・ドアの前 {60000*TOTAL*d/d_st:.0f} L/分/人（{d*tot/d_st:.2f}倍）")
share("今（天井から車両全体に同じ）", 0, 0, 1, 0)
share("前の案（荷棚5・座席の下2・天井3を全体に）", .5, .2, .3, 0)
share("天井の3割をドアの前だけに", .5, .2, 0, .3)
share("荷棚4.5・座席の下2・ドアの上3.5", .45, .2, 0, .35)
for m in (1.25, 1.5): print(f"  ドアの前が{m}倍混むなら、ドアの前に要る割合 {100*(m*A_d/(A_s+m*A_d)*N_STAND)/tot:.0f}%")
n54 = 54; q = .45*TOTAL/n54; qu = .2*TOTAL/n54; qd = .35*TOTAL/8
print(f"\n1つ分：荷棚の下 {60000*q:.0f}L/分、30×16cm で {q/.3/.16:.2f}m/s ／ 座席の下 {60000*qu:.0f}L/分、40×10cm で {qu/.4/.1:.2f}m/s ／ ドアの上 {60000*qd:.0f}L/分、130×20cm で {qd/1.3/.2:.2f}m/s（8か所）")

print("\n続いた細長い口に、骨（すき間）を1席46cmごとに入れる場合：すき間 ／ 30cm先の、すき間の正面の新しい空気の割合（口の正面を1として）")
def ribs(g, d, H, k=1.):
    a = np.arange(-20, 21)*SEAT1; w = SEAT1-g; X = np.array([0., SEAT1/2]); cm, cs = .080*k, .0874*k   # 0＝口の正面、半席＝すき間の正面
    f = lambda q: sum(.5*(erf((X-z+w/2)/(q*d))-erf((X-z-w/2)/(q*d))) for z in a)*erf(H/2/(q*d)); s = f(cs)/np.sqrt(np.maximum(f(cm), 1e-12)); return min(1., s[1])/min(1., s[0])
for g in (.02, .04, .06, .08, .10, .15): print(f"  {100*g:3.0f}cm ／ {ribs(g,.3,HT):.2f}（広がり方±25%：{ribs(g,.3,HT,.75):.2f}〜{ribs(g,.3,HT,1.25):.2f}）")
print("\n続いた口の高さ（荷棚の下、風の4.5割）：出る速さ ／ 30cm先・70cm先の風（人がいない時）")
for H in (.08, .12, .16, .20, .24):
    u0 = .45*TOTAL/(2*L_SEAT*H); print(f"  {100*H:.0f}cm ／ {u0:.2f}m/s ／ " + "・".join(f"{u0*np.sqrt(erf(H/2/(.08*d))):.2f}" for d in (.3, .7)))
