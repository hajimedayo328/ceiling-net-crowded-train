"""探索：網目を粗くした時の固さと傘の本数、1か所だけ切り離した時との差（となりと支え合うか）。骨3mm・30GPa、横64N、高さ1.50m。"""
import math, numpy as np, net_shape as S, diag_net as D
def run(tips, c, cells, E=30e9, dia=.003):
    X, el = D.build(tips, cells); hx = np.array([[t[0]+p[0], t[1]+p[1]] for t in tips for p in S.HEX[1::2]]); fx = [i for i, p in enumerate(X) if p[2] > S.ZT-1e-6 and np.min(np.linalg.norm(hx-p[:2], axis=1)) < 1e-3]; ids = [i for i, p in enumerate(X) if abs(p[2]-1.5) < 1e-6 and np.linalg.norm(p[:2]-c) < .06]
    f = np.zeros((6*len(X), 4))
    for k in range(4):
        for i in ids: f[6*i, k] = 64*math.cos(k*math.pi/4)/len(ids); f[6*i+1, k] = 64*math.sin(k*math.pi/4)/len(ids)
    U, ax, sg = D.solve(X, el, E, dia, fx, f); ln = sum(np.linalg.norm(X[i]-X[j]) for i, j in el)/len(tips)
    return max(np.hypot(U[[6*i for i in ids], k].mean(), U[[6*i+1 for i in ids], k].mean()) for k in range(4))*1000, ax, sg, ln
lo0, hi0 = [(1.50, .045), (1.56, .050), (1.62, .057), (1.68, .066), (1.74, .078), (1.80, .094)], [(1.80, .094), (1.87, .118), (1.94, .152), (2.00, .196), (2.05, .245)]; patch = [(x, y) for x, y in S.TIPS if 8 < x < 11]; c = min((t for t in patch if t[1] == 1.4), key=lambda t: abs(t[0]-9.5))
S.NLO = 6; V = {"今の形（下5段・上5段）": (lo0, hi0), "上を3段": (lo0, [hi0[0], (1.91, .134), (2.01, .203)]), "上を2段": (lo0, [hi0[0], (1.96, .165)]), "下4段・上2段": ([(1.50, .045), (1.57, .051), (1.64, .060), (1.72, .074), (1.80, .094)], [hi0[0], (1.96, .165)]), "下4段・上1段": ([(1.50, .045), (1.57, .051), (1.64, .060), (1.72, .074), (1.80, .094)], [hi0[0]])}
for nm, (a, b) in V.items():
    S.LO, S.HI = a, b; cells = S.cell(); u, ax, sg, ln = run(patch, c, cells); u1 = run([c], c, cells)[0]
    print(f"{nm}：動き {u:.1f}mm（1か所だけ切り離すと {u1:.1f}mm） 棒の力 {ax:.0f}N 応力 {sg:.0f}MPa ／ 線 約{ln:.1f}m/か所 → 1両 {ln*110:.0f}m・傘 {ln*110/4.8:.0f}本（相鉄の1年分 15042本で {15042/(ln*110/4.8):.0f}両）", flush=True)
