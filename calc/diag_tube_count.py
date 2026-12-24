"""探索：海綿の筒を何本まで減らせるか（つかまれない人の割合だけ。揺れの計算はしていない）。1本を複数人で持つ。"""
import sys, statistics as S
from dataclasses import replace
import car_dyn as d, confirm_height as H, confirm_hang as G
sys.setrecursionlimit(20000)
POLE = [f for f in H.BASE if f.kind != "strap"]; S0 = next(f for f in H.BASE if f.kind == "strap")
def row(y, step, cap):
    n = round(d.CAR_L/step); return [replace(S0, a=((k+.5)*d.CAR_L/n, y), cap=cap) for k in range(n)]
def rate(sstep, scap, mstep, mcap, r, seeds=range(74000, 74020)):
    side = row(.75, sstep, scap)+row(2.05, sstep, scap); mid = row(1.4, mstep, mcap) if mstep else []
    H.LINE = side+POLE+mid; H.NB = len(side)+len(POLE); out = []
    for s in seeds:
        pos = H.board(r, s); tall = H.people(len(pos), s, .5)
        out.append(100*S.mean(k < 0 for k, _ in G.match(pos, tall, G.ANY, G.ANY)))
    return len(side)+len(mid), S.mean(out)
if __name__ == "__main__":
    for a in ((.35, 1, .30, 1), (.70, 2, .60, 2), (.70, 2, .70, 2), (.70, 3, .70, 3), (.90, 3, .90, 3), (1.05, 3, 1.05, 3), (.35, 1, .70, 3), (.35, 1, 1.05, 3), (.35, 1, None, 0)):
        v = [rate(*a, r) for r in (1.25, 1.5, 1.75)]
        print(f"横 {a[0]*100:.0f}cmおき{a[1]}人 真ん中 {'なし' if not a[2] else f'{a[2]*100:.0f}cmおき{a[3]}人'}：筒 {v[0][0]}本 {v[0][0]*.2:.0f}kg つかまれない 222人 {v[0][1]:.1f}% 267人 {v[1][1]:.1f}% 312人 {v[2][1]:.1f}%", flush=True)
