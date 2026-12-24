"""探索：傘の骨（丸いガラス繊維の棒）で折り紙の持ち手を作ると、何本分で、どれくらい揺れにくいか。
骨の太さ・硬さ・本数は仮定（未確認）：直径3.0/3.5mm、E＝30/40GPa、比重1.9、親骨60cm×8本。"""
import math, numpy as np, diag_lattice as g, diag_kresling as K
n, R, m, t1 = 5, .05, 6, math.radians(10); X, el, kind, h = K.build(n, R, t1, m)
ln = np.array([np.linalg.norm(X[j]-X[i]) for i, j in el]); tot = ln.sum(); L3 = {k: ln[[q == k for q in kind]] for k in ("輪", "山", "谷")}
print("部材", {k: (len(v), f"{100*v[0]:.1f}cm") for k, v in L3.items()}, f"合計 {tot:.2f} m")
left, bins = [], []                                              # 60cmの骨から切り出す（大きい順に詰める）
for x in sorted(np.r_[L3["谷"], L3["山"], L3["輪"]], reverse=True):
    for i, r in enumerate(bins):
        if r >= x: bins[i] = r-x; break
    else: bins.append(.60-x)
print(f"60cmの骨 {len(bins)} 本 ＝ 傘 {len(bins)/8:.1f} 本分（8本骨）、端切れ {100*sum(bins)/(.6*len(bins)):.0f}%")
for E, rho, dias in ((30e9, 1900, (.003, .0035)), (40e9, 1900, (.003, .0035))):
    for dm in dias:
        g.E, g.RHO = E, rho; mass = rho*math.pi*dm**2/4*tot; mv = K.sway(X, el, R, mass); hg = K.hinge(X, el, mass)[1]
        print(f"E={E/1e9:.0f}GPa 太さ{dm*1000:.1f}mm 重さ {mass*1000:.0f} g ｜ 動き（節が固い）平均 {mv[0]:.2f} 最大 {mv[1]:.2f} mm ｜ 節が自由 横64N {hg[0]:.2f} mm")
