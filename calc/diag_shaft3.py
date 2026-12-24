"""探索：傘の軸を真ん中に通して止める形。山の棒をひも（引く力だけ効く）に替える。
下の輪に横64Nをかけた時の動き。節は自由に回る。軸は長さを保つだけで、軸の曲げ硬さは数えない（控えめ）。"""
CT = []
import math, numpy as np, diag_kresling as K
from scipy.optimize import minimize
EA = 30e9*math.pi*.003**2/4; EAS = 70e9*math.pi*.009*.0006        # 骨 3mm／軸 外径約9mm・肉0.6mmのアルミ（仮定）
def path(deg, n, R=.05):
    """谷の骨の長さを保って畳む時、ひもに要る長さが元の長さを越えないか（越えなければゆるむだけで畳める）。"""
    t1 = math.radians(deg); h, t2 = K.size(n, R, t1); w = 2*math.pi/n; b2 = h*h+2*R*R*(1-math.cos(t1+w)); a0 = math.sqrt(h*h+2*R*R*(1-math.cos(t1))); z = np.linspace(0, h, 400)
    t = np.arccos(np.clip(1-(b2-z*z)/(2*R*R), -1, 1))-w; return 1000*(np.sqrt(z*z+2*R*R*(1-np.cos(t)))-a0).max()
def go(deg, n, EAcord, fx=64, fz=0, R=.05, shaft=True, pre=0., mount="山", Lh=.45):
    t1 = math.radians(deg); h, _ = K.size(n, R, t1); m = max(2, 2*round(Lh/h/2)); X, el, kind, _ = K.build(n, R, t1, m); el = [tuple(e) for e in el]; zb = X[:, 2].min(); low = np.abs(X[:, 2]-zb) < 1e-6
    N0 = len(X); X = np.vstack([X, [[0, 0, 0], [0, 0, zb], [0, 0, zb-R]]]); kk = [EA if q != mount or EAcord is None else EAcord for q in kind]; cord = [q == mount and EAcord is not None for q in kind]
    for i in np.where(low)[0]: el += [(N0+1, i), (N0+2, i)]; kk += [EA*4]*2; cord += [False]*2          # 下の板（軸の先と輪をつなぐ）
    el.append((N0+1, N0+2)); kk.append(EA*4); cord.append(False)
    if shaft: el.append((N0, N0+1)); kk.append(EAS); cord.append(False)
    el, cord = np.array(el), np.array(cord); L0 = np.linalg.norm(X[el[:, 1]]-X[el[:, 0]], axis=1); k = np.array(kk)/L0; L0 = L0*np.where(cord, 1-pre, 1)
    fr = X[:, 2] < -1e-9; lo = np.append(low, [False]*3); mv, cs, cr = [], [], []
    for ph in np.arange(0, 2*math.pi, math.pi/4):
        v = np.zeros(3*fr.sum())
        for s in (0, .25, .5, .75, 1):
            F = np.zeros_like(X); F[lo] = s*np.array([fx*math.cos(ph), fx*math.sin(ph), -fz])/lo.sum()
            def fun(v):
                Z = X.copy(); Z[fr] += v.reshape(-1, 3)*1e-3; d = Z[el[:, 1]]-Z[el[:, 0]]; l = np.linalg.norm(d, axis=1); e = l-L0; e = np.where(cord & (e < 0), 0, e); G = np.zeros_like(X); g = (k*e/l)[:, None]*d; np.add.at(G, el[:, 1], g); np.add.at(G, el[:, 0], -g); return .5*(k*e*e).sum()-(F*(Z-X)).sum(), (G-F)[fr].ravel()*1e-3
            v = minimize(fun, v, jac=True, method="L-BFGS-B", options=dict(maxiter=30000, maxfun=60000, maxcor=50, ftol=1e-16, gtol=1e-7)).x
            Z = X.copy(); Z[fr] += v.reshape(-1, 3)*1e-3
            if s == 0: Z0 = Z
        u = (Z-Z0)[lo].mean(0); mv.append(1000*np.hypot(*u[:2])); f = k*(np.linalg.norm(Z[el[:, 1]]-Z[el[:, 0]], axis=1)-L0); cs.append(-f[-1] if shaft else 0); cr.append(-min(f[q] for q in range(len(kind)) if kind[q]=="谷")); CT.append(max(f[cord]) if cord.any() else 0)
    return m, np.mean(mv), max(mv), max(cs), max(cr)
if __name__ == "__main__":
    for n, deg in ((5, 10), (6, 10), (4, 10), (5, 20), (6, 20)): print(f"{n}角 ねじれ{deg}° 畳む途中でひもに足りない長さ {path(deg, n):.2f}mm")
    for lab, a in (("今の形（全部骨、軸なし）", dict(deg=10, n=5, EAcord=None, shaft=False)), ("全部骨＋軸", dict(deg=10, n=5, EAcord=None)), ("山ひも20kN・軸なし", dict(deg=10, n=5, EAcord=2e4, shaft=False)),
                   ("山ひも20kN＋軸", dict(deg=10, n=5, EAcord=2e4)), ("山ひも20kN＋軸・張り0.3%", dict(deg=10, n=5, EAcord=2e4, pre=.003)), ("山ひも20kN＋軸・下100N", dict(deg=10, n=5, EAcord=2e4, fz=100)), ("山が傘の布2kN＋軸", dict(deg=10, n=5, EAcord=2e3)),
                   ("山ひも60kN＋軸・張り0.3%", dict(deg=10, n=5, EAcord=6e4, pre=.003)), ("同 太さ14cm", dict(deg=10, n=5, EAcord=2e4, pre=.003, R=.07)), ("6角 ひも20kN＋軸・張り0.3%", dict(deg=10, n=6, EAcord=2e4, pre=.003)), ("20° ひも20kN＋軸・張り0.3%", dict(deg=20, n=5, EAcord=2e4, pre=.003))):
        m, a1, a2, c, r = go(**a); print(f"{lab}：{m}段 横の動き 平均 {a1:.1f} 最大 {a2:.1f}mm ／ 軸の押される力 {c:.0f}N ／ 骨の押される力 {r:.0f}N", flush=True)
    # ここから追加：谷の骨だけの押される力と、ワイヤーの引く力
