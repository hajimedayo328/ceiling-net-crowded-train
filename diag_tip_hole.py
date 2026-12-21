"""探索：下の端155cmにした時の段数と、穴の大きさ（先を包むクッション込み）・固さ（1か所、3mmの骨）。"""
import math, numpy as np, net_shape as S, diag_netpattern as P
from scipy.spatial import cKDTree
def holes(lo, n, cush):
    S.LO, S.NLO = lo, n; seg = S.cell(); Pt = np.array([a*(1-t)+b*t for a, b, _ in seg for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b-a)/.002)))]); T = cKDTree(Pt); z, r = zip(*lo); rd = lambda q: np.interp(q, z, r); th = np.arange(0, 2*math.pi, math.pi/90); out = []
    for a, b in zip(z, z[1:]):                           # 段ごとの一番大きい穴
        best = 0
        for q in np.linspace(a, b, 40):
            Q = np.c_[rd(q)*np.cos(th), rd(q)*np.sin(th), np.full(len(th), q)]; d = T.query(Q)[0]-.0015; d = np.minimum(d, q-z[0]-cush); best = max(best, d.max())
        out.append(200*best)
    return out
for n in (4, 6):
    for m in (2, 3):
        for r0 in (.045, .05, .055):
            lo = [(float(z), float(r0+(.094-r0)*((z-1.55)/.25)**1.5)) for z in np.linspace(1.55, 1.8, m+1)]; print(f"周り{n}×{m}段 先の半径{r0*100:.1f}cm 穴（下の段から）", " ".join(f"{h:.1f}" for h in holes(lo, n, .012)), "cm")
