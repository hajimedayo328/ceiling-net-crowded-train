"""高さごとの横の硬さの表（H58 の入力）と、三角の大きい穴（周り3マス）の追加。200g・半径5cm・周り6マス。"""
import json, math, numpy as np, diag_lattice as g
r = g.test("三角", .2, .05, 3); print(f"三角 周り3マス 穴 {2*math.pi*5/3/math.sqrt(3):.1f} cm 動き 平均 {r[0]:.2f} 最大 {r[1]:.2f} mm 線 {r[2]:.1f} mm")
def stiff(kind, z, mass=.2, R=.05, n=6):
    if kind == "棒":
        X = np.array([[0, 0, -g.L*k/60] for k in range(61)]); el = [(k, k+1) for k in range(60)]; fixed = [0]
    else:
        m = max(2, round(g.L/(2*math.pi*R/n))); uv, el = g.mesh(kind, n, m)
        X = np.array([[R*math.cos(2*math.pi*u/n), R*math.sin(2*math.pi*u/n), -g.L*v/m] for u, v in uv]); fixed = [i for i, (u, v) in enumerate(uv) if v < 1e-9]
    free = [i for i in range(len(X)) if i not in fixed]; P, W = [], []
    for th in ([0] if kind == "棒" else np.arange(0, 2*math.pi, math.pi/12)):
        c = np.array([0, 0, z-g.PIPE]) if kind == "棒" else np.array([R*math.cos(th), R*math.sin(th), z-g.PIPE])
        d = np.linalg.norm(X[free]-c, axis=1); near = [free[int(d.argmin())]] if kind == "棒" else ([free[i] for i in np.where(d <= .04)[0]] or [free[int(d.argmin())]])
        for ph in np.arange(0, math.pi, math.pi/4):
            f = np.zeros(6*len(X)); q = np.array([math.cos(ph), math.sin(ph), 0])
            for i in near: f[6*i:6*i+3] += g.F*q/len(near)
            P.append(f); W.append((near, q))
    U, *_ = g.solve(X, el, mass, np.array(P).T, fixed)
    return g.F/np.mean([np.mean([U[6*i:6*i+3, k]@q for i in near]) for k, (near, q) in enumerate(W)])
T = {k: {str(z): round(stiff(k, z/100)) for z in range(145, 186, 2)} for k in ("海綿", "四角", "棒")}
json.dump(T, open("lattice_stiff.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for k in T: print(k, "N/m", T[k])
