"""探索：人がぶら下がったとき・急ブレーキで体を預けたときの網（最終形：上の弱い骨を2本束ね）。
仮定（未確認）：体重80kg、急にぶら下がると静かな時の2倍、急ブレーキ1.4m/s²、骨は3mm・30GPa。線形の計算（大きく曲がる効果は入らない）。"""
import json, math, numpy as np, net_shape as S, diag_double2 as Q, diag_netpattern as P
E, d, I, A = Q.E, Q.d, Q.I, Q.A; W = 80*9.81; BRK = 80*1.4
def kloc(X, el, pr):                                       # P.solve と同じ部材の固さ（局所座標）と座標変換
    el = np.array(el); dd = X[el[:, 1]]-X[el[:, 0]]; l = np.linalg.norm(dd, axis=1); x = dd/l[:, None]; e = np.where((np.abs(x[:, 2]) < .9)[:, None], [0, 0, 1.], [1., 0, 0]); y = np.cross(e, x); y /= np.linalg.norm(y, axis=1)[:, None]; z = np.cross(x, y); n = len(el); T = np.zeros((n, 12, 12))
    for q in range(4): T[:, 3*q:3*q+3, 3*q:3*q+3] = np.stack([x, y, z], 1)
    EA, EI, GJ = np.array(pr).T; k = np.zeros((n, 12, 12)); b = EI/l**3
    for p, s in ((0, EA/l), (3, GJ/l)): k[:, p, p] = k[:, p+6, p+6] = s; k[:, p, p+6] = k[:, p+6, p] = -s
    for p, q, s in ((1, 5, 1), (2, 4, -1)):
        ix = [p, q, p+6, q+6]; o = np.ones(n); B = np.array([[12*o, s*6*l, -12*o, s*6*l], [s*6*l, 4*l*l, -s*6*l, 2*l*l], [-12*o, -s*6*l, 12*o, -s*6*l], [s*6*l, 2*l*l, -s*6*l, 4*l*l]]).transpose(2, 0, 1)*b[:, None, None]
        for a in range(4):
            for c in range(4): k[:, ix[a], ix[c]] += B[:, a, c]
    return el, l, k, T
def go(num, cases, b=1., core=None):                      # core=(EA, EI)：先の真ん中から天井まで通す芯（各か所に1本）
    tips, X, el, ph, sig = g; n0 = len(X); XX = np.vstack([X, [[*X[i][:2], S.ZC] for i in ph]]); hg = [(i, n0+k) for k, i in enumerate(ph)]; fix = list(range(n0, len(XX)))
    ns = [num.get(s, 1) for s in sig]; pr = [(E*A*n, E*I*n*b, E/2.6*2*I*n*b) for n in ns]+[(200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)]*len(hg)
    if core:
        R0 = [[i for i in range(n0) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]; add = []
        for t, ids in zip(tips, R0):
            c = len(XX)+len(add); add += [[*t, S.LO[0][0]], [*t, S.ZC]]; fix.append(c+1)
            hg += [(i, c) for i in ids]; pr += [(1e9, 1e3, 1e3)]*len(ids); hg.append((c, c+1)); pr.append((core[0], core[1], core[1]/1.3))
        XX = np.vstack([XX, add])
    f = np.zeros((6*len(XX), len(cases)))
    for c, loads in enumerate(cases):
        for ids, v in loads:
            for i in ids: f[6*i:6*i+3, c] += np.array(v)/len(ids)
    U = P.solve(XX, el+hg, pr, fix, f); E2, l, k, T = kloc(XX, el+hg, pr); out = []
    for c in range(len(cases)):
        ue = np.concatenate([U[6*E2[:, 0][:, None]+np.arange(6), c], U[6*E2[:, 1][:, None]+np.arange(6), c]], 1); F = np.einsum("nij,nj->ni", k, np.einsum("nij,nj->ni", T, ue))
        best = dict(sag=0, mv=0, comp=0, sig=0, ax=0, hang=0)
        ids = [i for i, _ in cases[c][0:1]][0]; best["sag"] = -1000*np.mean([U[6*i+2, c] for i in ids]); best["mv"] = 1000*np.mean([math.hypot(U[6*i, c], U[6*i+1, c]) for i in ids])
        for e in range(len(el)):
            nn = ns[e]; N = -F[e, 0]; M = max(math.hypot(F[e, 4], F[e, 5]), math.hypot(F[e, 10], F[e, 11]))
            best["sig"] = max(best["sig"], (abs(N)/nn/A+M/nn*(d/2)/I)/1e6); best["ax"] = max(best["ax"], abs(N)/nn)
            if N < 0: best["comp"] = max(best["comp"], -N/nn/(math.pi**2*E*I/l[e]**2))
        best["hang"] = max(abs(F[e, 0]) for e in range(len(el), len(el)+len(ph))); best["core"] = max([abs(F[e, 0]) for e, (a, bb) in enumerate(el+hg) if bb in fix and e >= len(el)+len(ph)] or [0]); out.append(best)
    return out
if __name__ == "__main__":
    g = Q.setup(); tips, X, el, ph, sig = g; num = {tuple(tuple(p) for p in s): 2 for s in json.load(open("net_double.json"))}
    mv, rat, *_ = Q.solve(g, num); print(f"確認：最終形 動き {mv:.2f}mm 力÷限界 {max(q for q, _ in rat.values())/4:.2f}（make_double.py は 1.83・0.52）")
    RG = [[[i for i in range(len(X)) if abs(X[i][2]-z) < 1e-4 and np.linalg.norm(X[i][:2]-t) < r+.02] for t in tips] for z, r in S.LO[:3]]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
    dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]
    def cases(down, side):                                  # 先の一番下の輪に、1人が down N でぶら下がり、2人が side N ずつ同じ向きに引く
        return [[(RG[0][k], (0, 0, -down)), (RG[0][k], (2*side*cx, 2*side*cy, 0))] for k in mid for cx, cy in dirs]
    print("\n（1か所の先に3人。値は一番きつい向き。骨の力÷限界は端が固い場合／自由な場合、応力は1本あたり）")
    print("場面 ／ 先が下がる ／ 横に動く ／ 骨の力÷限界 ／ 骨の応力 ／ 骨1本の最大の力（つなぎ目） ／ 天井の棒1本 ／ 芯の力")
    rows = [("いつも：3人が64Nずつ横に", 0, 64), ("静かにぶら下がる（80kg）＋2人が64N", W, 64), ("急にぶら下がる（2倍）＋2人が64N", 2*W, 64), ("急ブレーキで3人が体を預ける（1人112N）", 0, BRK)]
    CORE = {"芯なし": None, "芯：鋼の針金2mm": (200e9*math.pi*.002**2/4, 200e9*math.pi*.002**4/64*1e-3), "芯：鋼の細い管（外径10mm・厚さ0.5mm と仮定）": (200e9*math.pi*(.01**2-.009**2)/4, 200e9*math.pi*(.01**4-.009**4)/64)}
    for (b, nm), (cn, core) in [(x, y) for y in CORE.items() for x in ((1., "つなぎ目が固い"), (.1, "つなぎ目がゆるい"))]:
        print(f"\n[{cn}・{nm}]")
        for name, down, side in rows:
            if down == 0: cs = [[(RG[0][k], (3*side*cx, 3*side*cy, 0))] for k in mid for cx, cy in dirs]
            else: cs = cases(down, side)
            r = go(num, cs, b, core); m = lambda key: max(x[key] for x in r)
            print(f"{name}：{m('sag'):.1f}mm ／ {m('mv'):.1f}mm ／ {m('comp')/4:.2f}・{m('comp'):.2f} ／ {m('sig'):.0f}MPa ／ {m('ax'):.0f}N ／ {m('hang'):.0f}N ／ 芯 {m('core'):.0f}N")
