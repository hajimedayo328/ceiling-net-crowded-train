"""探索：今の形（列90cm版、net_double_brake_r90.json）で、骨が覆い（下180cmまでの燃えにくいゴム、太さ10mm）を突き抜けるかを見る。
突き抜けるのは (1) 骨が折れて尖った端が出る (2) 覆いが伸びて切れる のどちらか。(1) は骨の応力とグラスファイバー棒の強さ700MPa（未確認）の比、(2) は覆いの外側のひずみとゴムの切れる伸び（数百%、未確認）の比で見る。
ゴムの固さは未確認なので 0.005GPa（ふつうのゴム、仮定）と、固い場合 0.5GPa（前の布＋接着剤と同じ）を並べる。計算は diag_edge.py と同じ（場面は diag_upper.py：急ブレーキ1人112N、いつも64N）。"""
import json, net_shape as S, diag_edge as Ed, diag_upper as U
assert S.ROWS == (.9, 1.4, 1.9)
Ed.num = {tuple(tuple(p) for p in s): v for s, v in json.load(open(S._f))}; Ed.ns = [Ed.num.get(s, 1) for s in Ed.sig]
STR = 700.
show = lambda o: " ／ ".join(f"{k} {v[0]:.0f}" + (f"・{v[1]:.2f}" if v[1] else "") for k, v in sorted(o.items()))
print("値は 骨の応力MPa・力÷限界（固い）、覆いの外側のひずみは%")
worst = 0
for per, nm in ((U.BRK, "急ブレーキ（1人112N）"), (U.NOW, "いつも（1人64N）")):
    for Ew, en in ((0, "覆いの固さを入れない"), (.005e9, "ゴム 0.005GPa"), (.5e9, "固い覆い 0.5GPa")):
        o = Ed.run(Ew, [(Ed.ZB, .010)], per); print(f"{nm}・{en}：", show(o), flush=True)
        worst = max(worst, max(v[0] for k, v in o.items() if "ひずみ" not in k))
print(f"\n一番大きい骨の応力 {worst:.0f}MPa → 強さ700MPaとの比 {STR/worst:.1f}倍の余裕（強さは未確認）")
