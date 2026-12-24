"""H61 の判定と、穴の条件を細かく変えた表、傘の骨3mmのまま組んだ場合（重さはそろえない）。"""
import json, math, diag_netpattern as P
R = [r for r in json.load(open("RESULTS_pattern.json", encoding="utf-8")) if r[4] is not None]
best = lambda k, h, q: min((r for r in R if r[0] == k and r[4] >= h), key=lambda r: r[5][q], default=None)
print("同じ重さ。海綿を1とした平均の動き（節が固い／ゆるい）。－は組めない")
for h in (3.5, 4, 4.5, 4.75, 5, 5.25, 5.5, 6):
    b = [best("海綿", h, q) for q in (0, 2)]; t = []
    for k in P.KINDS:
        v = [best(k, h, q) for q in (0, 2)]; t.append(f"{k} "+("－" if not v[0] else "／".join(f"{v[i][5][q]/b[i][5][q]:.2f}" if b[i] else f"{v[i][5][q]:.1f}mm" for i, q in enumerate((0, 2)))))
    print(f"穴{h}cm以上：", "、".join(t))
o = lambda k, h, q: best(k, h, q)[5][q]/best("海綿", h, q)[5][q]
oth = [k for k in P.KINDS if k != "海綿"]; V = {"W1": all(1/o(k, 5, 0) <= .9 for k in oth), "W2": all(1/o(k, 5, 2) <= .9 for k in oth), "W3": o("四角", 5, 0) >= 2 and o("ハチの巣", 5, 0) >= 2, "W4 節が固い": min(o("三角", 4, 0), o("かごめ", 4, 0)) <= 1, "W4 節がゆるい": min(o("三角", 4, 2), o("かごめ", 4, 2)) <= 1}
for k, v in V.items(): print(k, "当たり" if v else "外れ")
print("海綿の動きは三角より", " ".join(f"{100*(1-1/o('三角', 5, q)):.1f}%小さい" for q in (0, 2)))
print("\n傘の骨 3mm のまま（穴5cm以上）")
V0 = P.VOL; rows = []
for r in R:
    if r[4] >= 4.8 and r[0] in ("海綿", "三角", "四角＋全部に×", "四角"):
        P.VOL = r[7]*math.pi*.003**2/4; n = P.ev(r[:4]); rows.append(n)
for k in ("海綿", "三角", "四角＋全部に×", "四角"):
    for n in sorted((n for n in rows if n[0] == k and n[4] >= 5), key=lambda n: n[5][0])[:3]: print(f"{k} 周り{n[1]}×{n[2]}段・上{n[3]}段 穴{n[4]:.1f}cm 動き {n[5][0]:.2f}／ゆるい {n[5][2]:.2f}mm 線 {n[7]:.1f}m/か所 → 傘 {n[7]*110/4.8:.0f}本/両")
P.VOL = 27.3*math.pi*.003**2/4; n = P.ev(["海綿", 6, 4, 2]); print(f"今の絵の網（海綿 6×4・上2）穴{n[4]:.1f}cm 動き {n[5][0]:.2f}／{n[5][2]:.2f}mm 線 {n[7]:.1f}m")
