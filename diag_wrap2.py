"""探索：巻いて太くした分だけ穴が狭まるのを、先の半径を広げて取り戻せるか。網の動き・骨の力÷限界（布の固さは入れない＝控えめ）も。"""
import json, sys, numpy as np, net_shape as S, diag_net as D, diag_double2 as Q, diag_wrap as W
num = {tuple(tuple(p) for p in s): 2 for s in json.load(open("net_double.json"))}
print("\n先の半径 ／ 巻く太さ ／ 穴（下の段から、cm） ／ 動き ／ 骨の力÷限界（固い） ／ 下の部分の骨の長さ")
for r0 in (.050, .055, .060):
    S.LO = [(float(z), float(r0+(.094-r0)*((z-1.55)/.25)**1.5)) for z in np.linspace(1.55, 1.80, 4)]; S.CELL = S.cell(); D.build.__defaults__ = (S.CELL,)
    W.seg = [(a, b) for a, b, _ in S.CELL]; W.z, W.r = zip(*S.LO); W.rd = lambda q: np.interp(q, W.z, W.r)
    g = Q.setup(); mv, rat, *_ = Q.solve(g, num); L = sum(np.linalg.norm(b-a) for a, b in W.seg if max(a[2], b[2]) <= 1.80+1e-6)
    for Dm in (.003, .008, .010):
        print(f"{r0*100:.1f}cm ／ {Dm*1000:.0f}mm ／ {' '.join(f'{x:.1f}' for x in W.holes(Dm/2))} ／ {mv:.2f}mm ／ {max(q for q, _ in rat.values())/4:.2f} ／ {L:.2f}m", flush=True)
