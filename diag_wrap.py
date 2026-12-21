"""探索：手と顔が届く下の部分（155〜180cm）の骨に傘の布を巻いて太くしたとき。穴の大きさ・握ったときの圧力・布の量・重さ。
仮定（未確認）：傘の布の厚さ0.15mm、傘1本の布1.018m²（diag_joint.py と同じ）、布＋接着剤の密度1.4g/cm³、指4本の幅7cm。"""
import math, numpy as np, net_shape as S, confirm_height as H, statistics as St
from scipy.spatial import cKDTree
T_CL, UMB, RHO, HAND = .15e-3, 1.018, 1400, .07
seg = [(a, b) for a, b, _ in S.CELL]; low = [(a, b) for a, b in seg if max(a[2], b[2]) <= S.LO[-1][0]+1e-6]
Llow = sum(np.linalg.norm(b-a) for a, b in low); print(f"下の部分の骨：1か所 {len(low)}本・{Llow:.2f}m（上の部分は {sum(np.linalg.norm(b-a) for a, b in seg)-Llow:.2f}m）")
z, r = zip(*S.LO); rd = lambda q: np.interp(q, z, r); th = np.arange(0, 2*math.pi, math.pi/90)
def holes(rib_r):                                      # diag_tip_hole.py と同じ測り方（段ごとの一番大きい穴の直径、先のクッション込み）
    Pt = np.array([a*(1-t)+b*t for a, b in seg for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b-a)/.002)))]); T = cKDTree(Pt); out = []
    for a, b in zip(z, z[1:]):
        best = 0
        for q in np.linspace(a, b, 40):
            Q = np.c_[rd(q)*np.cos(th), rd(q)*np.sin(th), np.full(len(th), q)]; d = T.query(Q)[0]-rib_r; d = np.minimum(d, q-z[0]-S.CUSH); best = max(best, d.max())
        out.append(200*best)
    return out
print("\n太さ ／ 穴（下の段から、cm） ／ 握る圧力 64N・80kgぶら下がり ／ 布 1か所・1両（傘の本数） ／ 増える重さ 1両")
for D in (.003, .006, .008, .010, .012):
    h = holes(D/2); add = math.pi/4*(D**2-.003**2); cl = add/T_CL*Llow; kg = add*Llow*RHO
    print(f"{D*1000:.0f}mm{'（今）' if D == .003 else ''} ／ {' '.join(f'{x:.1f}' for x in h)} ／ {64/(HAND*D)/1e3:.0f}・{785/(HAND*D)/1e3:.0f}kPa ／ {cl:.2f}m²・{cl*110/UMB:.0f}本 ／ {kg*110:.1f}kg")
g = [x for s in range(200) for x in H.people(1000, 900000+s, .5)]
print(f"\n楽に手が行く高さ（身長の0.97倍）が180cmより上＝巻いていない上の骨に手が行く人 {100*St.mean(.97*x > 180 for x in g):.1f}%")
print(f"目の高さ（身長の93%＋2.5cm）が155〜180cm＝巻いた部分が顔の高さに来る人 {100*St.mean(155 <= .93*x+2.5 <= 180 for x in g):.0f}%、180cmより上 {100*St.mean(.93*x+2.5 > 180 for x in g):.1f}%")
