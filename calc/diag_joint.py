"""探索：網のつなぎ目の数、集まる骨の本数、骨にかかる力、布を巻いて固めたつなぎ目の固さの目安。1か所に3人が同じ向きに64Nずつ（192N）、全か所同時。"""
import math, numpy as np, scipy.sparse as sp, net_shape as S, diag_net as D, diag_netpattern as P
from collections import Counter
tips = [(x, y) for x, y in S.TIPS if 7.4 < x < 12.1]; X, el = D.build(tips); deg = Counter(i for e in el for i in e); n0 = len(X); Z0 = S.LO[0][0]
inn = lambda p: 9.0 <= p[0] < 9.0+2*S.A+1e-9                # 2周期分（6か所）を数える
nd = [i for i in range(n0) if 9.0 <= X[i][0] < 9.0+2*S.A]; E = [e for e in el if 9.0 <= (X[e[0]][0]+X[e[1]][0])/2 < 9.0+2*S.A]
print("1か所あたり つなぎ目", len(nd)/6, "骨の区間", len(E)/6, "集まる区間の数", sorted(Counter(deg[i] for i in nd).items())); ln = np.array([np.linalg.norm(X[a]-X[b]) for a, b in E])*100; print("区間の長さ cm 最小・中央・最大", ln.min().round(1), np.median(ln).round(1), ln.max().round(1)); print("1両 つなぎ目", round(len(nd)/6*110), "骨の区間", round(len(E)/6*110))
top = [i for i in range(n0) if X[i][2] > S.ZT-1e-6]; ph = []
for t in tips:
    for p in S.HEX[1::2]:
        q = np.array([t[0]+p[0], t[1]+p[1]]); i = min(top, key=lambda i: np.linalg.norm(X[i][:2]-q))
        if i not in ph: ph.append(i)
XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]; low = [[i for i in range(n0) if abs(X[i][2]-Z0) < 1e-4 and np.linalg.norm(X[i][:2]-t) < .06] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
def run(d_rib, N=192., F=None):
    f = np.zeros((6*len(XX), 3))
    for ids in low:
        for i in ids: f[6*i, 0] += N/len(ids); f[6*i+1, 1] += N/len(ids); f[6*i+2, 2] -= N/len(ids)
    I = math.pi*d_rib**4/64; A = math.pi*d_rib**2/4; pr = [(30e9*A, 30e9*I, 30e9/2.6*2*I)]*len(el)+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    U = P.solve(XX, el+hg, pr, range(n0, len(XX)), f); ax, mo = [], []
    for (a, b) in el:
        if not (9.0 <= (X[a][0]+X[b][0])/2 < 10.5): continue
        l = np.linalg.norm(X[b]-X[a]); x = (X[b]-X[a])/l; u = (U[6*b:6*b+3]-U[6*a:6*a+3]); ax.append(np.abs(30e9*A/l*(x@u)).max())
        e = np.array([0, 0, 1.]) if abs(x[2]) < .9 else np.array([1., 0, 0]); y = np.cross(e, x); y /= np.linalg.norm(y); z = np.cross(x, y); ta, tb = U[6*a+3:6*a+6], U[6*b+3:6*b+6]; EI = 30e9*I
        m1 = EI/l**2*(6*(-(y@u))+l*(4*(z@ta)+2*(z@tb))); m2 = EI/l**2*(6*(z@u)+l*(4*(y@ta)+2*(y@tb))); n1 = EI/l**2*(6*(-(y@u))+l*(2*(z@ta)+4*(z@tb))); n2 = EI/l**2*(6*(z@u)+l*(2*(y@ta)+4*(y@tb))); mo.append(max(np.hypot(m1, m2).max(), np.hypot(n1, n2).max()))
    mv = [max(1000*abs(np.mean([U[6*i+q, q] for i in low[k]])) for k in mid) for q in (0, 1, 2)]
    return mv, max(ax), np.percentile(ax, 99), max(mo), A, I
for d in (.003, .004):
    mv, a, a99, m, A, I = run(d); c = d/2; print(f"骨{d*1000:.0f}mm 1か所192N：動き 前後{mv[0]:.1f} 左右{mv[1]:.1f} 下向き{mv[2]:.1f}mm 骨の力 最大{a:.0f}N（99%は{a99:.0f}N以下） 曲げ 最大{m:.2f}Nm 曲げの応力{m*c/I/1e6:.0f}MPa ／ 抜けない条件：巻き付け片側2cmなら接着のずれ {a/(math.pi*d*.02)/1e6:.1f}MPa、折れ曲がり限界（両端自由・10cm）{math.pi**2*30e9*I/.1**2:.0f}N")
w = .008; Iw = math.pi*(w**4-.003**4)/64; Ir = math.pi*.003**4/64; print(f"巻いた所の太さ8mm：骨と同じ曲げ固さになる布＋接着剤の固さ {30*Ir/Iw:.2f}GPa"); k = len(nd)/6*110
for s in (.012, .02): print(f"布の帯 幅{s*100:.1f}cm×25cm：1両 {k*s*.25:.0f}m2 → 傘 {k*s*.25/1.018:.0f}本分")
print("1つ3分なら 1両", round(k*3/60), "時間")
# 骨ごとに、押される力と折れ曲がり限界の比（3人・192N、骨3mm）。引く力も押す力と同じ大きさになりうる（逆向きの揺れ）ので絶対値で見る
def margin(d_rib, N):
    f = np.zeros((6*len(XX), 2))
    for ids in low:
        for i in ids: f[6*i, 0] += N/len(ids); f[6*i+1, 1] += N/len(ids)
    I = math.pi*d_rib**4/64; A = math.pi*d_rib**2/4; U = P.solve(XX, el+hg, [(30e9*A, 30e9*I, 30e9/2.6*2*I)]*len(el)+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg), range(n0, len(XX)), f); r = []
    for a, b in el:
        l = np.linalg.norm(X[b]-X[a])
        if 9.0 <= (X[a][0]+X[b][0])/2 < 10.5: r.append(np.abs(30e9*A/l*((X[b]-X[a])/l@(U[6*b:6*b+3]-U[6*a:6*a+3]))).max()/(math.pi**2*30e9*I/l**2))
    return max(r)
for d in (.003, .004):
    for N in (64, 192): q = margin(d, N); print(f"骨{d*1000:.0f}mm {N}N：力÷折れ曲がり限界 最大 つなぎ目が自由に回る {q:.2f} ／ 完全に固い {q/4:.2f}")
