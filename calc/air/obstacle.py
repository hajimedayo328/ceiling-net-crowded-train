"""空気の断面モデル（cabin.py）に、持ち手の空気の抵抗（Cd・a、1/m）を足す。2026-12-18 探索。
網：net_shape.py の今の形（列 0.9・1.4・1.9m、110か所）の骨を、車両の長さの向きに1か所の間隔（A=52.7cm）で平均した、断面の1マスあたりの骨の見かけの面積（太さ×長さ÷体積）。
  下の部分（180cmまで）はゴムで包んで太さ10mm、束ねた骨は本数ぶん、天井から支える鋼の棒（太さ10mm、2.10〜2.28m）も入れる。
パイプ：鋼のパイプ 直径25mm を同じ110か所に 1.55m から天井まで。
Cd = 1.2（円柱の値、仮定）。断面モデルの天井は2.2m（網の計算は2.28m）なので、2.2mより上は切る。"""
import sys, math, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
CD = 1.2
def drag(kind, y, z, h):
    import net_shape as S
    ny, nz = len(y), len(z); a = np.zeros((ny, nz)); A = S.A
    def add(p, q, dia):
        L = float(np.linalg.norm(np.subtract(q, p))); n = max(2, int(L/.005))
        for t in (np.arange(n)+.5)/n:
            yy, zz = p[1]+t*(q[1]-p[1]), p[2]+t*(q[2]-p[2]); j, k = int(yy/h), int(zz/h)
            if 0 <= j < ny and 0 <= k < nz: a[j, k] += dia*L/n/(h*h*A)
    rows = S.ROWS
    if kind == "NET":
        for ty in rows:
            for (pa, pb, _), nb in zip(S.CELL, S.TWO):
                dia = 2*S.WRAP if S.low(pa, pb) else .003*max(1, nb)
                add((0, pa[1]+ty, pa[2]), (0, pb[1]+ty, pb[2]), dia)
            for pa, pb in S.hang(0, ty): add(pa, pb, .010)
            add((0, ty, S.LO[0][0]), (0, ty, S.ZC), .002)        # 芯
    elif kind == "PIPE":
        for ty in rows: add((0, ty, 1.55), (0, ty, 2.28), .025)
    else:
        raise ValueError(kind)
    return CD*a
if __name__ == "__main__":
    h = .04; y, z = (np.arange(70)+.5)*h, (np.arange(55)+.5)*h
    for k in ("NET", "PIPE"):
        D = drag(k, y, z, h); print(k, f"最大 {D.max():.2f} 1/m（人の体 2.4）", f"0でないマス {int((D > 0).sum())}", f"合計 {D.sum()*h*h:.3f} m")
