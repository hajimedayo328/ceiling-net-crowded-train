"""探索8（事前登録なし）：めちゃくちゃ変な形。つかめる数（つり革＋ポール＋横棒）は176にそろえ、足りない分は座席前2列のつり革で埋める。
寄りかかり（lean）は数に入れない（壁・柱・仕切りの面）。lean の多い形は有利になりうるので、表に lean 数も出す。"""
import json, math, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_layouts as e
import explore_round5 as x5

A = e.AISLE
BAYS = [(0.3, 1.75), (3.05, 6.65), (7.95, 11.55), (12.85, 16.45), (17.75, 19.2)]
ROWS = (0.75, 2.05)

def obst(x, y):                      # つかめない床の障害物（ポールの足など）
    return d.Fac("pole", 0, (x, y))

def box(cx, cy, hx, hy):             # 太い柱（四角）の4辺
    p = [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]
    return [(p[i], p[(i + 1) % 4]) for i in range(4)]

def lay(facs, panels=(), extra_lean=()):
    return (e.fill_straps(list(facs), ROWS) + list(extra_lean), list(panels))

def designs():
    D = {}
    D["B0 今の車両"] = (d.strap_rows(ROWS, 0.35) + d.seat_end_poles(), [])
    D["L3 通路の森（前回の勝ち）"] = lay(x5.line(16, A))
    # 1 ハチの巣：床一面に六角格子のポール（つり革なし）
    hp = []
    for j, y in enumerate((0.95, A, 1.85)):
        x = 0.6 + (0.5 if j % 2 else 0.0)
        while x < d.CAR_L - 0.4:
            hp.append(d.pole(x, y, 3)); x += 1.0
    D["H1 ハチの巣ポール（床一面の六角格子）"] = lay(hp[: 176 // 3])
    # 2 斜めポール：天井の座席前から通路の反対側の床へ（2Dでは通路を横切る棒＋床の足）
    dg = []
    for i, x in enumerate(0.9 + k * 1.2 for k in range(16)):
        y0, y1 = (0.6, 2.0) if i % 2 else (2.2, 0.8)
        dg += [d.Fac("bar", 3, (x, y0), (x + 0.3, y1), d.BAR_REACH, True, "pole"), obst(x + 0.3, y1)]
    D["H2 斜めポール（天井から床へ、互い違い）"] = lay(dg)
    # 3 風車ポール：ポール＋胸の高さの腕4本（腕はつかめて、体を止める）
    wm, wp = [], []
    for x in (1.2 + k * 2.45 for k in range(8)):
        wm.append(d.pole(x, A, 4))
        for ex, ey in ((0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
            wm.append(d.Fac("bar", 1, (x, A), (x + ex, A + ey), d.BAR_REACH, True, "pole"))
            wp.append(((x + ex * 0.15, A + ey * 0.15), (x + ex, A + ey)))
    D["H3 風車ポール（腕4本、8か所）"] = lay(wm, wp)
    # 4 通路の真ん中に背もたれ壁（ドアの前は切れている）＋両面に寄りかかり
    div = [((a + 0.2, A), (b - 0.2, A)) for a, b in BAYS]
    D["H4 通路の真ん中に背もたれ壁"] = lay(d.seat_end_poles(), div, d.panel_lean(div))
    # 5 魚の骨：座席の前から斜めに出る短い仕切り（両面に寄りかかり）
    fb = []
    for a, b in BAYS:
        x = a + 0.4
        while x + 0.5 < b:
            fb += [((x, 0.45), (x + 0.45, 1.0)), ((x, 2.35), (x + 0.45, 1.8))]
            x += 1.0
    D["H5 魚の骨（斜めの短い仕切り）"] = lay(d.seat_end_poles(), fb, d.panel_lean(fb))
    # 6 天井からぶら下がるクッション（サンドバッグ）：通路の真ん中、0.6mおき、前後2人が寄りかかる
    sb = [d.Fac("lean", 2, (x, A), None, 0.30) for x in [0.6 + k * 0.6 for k in range(32)]]
    D["H6 天井からぶら下がるクッション（サンドバッグ）"] = lay(d.seat_end_poles(), (), sb)
    # 7 ドアのまわりを囲む天井の輪っか手すり
    dr = []
    for x in d.DOORS:
        poly = [((x - 0.9, 0.5), (x + 0.9, 0.5)), ((x + 0.9, 0.5), (x + 0.9, 2.3)), ((x + 0.9, 2.3), (x - 0.9, 2.3)), ((x - 0.9, 2.3), (x - 0.9, 0.5))]
        dr.append(d.Fac("bar", 14, poly[0][0], None, d.BAR_REACH, True, None, poly))
    D["H7 ドアを囲む天井の輪っか"] = lay(d.seat_end_poles()[:6] + dr)
    # 8 太い柱（30cm角）に寄りかかり＋ポール4人：通路の真ん中に2.4mおき
    co, cp, cl = [], [], []
    for x in (1.2 + k * 2.45 for k in range(8)):
        co.append(d.pole(x, A, 4, 0.55))
        cp += box(x, A, 0.15, 0.15)
    D["H8 太い柱（30cm角、8本）"] = lay(co, cp, d.panel_lean(cp))
    # 9 つり革の木：通路の真ん中のポールから枝が6本（1本6人、手が届く0.6m）
    D["H9 つり革の木（枝6本）"] = lay(x5.line(10, A, 6, reach=0.6))
    # 10 S字の天井レール（ロックあり、通路を蛇行）
    s_poly, x, up = [], 0.4, True
    while x + 1.2 < d.CAR_L:
        s_poly += [((x, 0.75 if up else 2.05), (x + 0.6, 2.05 if up else 0.75)), ((x + 0.6, 2.05 if up else 0.75), (x + 1.2, 2.05 if up else 0.75))]
        x += 1.2; up = not up
    D["H10 S字（ジグザグ）の天井レール"] = lay(d.seat_end_poles() + [d.Fac("strap", 110, s_poly[0][0], None, d.STRAP_REACH, True, None, s_poly)])
    # 11 背中合わせの二人用ポール（Yの字、2本の足が通路に並ぶ）
    yy = []
    for x in (0.9 + k * 0.9 for k in range(21)):
        yy.append(d.pole(x, A - 0.25 if int(x / 0.9) % 2 else A + 0.25, 2))
    D["H11 細いポールを0.9mおきに互い違い（21本×2人）"] = lay(yy)
    # 12 通路の真ん中に天井から縦ロープのカーテン（0.3mおき、ふにゃふにゃ＝つり革と同じ上限）
    D["H12 縦ロープのカーテン（通路の真ん中）"] = lay(d.strap_rows((A,), 0.3, 0.6, d.CAR_L - 0.6))
    return {k: (f + d.lean_facs(), p) for k, (f, p) in D.items()}

DES = designs()
def job(a):
    name, r, s = a
    f, p = DES[name]
    return name, r, s, d.run(d.Layout(name, f, p), r, s)

if __name__ == "__main__":
    rates = (1.5, 2.0); seeds = range(20000, 20020)
    for k, (f, p) in DES.items():
        L = d.Layout(k, f, p)
        print(f"{k}: つかめる{L.slots()}  寄りかかり{sum(x.cap for x in f if x.kind == 'lean')}", flush=True)
    with Pool(8) as pool:
        res = pool.map(job, [(n, r, s) for n in DES for r in rates for s in seeds])
    json.dump(res, open("EXPLORE_layouts_8.json", "w", encoding="utf-8"), ensure_ascii=False)
    for r in rates:
        print(f"\n=== 混雑率{r*100:.0f}%（20通り） ===\nよろけ(±SE)   つかまれない  押される上位10%  3人以上と接触  形")
        rows = []
        for name in DES:
            v = [x[3] for x in res if x[0] == name and x[1] == r]
            m = {k: statistics.mean(q[k] for q in v) for k in v[0]}
            rows.append((m["stumble"], statistics.stdev(q["stumble"] for q in v) / 20 ** 0.5, m, name))
        for st, se, m, name in sorted(rows, key=lambda x: x[0]):
            print(f"{st:6.1%}±{se:4.1%} {m['unheld']:10.1%} {m['press_top10']:12.0f}N {m['touch3']:10.1%}  {name}")
