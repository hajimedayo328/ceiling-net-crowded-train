"""探索：傷のある骨（強さ350MPa、仮定）でも20年もつように、きつい骨だけ束ねを足す（今の形＝列90cm版）。
目標：急ブレーキで応力 ≤ 188MPa（diag_fatigue.py の b=0.107 で20年に必要な0.80倍。いつもの応力はブレーキの64/112倍なので ≤108MPa も同時に満たす）、力÷限界 ≤ 0.6。最大4本。
始めは今の束ね方（net_double_brake_r90.json）。出力は net_double_fatigue_r90.json（候補。net_shape の標準は変えない）。"""
import json, math, numpy as np, net_shape as S, diag_upper as U, diag_double2 as Q, diag_hang as H, diag_fatigue as Fg
assert S.ROWS == (.9, 1.4, 1.9)
TGT, NMAX = 188., 4
num0 = {tuple(tuple(p) for p in s): v for s, v in json.load(open(S._f))}; num = dict(num0)
U.report("今の束ね方", num0)
for it in range(30):
    sb, bb = U.solve(num); w = [s for s in sb if (sb[s] > TGT or bb[s] > U.BUCK_MAX) and num.get(s, 1) < NMAX]
    if not w: break
    num = {**num, **{s: num.get(s, 1)+1 for s in w}}
sb, bb = U.solve(num); sn, _ = U.solve(num, U.NOW); over = [s for s in sb if sb[s] > TGT or bb[s] > U.BUCK_MAX]
U.report(f"疲労対応（{len(num)}種類を束ねる、{it}回）", num)
print("  本数ごとの種類", {n: sum(1 for v in num.values() if v == n) for n in (2, 3, 4)}, " 増やした種類", sum(1 for s in num if num[s] != num0.get(s, 1)), " 目標を超える骨", len(over))
print("  束ねる骨の高さ", sorted({round(max(s[0][2], s[1][2]), 2) for s in num if num[s] != num0.get(s, 1)}))
json.dump([[list(map(list, s)), v] for s, v in num.items()], open("net_double_fatigue_r90.json", "w"))
g = U.g; tips, X = g[0], g[1]; mv = Q.solve(g, num)[0]; print(f"  網の先の動き {mv:.3f}mm")
RG = [[i for i in range(len(X)) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]; wire = (200e9*math.pi*.002**2/4, 200e9*math.pi*.002**4/64*1e-3); H.g = g
r = H.go(num, [[(RG[k], (0, 0, -2*H.W)), (RG[k], (128*cx, 128*cy, 0))] for k in mid for cx, cy in dirs], 1., wire); print(f"  芯あり・急にぶら下がる：力÷限界 {max(x['comp'] for x in r)/4:.2f} 応力 {max(x['sig'] for x in r):.0f}MPa")
print("\n疲労（一番きつい骨、diag_fatigue.py と同じ回数）：強さ ／ b ／ 今の束ね方 → 疲労対応")
s0b, _ = U.solve(num0); s0n, _ = U.solve(num0, U.NOW)
def life(snm, sbm, Sx, b): return Fg.years(Sx, b, [(n, s/Fg.SN*snm if "急" not in n else sbm, c) for n, s, c in Fg.LOADS])
for Sx in (700., 350.):
    for b in (.10, .107):
        # 骨ごとに寿命を出して一番短いもの（いつもと急ブレーキは同じ骨の値を組にする）
        y0 = min(life(s0n[k], s0b[k], Sx, b) for k in s0b); y1 = min(life(sn[k], sb[k], Sx, b) for k in sb)
        print(f"  {Sx:.0f}MPa ／ {b:.3f} ／ {y0:,.1f}年 → {y1:,.1f}年", flush=True)
