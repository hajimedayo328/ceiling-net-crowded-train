"""探索：指が通る穴（網目に入る一番大きい円）をほぼそろえて比べる。横の硬さの高さごとの表も作る。"""
import json, math
import diag_lattice as g
r3 = math.sqrt(3)
def hole(k, a):   # a：1マスの幅。内接円の直径（線の太さは引いていない）
    return {"四角": a, "ハチの巣": a, "三角": a/r3, "かごめ": a*r3/2, "四角＋全部に×": a*(math.sqrt(2)-1), "海綿": a}[k]
if __name__ == "__main__":
    for mass in (.2, .1):
        print(f"\n重さ{mass*1000:.0f}g、半径5cm")
        for k in ("四角", "ハチの巣", "三角", "かごめ", "四角＋全部に×", "海綿"):
            for n in (4, 5, 6, 8, 10, 12):
                if k == "海綿" and n % 2: continue
                a = 2*math.pi*5/n; r = g.test(k, mass, .05, n)
                print(f"  {k:10s} 周り{n:2d}マス 穴 {hole(k, a):4.1f} cm 動き 平均 {r[0]:6.2f} 最大 {r[1]:6.2f} mm 線 {r[2]:.1f} mm", flush=True)
