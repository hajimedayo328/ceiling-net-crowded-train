"""探索：伸ばした折り紙の筒の下の輪に、横の力（と体重の一部の下向きの力）をかけて、途中で畳まれないか。
節は自由に回る（折り目のまま）。傘の骨 直径3mm・E=30GPa（仮定）。棒は曲がらないとして伸び縮みだけ。大きな変形まで追う。"""
import math, numpy as np, diag_kresling as K, diag_snap as S
from scipy.optimize import minimize
EA = 30e9*math.pi*.003**2/4
def go(deg, fx, fz, soft=1.0, n=5):
    t1 = math.radians(deg); h, _ = K.size(n, .05, t1); m = 2*round(.45/h/2); X, el, kind, _ = K.build(n, .05, t1, m); el = np.array(el); L0 = np.linalg.norm(X[el[:, 1]]-X[el[:, 0]], axis=1)
    k = np.array([EA*(1 if q == "輪" else soft) for q in kind])/L0; fr = X[:, 2] < -1e-9; low = X[:, 2] < X[:, 2].min()+1e-6; worst = []
    for ph in np.arange(0, math.pi/n*2, math.pi/n/2):
        Y = X.copy()
        for s in np.linspace(.1, 1, 10):
            F = np.zeros_like(X); F[low] = s*np.array([fx*math.cos(ph), fx*math.sin(ph), -fz])/low.sum()
            def fun(v):
                Z = X.copy(); Z[fr] = X[fr]+v.reshape(-1, 3)*1e-3; d = Z[el[:, 1]]-Z[el[:, 0]]; l = np.linalg.norm(d, axis=1); e = l-L0; g = (k*e/l)[:, None]*d; G = np.zeros_like(X); np.add.at(G, el[:, 1], g); np.add.at(G, el[:, 0], -g)
                return .5*(k*e*e).sum()-(F*(Z-X)).sum(), (G-F)[fr].ravel()*1e-3
            r = minimize(fun, ((Y-X)[fr]*1e3).ravel(), jac=True, method="L-BFGS-B", options=dict(maxiter=20000, maxfun=40000, maxcor=40, ftol=1e-15, gtol=1e-7)); Y = X.copy(); Y[fr] += r.x.reshape(-1, 3)*1e-3
            u = (Y-X)[low].mean(0); d = np.linalg.norm(Y[el[:, 1]]-Y[el[:, 0]], axis=1)-L0
            if np.hypot(*u[:2]) > .08 or abs(u[2]) > .05: worst.append((s, 999, 0)); break
        else: worst.append((1, 1000*np.hypot(*u[:2]), (k*d).min()))
    return m, h, L0.sum(), min(w[0] for w in worst), max(w[1] for w in worst), min(w[2] for w in worst)
if __name__ == "__main__":
    for deg, soft in ((10, 1), (10, 5.32e-3), (30, 1), (40, 1), (43, 1), (45, 1)):
        s = S.run(deg, EA, soft)
        for fx, fz in ((64, 0), (64, 100)):
            m, h, tot, at, mv, c = go(deg, fx, fz, soft); r = f"形を保つ 横 {mv:.1f}mm 棒の押される力 最大 {-c:.0f}N" if at == 1 else f"横{fx*at:.0f}N で崩れる"
            print(f"ねじれ{deg}° 硬さ{soft:g}倍 {m}段 棒{tot:.1f}m 伸ばす {s['pull']:.0f}N 押しつぶす {s['push']:.0f}N ｜ 横{fx}N 下{fz}N：{r}", flush=True)
