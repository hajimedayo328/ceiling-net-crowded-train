"""探索：傘の軸で止める形のひもを、伸びにくいワイヤーに替える。EA 150kN＝鋼のワイヤー 太さ約1.5mm・E=85GPa（仮定）。"""
from diag_shaft import go
for lab, a in (("ワイヤー＋軸・張りなし", dict(pre=0)), ("ワイヤー＋軸・張り0.1%", dict(pre=.001)), ("同・下100N", dict(pre=.001, fz=100)), ("同・太さ12cm", dict(pre=.001, R=.06)), ("ワイヤー・軸なし（止め忘れ）", dict(pre=0, shaft=False)), ("半分の細さ75kN・張り0.1%", dict(pre=.001, c=7.5e4))):
    a = dict(a); c = a.pop("c", 1.5e5); m, a1, a2, s, r = go(10, 5, c, **a); print(f"{lab}：{m}段 横の動き 平均 {a1:.1f} 最大 {a2:.1f}mm ／ 軸の押される力 {s:.0f}N ／ 骨の押される力 {r:.0f}N", flush=True)
