"""探索：先端（155〜180cm）だけが上の網へ引っ込む形の強さ。走行中、先端を下ろして固定した状態で見る。
先端と上の網を z=1.80m で切り離し、つなぎ方を変えて比べる（荷重・骨・束ね方は diag_hang.py / net_shape.py と同じ）。
  一体       ：今までの計算（切り離さない）
  はめるだけ  ：横だけ支える。上下はすべる。芯は細い鋼ワイヤー（曲げを受けない）
  はめる＋太い芯：横だけ支える。芯は鋼の管で、上の棒に固定（棒は動かないとする）
  留め具あり  ：横も上下も支える（回るのは自由）。芯はワイヤー
棒は一定間隔の留め金で天井に固定した連続ばり。仮定：骨30GPa、鋼200GPa、アルミ69GPa、体重80kg、急なぶら下がりは2倍。すき間のがたつきは入らない。"""
import json, math, numpy as np, net_shape as S, diag_double2 as Q, diag_netpattern as P, diag_hang as H
ZB, GAP, KS = S.LO[-1][0], 1e-3, 2e6                       # 切る高さ、切り口の見かけの長さ、留め具の固さ N/m（仮定）
num = {tuple(tuple(p) for p in s): v for s, v in json.load(open(S._f))}; W = H.W
tips, X, el, ph, sig = Q.setup(); X = np.array(X); ns = [num.get(s, 1) for s in sig]
at = lambda i: abs(X[i][2]-ZB) < 1e-4
low = [max(X[a][2], X[b][2]) <= ZB+1e-4 for a, b in el]; on = [at(a) and at(b) for a, b in el]
def ringof(t): return [i for i in range(len(X)) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02]
R0 = [ringof(t) for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]
tube = lambda D, t, E=200e9: (E*math.pi*(D**2-(D-2*t)**2)/4, E*math.pi*(D**4-(D-2*t)**4)/64)
WIRE = (200e9*math.pi*.002**2/4, 200e9*math.pi*.002**4/64*1e-3)
rod = lambda n: (Q.E*Q.A*n, Q.E*Q.I*n, Q.E/2.6*2*Q.I*n)
def build(link, core):
    XX = [list(p) for p in X]; E2, pr, kind = [], [], []; cp = {}
    def lo(i):                                             # 切り口の点は、先端の側の点を1mm下に作る
        if link is None or not at(i): return i
        if i not in cp: cp[i] = len(XX); XX.append([X[i][0], X[i][1], X[i][2]-GAP])
        return cp[i]
    for (a, b), l, o, n in zip(el, low, on, ns):
        if l: E2.append((lo(a), lo(b))); pr.append(rod(n)); kind.append(("骨", n))
        if not l or (o and link): E2.append((a, b)); pr.append(rod(n)); kind.append(("骨", n))
    if link:                                               # 横の固さは 12EI/l^3、上下は EA/l
        for i, j in cp.items(): E2.append((i, j)); pr.append((KS*GAP if link == "留" else 1e-3*GAP, KS*GAP**3/12, 1e-6)); kind.append(("口", 1))
    fix = []
    for i in ph: fix.append(len(XX)); XX.append([*X[i][:2], S.ZC]); E2.append((i, fix[-1])); pr.append((200e9*math.pi*.01**2/4, 200e9*math.pi*.01**4/64, 200e9/2.6*math.pi*.01**4/32)); kind.append(("吊", 1))
    for t, ids in zip(tips, R0):
        c = len(XX); XX += [[*t, S.LO[0][0]], [*t, S.ZT+.03]]; fix.append(c+1)
        for i in ids: E2.append((i, c)); pr.append((1e9, 1e3, 1e3)); kind.append(("十字", 1))
        E2.append((c, c+1)); pr.append((*core, core[1]/1.3)); kind.append(("芯", 1))
    return np.array(XX), E2, pr, fix, kind
def run(link, core, D=None, t=None):
    XX, E2, pr, fix, kind = build(link, core); sc = [("いつも", 0, 192), ("急ブレーキ", 0, 336), ("ぶら下がり80kg＋2人", W, 128), ("急なぶら下がり＋2人", 2*W, 128)]; cs = [(s, k, d) for s in sc for k in mid for d in dirs]; f = np.zeros((6*len(XX), len(cs)))
    for c, ((_, dn, sd), k, (cx, cy)) in enumerate(cs):
        for i in R0[k]: f[6*i:6*i+3, c] += np.array([sd*cx, sd*cy, -dn])/len(R0[k])
    U = P.solve(XX, E2, pr, fix, f); e2, l, k_, T = H.kloc(XX, E2, pr); out = {}
    for c, (s, k, _) in enumerate(cs):
        ue = np.concatenate([U[6*e2[:, 0][:, None]+np.arange(6), c], U[6*e2[:, 1][:, None]+np.arange(6), c]], 1); F = np.einsum("nij,nj->ni", k_, np.einsum("nij,nj->ni", T, ue)); o = out.setdefault(s[0], dict(mv=0, 骨=0, 座屈=0, 口横=0, 口縦=0, 芯N=0, 芯M=0, 芯S=0))
        up = lambda key, v: o.__setitem__(key, max(o[key], float(v)))
        up("mv", 1000*math.hypot(np.mean([U[6*i, c] for i in R0[k]]), np.mean([U[6*i+1, c] for i in R0[k]])))
        M = np.maximum(np.hypot(F[:, 4], F[:, 5]), np.hypot(F[:, 10], F[:, 11])); N = np.abs(F[:, 0]); V = np.hypot(F[:, 1], F[:, 2])
        for e, (kd, n) in enumerate(kind):
            if kd == "骨":
                up("骨", (N[e]/n/Q.A+M[e]/n*(Q.d/2)/Q.I)/1e6)
                if F[e, 0] > 0: up("座屈", F[e, 0]/n/(math.pi**2*Q.E*Q.I/l[e]**2)/4)
            elif kd == "口": up("口横", V[e]); up("口縦", N[e])
            elif kd == "芯":
                up("芯N", N[e]); up("芯M", M[e])
                if D: up("芯S", (N[e]/(core[0]/200e9)+M[e]*(D/2)/(core[1]/200e9))/1e6)
    return out
def beam(span, sec, single, every, n=7, div=24):           # 連続ばり。真ん中のスパンの一番きつい位置に single、すべての先に every
    E, I, Z = sec; L = n*span; m = n*div; h = L/m; K = np.zeros((2*m+2,)*2); ke = E*I/h**3*np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h], [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]])
    for e in range(m): K[2*e:2*e+4, 2*e:2*e+4] += ke
    fr = [q for q in range(2*m+2) if not (q % 2 == 0 and (q//2) % div == 0)]; best = [0, 0, 0]
    for off in np.arange(0, S.A, S.A/12):
        pos = [x for x in np.arange(off, L, S.A)]; near = min(pos, key=lambda x: abs(x-L/2)); f = np.zeros(2*m+2)
        for x in pos:
            q = every+(single if x == near else 0); e = min(int(x/h), m-1); w = x/h-e; f[2*e] -= q*(1-w); f[2*e+2] -= q*w
        u = np.zeros(2*m+2); u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr]); mom = max(np.abs((ke@u[2*e:2*e+4])[[1, 3]]).max() for e in range(m)); R = (K@u-f)[::2][::div]
        best = [max(best[0], mom/Z/1e6), max(best[1], np.abs(u[::2]).max()*1000), max(best[2], np.abs(R).max())]
    return best
if __name__ == "__main__":
    print("横の動きが何十cm・何mになる行は、その形では支えられない（倒れる）という意味。計算は小さな動きを前提にしているので、値そのものに意味はない。")
    print("切り口の点（1か所）", sum(1 for i in range(len(X)) if at(i) and np.linalg.norm(X[i][:2]-tips[mid[0]]) < .12))
    res = {}; CASES = [("一体（前の計算）", None, WIRE, None, None), ("はめるだけ＋ワイヤー", "横", WIRE, None, None), ("留め具＋ワイヤー", "留", WIRE, None, None)]+[(f"はめる＋鋼の管 {int(D*1000)}mm厚{t*1000:g}mm", "横", tube(D, t), D, t) for D, t in ((.012, .0015), (.016, .0015), (.020, .0015), (.025, .0015))]
    for nm, ln, co, D, t in CASES:
        r = res[nm] = run(ln, co, D, t); print(f"\n[{nm}]")
        for s, o in r.items(): print(f"  {s}：横に {o['mv']:.1f}mm ／ 骨 {o['骨']:.0f}MPa・力÷限界 {o['座屈']:.2f} ／ 切り口1点 横{o['口横']:.0f}N 縦{o['口縦']:.0f}N ／ 芯 {o['芯N']:.0f}N・{o['芯M']:.1f}Nm・{o['芯S']:.0f}MPa", flush=True)
    box = lambda E, b, h, t: (E, (b*h**3-(b-2*t)*(h-2*t)**3)/12, (b*h**3-(b-2*t)*(h-2*t)**3)/12/(h/2))
    print("\n棒（先の列ごとに1本、天井への留め金の間隔）：応力MPa・たわみmm・留め金1つの力N")
    for nm, sec in (("アルミ 幅40×高さ30×厚3", box(69e9, .04, .03, .003)), ("ステンレス 幅40×高さ20×厚2", box(193e9, .04, .02, .002))):
        for sp in (.5, 1., 1.5, 2.):
            a = beam(sp, sec, 2*W-300, 300); b = beam(sp, sec, 0, W); res[f"棒 {nm} {sp}"] = [a, b]
            print(f"  {nm}・{sp:g}mごと：1人が急にぶら下がる＋他は300N {a[0]:.0f}MPa {a[1]:.1f}mm {a[2]:.0f}N ／ 全部の先に80kg {b[0]:.0f}MPa {b[1]:.1f}mm {b[2]:.0f}N")
    json.dump(res, open("EXPLORE_liftstrength.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
