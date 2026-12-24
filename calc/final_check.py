"""最終形（先の半径6cm、下を10mmに巻く、急ブレーキ対応の束ね方、鋼のワイヤーの芯）を、今の net_shape.py の形で確かめ直す。出力 EXPLORE_final.txt"""
import json, math, numpy as np, net_shape as S, diag_double2 as Q, diag_upper as U, diag_hang as H, diag_wrap as W
num = {tuple(tuple(p) for p in s): v for s, v in json.load(open("net_double_brake.json"))}
g = Q.setup(); print("束ね方が形に当てはまった種類", sum(1 for s in set(g[4]) if s in num), "/", len(num))
U.g, U.XX, U.hg, U.F, U.look = U.prep(); U.report("最終形", num)
W.seg = [(a, b) for a, b, _ in S.CELL]; W.z, W.r = zip(*S.LO); W.rd = lambda q: np.interp(q, W.z, W.r); print("穴（10mmに巻いた後、下の段から）", " ".join(f"{x:.1f}" for x in W.holes(S.WRAP)), "cm")
H.g = g; tips, X = g[0], g[1]; RG = [[i for i in range(len(X)) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]; wire = (200e9*math.pi*.002**2/4, 200e9*math.pi*.002**4/64*1e-3)
for name, down in (("静かにぶら下がる", H.W), ("急にぶら下がる", 2*H.W)):
    r = H.go(num, [[(RG[k], (0, 0, -down)), (RG[k], (128*cx, 128*cy, 0))] for k in mid for cx, cy in dirs], 1., wire)
    print(f"芯あり・{name}：力÷限界 {max(x['comp'] for x in r)/4:.2f} 応力 {max(x['sig'] for x in r):.0f}MPa 芯 {max(x['core'] for x in r):.0f}N")
L = sum(np.linalg.norm(b-a) for a, b in W.seg if S.low(a, b)); add = math.pi/4*(.010**2-.003**2); print(f"巻く布：1両 傘{add/.15e-3*L*110/1.018:.0f}本分、重さ +{add*L*1400*110:.0f}kg")
