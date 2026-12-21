"""探索（事前登録なし）：粘菌（Tero らの式の形を簡単にしたもの）で、つかまれない人をエサにして天井の棒の網を育てる。
育てる種 63000〜、確かめる種 64000〜（別）。揺れは計算しない。立つ位置は今の車両と同じ。"""
import json, math, random, statistics as S, sys
from multiprocessing import Pool
import numpy as np
import car_dyn as d
import confirm_tako_feet as tf
from diag_pattern import chunks, length, zig, hl, M, L
from diag_place import ring

NX, YS = 61, [round(M + .25*k, 3) for k in range(-3, 4)]
DX = L/(NX-1)
node = lambda i, j: i*len(YS) + j
XY = [(i*DX, y) for i in range(NX) for y in YS]
EDGES = []
for i in range(NX):
    for j in range(len(YS)):
        for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
            if i+a < NX and 0 <= j+b < len(YS):
                EDGES.append((node(i, j), node(i+a, j+b)))
E = np.array(EDGES); LEN = np.array([math.dist(XY[a], XY[b]) for a, b in EDGES])


def crowd(r, s):
    rng = random.Random(s)
    pos = d.board(round(r*d.CAP) - d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    return pos


def unheld(a):
    r, s = a
    sys.setrecursionlimit(20000)
    pos = crowd(r, s)
    return [tuple(p[:2]) for p, h in zip(pos, d.match(pos, list(tf.B0.facs))) if h < 0]


def grow(food, seed, i0, mu=1.4, steps=1500):
    """毎回、エサ2か所の間に流れを作り、よく流れた管は太く、流れない管は細くする。"""
    rng = np.random.default_rng(seed); n = len(XY)
    D = rng.uniform(.5, 1.0, len(E)); near = [min(range(n), key=lambda k: math.dist(XY[k], f)) for f in food]
    avg = np.zeros(len(E))
    for t in range(steps):
        a, b = rng.choice(near, 2)
        if a == b: continue
        g = D/LEN + 1e-9
        A = np.zeros((n, n))
        np.add.at(A, (E[:, 0], E[:, 1]), -g); np.add.at(A, (E[:, 1], E[:, 0]), -g)
        np.add.at(A, (E[:, 0], E[:, 0]), g); np.add.at(A, (E[:, 1], E[:, 1]), g)
        rhs = np.zeros(n); rhs[a], rhs[b] = i0, -i0
        A[b, :] = 0; A[b, b] = 1; rhs[b] = 0
        p = np.linalg.solve(A, rhs)
        q = np.abs(g*(p[E[:, 0]] - p[E[:, 1]]))**mu
        D += .05*(q/(1+q) - D)
        if t > steps*.6: avg += D
    return avg/avg.max()


def cut(avg, target):
    """太い管から順に、決めた長さになるまで残す。"""
    out, tot = [], 0.0
    for k in np.argsort(-avg):
        if tot + LEN[k] > target: break
        out.append([XY[E[k][0]], XY[E[k][1]]]); tot += LEN[k]
    return out


def comps(polys):
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x: x = par[x]
        return x
    for a, b in polys: par[f(a)] = f(b)
    return len({f(x) for x in list(par)})


def score(a):
    r, s, shapes = a
    sys.setrecursionlimit(20000)
    pos = crowd(r, s)
    return r, {k: sum(h < 0 for h in d.match(pos, list(tf.B0.facs) + [d.Fac("bar", 1, tuple(x), tuple(y), d.BAR_REACH) for x, y in v])) for k, v in shapes.items()}


def art(polys):
    g = [[" "]*(2*NX) for _ in YS]
    for a, b in polys:
        for t in (0, .25, .5, .75, 1):
            x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
            g[min(len(YS)-1, round((y-YS[0])/.25))][min(2*NX-1, round(x/DX*2))] = "#"
    return "\n".join("   |" + "".join(r) + "|" for r in g)


if __name__ == "__main__":
    with Pool(2) as pool:
        food = [p for f in pool.map(unheld, [(r, s) for r in (1.5, 1.75) for s in range(63000, 63012)]) for p in f]
        print("エサ（つかまれない人）", len(food), "点", flush=True)
        nets = {i0: grow(food, 1, i0) for i0 in (1.0, 3.0)}
        shapes = {"今の車両": []}
        seg = lambda polys: [[f.a, f.b] for f in chunks(polys)]
        shapes["まっすぐ 19.5m"] = seg([hl(M)]); shapes["細かいジグザグ 25m"] = seg(zig(.2, .5))
        shapes["まっすぐ＋ドアの輪 29.5m"] = seg([hl(M)] + ring(.4)); shapes["まっすぐ2本 39m"] = seg([hl(M-.3), hl(M+.3)])
        tl = {}
        for i0, av in nets.items():
            for t in (19.5, 25.0, 29.5, 39.0):
                net = cut(av, t); tl[f"粘菌 強さ{i0:.0f} {t}m"] = net
        shapes |= tl
        out = pool.map(score, [(r, s, shapes) for r in (1.25, 1.5, 1.75) for s in range(64000, 64040)], chunksize=2)
    for k, v in shapes.items():
        ln = sum(math.dist(*q) for q in v)
        m = [S.mean(o[1][k] for o in out if o[0] == r) for r in (1.25, 1.5, 1.75)]
        print(f"  {ln:5.1f} m {len(v):3d}人分  " + "  ".join(f"{x:5.1f}" for x in m) + f"  {k}" + (f"（つながり {comps([[tuple(map(lambda z: round(z,3), a)) for a in q] for q in v])}個）" if k in tl else ""))
    for k in tl:
        if "29.5" in k or "19.5" in k: print(k); print(art(tl[k]))
    json.dump(tl, open("EXPLORE_slime.json", "w"))
