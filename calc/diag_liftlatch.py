"""探索：先端の留め具を1か所あたり何個にすればよいか（diag_liftstrength.py の続き）。留め具のない点は横だけ支える。"""
import json, math, numpy as np, diag_liftstrength as D, net_shape as S
tips, X = D.tips, D.X
def pick(n, off):                                          # 各先の切り口で、周りに等間隔な n 点
    s = set()
    for t in tips:
        ids = [i for i in range(len(X)) if D.at(i) and np.linalg.norm(X[i][:2]-t) < .12]; an = np.array([math.atan2(X[i][1]-t[1], X[i][0]-t[0]) for i in ids])
        for k in range(n): a = off+2*math.pi*k/n; s.add(ids[int(np.argmin(np.abs(np.angle(np.exp(1j*(an-a))))))])
    return s
print("横の動きが何cm・何十cmにもなる行は、留め具が先端の四隅に当たっていないので支えられない、という意味。値そのものに意味はない。")
ids = [i for i in range(len(X)) if D.at(i) and np.linalg.norm(X[i][:2]-tips[D.mid[0]]) < .12]; print("切り口の点", len(ids), "中心から", sorted({round(float(np.linalg.norm(X[i][:2]-tips[D.mid[0]])), 3) for i in ids}))
b0 = D.build
def run(n, off):
    hold = pick(n, off)
    def build(link, core):
        XX, E2, pr, fix, kind = b0("留", core); pr = [p if k[0] != "口" or e[0] in hold else (1e-3*D.GAP, D.KS*D.GAP**3/12, 1e-6) for p, k, e in zip(pr, kind, E2)]; return XX, E2, pr, fix, kind
    D.build = build; return D.run("留", D.WIRE)
out = {}
for n in (3, 4, 6, 12):
    r = out[n] = run(n, 0.); print(f"\n[留め具 {n}個]")
    for s, o in r.items(): print(f"  {s}：横に {o['mv']:.1f}mm ／ 骨 {o['骨']:.0f}MPa・力÷限界 {o['座屈']:.2f} ／ 留め具1個 縦{o['口縦']:.0f}N 横{o['口横']:.0f}N", flush=True)
json.dump(out, open("EXPLORE_liftlatch.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
