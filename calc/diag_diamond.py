"""探索：四角の各マスに「ひし形」を入れた網は、海綿の網より良いか（2026-12-22、チームの質問）。
途中で分かった間違い：diag_lattice の「海綿」は斜め2方向の偶奇がそろっていて、論文（文83）の「閉じたマスと空いたマスが市松」になっていなかった。
ここでは「海綿（市松）」を正しい模様として加え、両方を比べる。t は角から斜め線までの離れ（辺に沿って測る、1マス=1）。論文の S=L/(√2+2)=.293 が辺に沿う距離か垂直の距離（辺に沿うと .414）か本文だけでは決まらないので両方。
実行: python -X utf8 diag_diamond.py bend ／ python -X utf8 diag_diamond.py sway（4並列）"""
import math, sys
import numpy as np, scipy.linalg as la
from multiprocessing import Pool
import diag_lattice as g, diag_netpattern as P

T1, T2 = 1/(2+math.sqrt(2)), math.sqrt(2)-1
NEW = {"海綿（市松 .293）": T1, "海綿（市松 .414）": T2, "四角＋ひし形": .5}
_lines = g.lines
def lines(kind, n, m):
    if kind not in NEW: return _lines(kind, n, m)
    if n % 2: raise ValueError("市松は周りのマス数が偶数の時だけ")
    S, t = _lines("四角", n, m), NEW[kind]
    for k in range(0, n, 2):                        # 傾き＋は偶数±t、傾き－は奇数±t
        for s in (1, -1):
            c = k+s*t; S.append(((-c, 0), (m-c, m)))
            c = k+1+s*t; S.append(((c, 0), (c-m, m)))
    return S
g.lines = lines

def buckle(t, td, tn, N=6, every=False, sub=2, odd=1):
    """N×Nマス（1辺1）を縦に押した時の最小の座屈応力/E。t=None は斜め線なし。上下の端は回らず横にも動かない。"""
    segs = [((0, i), (N, i), tn) for i in range(N+1)]+[((i, 0), (i, N), tn) for i in range(N+1)]
    if t is not None:
        cs = {round(k+s*t, 9) for k in range(-2*N, 4*N+1, 1 if every else 2) for s in (1, -1)}
        for c in cs:
            a, b = max(0, -c), min(N, N-c)          # y = x + c
            if b-a > 1e-6: segs.append(((a, a+c), (b, b+c), td))
        for c in {round(k+odd+s*t, 9) for k in range(-2*N, 4*N+1, 1 if every else 2) for s in (1, -1)}:
            a, b = max(0, c-N), min(N, c)           # y = -x + c
            if b-a > 1e-6: segs.append(((a, c-a), (b, c-b), td))
    pt, el = {}, []
    nid = lambda p: pt.setdefault((round(p[0], 6), round(p[1], 6)), len(pt))
    vol = 0
    for p, q, w in segs:
        p, q = np.array(p, float), np.array(q, float); d = q-p; ts = {0., 1.}; vol += w*np.linalg.norm(d)
        for r, s, _ in segs:
            r, s = np.array(r, float), np.array(s, float); e = s-r; det = d[0]*e[1]-d[1]*e[0]
            if abs(det) < 1e-9: continue
            u = ((r-p)[0]*e[1]-(r-p)[1]*e[0])/det; v = ((r-p)[0]*d[1]-(r-p)[1]*d[0])/det
            if -1e-7 < u < 1+1e-7 and -1e-7 < v < 1+1e-7: ts.add(round(min(1, max(0, u)), 9))
        ts = sorted(ts); ts = [x for i, x in enumerate(ts) if i == 0 or x-ts[i-1] > 1e-6]
        for a, b in zip(ts, ts[1:]):
            for k in range(sub): el.append((nid(p+d*(a+(b-a)*k/sub)), nid(p+d*(a+(b-a)*(k+1)/sub)), w))
    X = np.array(list(pt)); n = 3*len(X); K = np.zeros((n, n)); info = []
    for i, j, w in el:
        d = X[j]-X[i]; l = np.linalg.norm(d); c, s = d/l; R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); Q = np.kron(np.eye(2), R); A, I = w, w**3/12
        ph = 12*I*2*(1+.5)/(l*l*A*5/6)               # せん断変形（非圧縮 ν=0.5）
        b = I/(l**3*(1+ph)); k = np.zeros((6, 6)); k[0, 0] = k[3, 3] = A/l; k[0, 3] = k[3, 0] = -A/l
        k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = b*np.array([[12, 6*l, -12, 6*l], [6*l, (4+ph)*l*l, -6*l, (2-ph)*l*l], [-12, -6*l, 12, -6*l], [6*l, (2-ph)*l*l, -6*l, (4+ph)*l*l]])
        dof = [3*i, 3*i+1, 3*i+2, 3*j, 3*j+1, 3*j+2]; K[np.ix_(dof, dof)] += Q.T@k@Q; info.append((dof, Q, A/l, l))
    bot, top = np.where(X[:, 1] < 1e-6)[0], np.where(X[:, 1] > N-1e-6)[0]
    fix = np.array([3*i+q for i in [*bot, *top] for q in range(3)]); fr = np.setdiff1d(np.arange(n), fix)
    U = np.zeros(n); U[3*top+1] = -1.; U[fr] = la.solve(K[np.ix_(fr, fr)], -K[np.ix_(fr, fix)]@U[fix], assume_a="pos")
    F = -(K@U)[3*top+1].sum(); G = np.zeros((n, n))
    for dof, Q, a, l in info:
        u = Q@U[dof]; Nf = a*(u[3]-u[0]); kg = np.zeros((6, 6))
        kg[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = Nf/(30*l)*np.array([[36, 3*l, -36, 3*l], [3*l, 4*l*l, -3*l, -l*l], [-36, -3*l, 36, -3*l], [3*l, -l*l, -3*l, 4*l*l]])
        G[np.ix_(dof, dof)] += Q.T@kg@Q
    m = la.eigh(-G[np.ix_(fr, fr)], K[np.ix_(fr, fr)], eigvals_only=True, subset_by_index=[len(fr)-1, len(fr)-1])[0]
    return F/m/N, F/N*N, vol/N/N                     # 座屈応力/E、硬さ/E、材料の量

def bend():
    d1 = .1*(1+1/math.sqrt(2)); D = {"海綿（市松 .293）": (T1, .05, .1), "海綿（市松 .414）": (T2, .05, .1), "ひし形を全マスに": (.5, .05, .1), "今の天井の網（コードの「海綿」）": (T2, .05, .1, 0), "1本線（論文B）": (0, .1, .1), "×を全マスに（論文C）": (0, .05, .1, 1, True), "斜め線なし（論文D）": (None, 0, d1)}
    for N in (6, 10):
        R = {k: buckle(*v[:3], N=N, every=len(v) > 4, odd=v[3] if len(v) > 3 else 1) for k, v in D.items()}; b = R["海綿（市松 .293）"]
        for k, r in R.items(): print(f"  {N}×{N} {k}：折れ曲がる力 {r[0]/b[0]:.2f}倍、硬さ {r[1]/b[1]:.2f}倍、材料 {r[2]:.3f}")
NM = lambda k: "今の天井の網（コードの「海綿」）" if k == "海綿" else k
def sway():
    K = [*NEW, "海綿", "四角＋全部に×", "四角", "三角"]; J = [[k, n, m, mh] for k in K for n in (3, 4, 6, 12) for m in range(2, 9) for mh in (1, 2, 3) if not (n == 3 and (k in NEW or k == "海綿"))]
    with Pool(4) as p: R = p.map(P.ev, J, chunksize=2)
    bad = [r for r in R if r[4] is None]; print(len(R), "通り、失敗", len(bad), bad[:2]); R = [r for r in R if r[4] is not None]
    now = {r[0]: r for r in R if r[1:4] == [4, 3, 1]}; b0 = now["海綿（市松 .293）"][5]
    print("今の網と同じ組み方（周り4×3段・上1段、同じ重さ）：")
    for k, r in now.items(): print(f"  {NM(k)} 穴{r[4]:.1f}cm 節が固い {r[5][0]:.2f}mm（{r[5][0]/b0[0]:.2f}倍） 節がゆるい {r[5][2]:.2f}mm（{r[5][2]/b0[2]:.2f}倍）")
    for h in (4, 5, 5.5):
        print(f"穴{h}cm以上で、模様ごとに一番良い組み方：")
        B = {(k, q): min((r for r in R if r[0] == k and r[4] >= h), key=lambda r: r[5][q], default=None) for k in K for q in (0, 2)}
        for k in K:
            t = []
            for q in (0, 2):
                r, b = B[k, q], B["海綿（市松 .293）", q]; t.append("組めない" if not r else f"{r[5][q]:.2f}mm"+(f"（{r[5][q]/b[5][q]:.2f}倍）" if b else "")+f" {r[1]}×{r[2]}・上{r[3]}")
            print(f"  {NM(k)}：固い {t[0]} ／ ゆるい {t[1]}")
        print("  四角だけの網は、今の網の", "／".join(f"{B['四角', q][5][q]/B['海綿', q][5][q]:.1f}倍揺れる（{nm}）" for q, nm in ((0, "節が固い"), (2, "節がゆるい"))) if B["海綿", 0] else "－")
if __name__ == "__main__": {"bend": bend, "sway": sway}[sys.argv[1]]()
