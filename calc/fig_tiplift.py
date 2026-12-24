"""説明の絵：駅での上げ方2通り（網全体／先端だけ）を横から見た図。寸法は net_shape と同じ。先端だけの案は、上の広がった部分は動かず、先の部分が中へ引っ込む。"""
import numpy as np, net_shape as S; from PIL import Image, ImageDraw, ImageFont
W, H, s = 2400, 1250, 1150; f = lambda n, b=1: ImageFont.truetype("C:/Windows/Fonts/"+("meiryob.ttc" if b else "meiryo.ttc"), n); NAVY, BLUE, SKY, PALE, RED = (11, 31, 58), (29, 78, 216), (14, 165, 233), (147, 197, 253), (226, 88, 62)
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); PW = W/3; Y = lambda z: 190+(S.ZC-z)*s
def net(cx, dl, du):
    for k in (-.5, .5):
        X = cx+k*S.A*s*.98
        for part in (0, 1):
            for a, b, _ in S.CELL:
                lo = S.low(a, b)
                if lo != bool(part): continue
                z = dl if lo else du; d.line([X+a[0]*s*.98, Y(a[2]+z), X+b[0]*s*.98, Y(b[2]+z)], fill=BLUE if lo else PALE, width=9 if lo else 3)
        d.rounded_rectangle([X-85, Y(S.LO[0][0]+dl)-14, X+85, Y(S.LO[0][0]+dl)+14], 14, fill=SKY)
def arrow(x, z0, z1, c=RED):
    d.line([x, Y(z0), x, Y(z1)+30], fill=c, width=14); d.polygon([(x, Y(z1)), (x-28, Y(z1)+36), (x+28, Y(z1)+36)], fill=c)
T = [("走っている間", "網の上は、天井から18cm離れている", 0, 0), ("駅：網全体が上がる", "今までの計算はこちら", .18, .18), ("駅：先端だけ上がる", "上の網は動かず、先が中へ引っ込む", .18, 0)]
for i, (t, u, dl, du) in enumerate(T):
    pane = Image.new('RGB', (int(PW)-30, H-90), 'white'); d = ImageDraw.Draw(pane); x0 = 0; PQ = pane.width; cx = PQ/2
    d.rectangle([x0+20, 190-26, x0+PQ-20, 190], fill=(148, 163, 184)); net(cx, dl, du); d.text((x0+30, 22), t, font=f(50), fill=NAVY); d.text((x0+30, 92), u, font=f(32, 0), fill=(71, 85, 105))
    for z, n in ((1.55, "155cm"), (1.73, "173cm")):
        on = abs(z-1.55-dl) < 1e-6
        for q in range(int(x0+30), int(x0+PQ-30), 26): d.line([q, Y(z), q+13, Y(z)], fill=(200, 208, 220) if not on else (100, 116, 139), width=3)
        if on: d.text((x0+34, Y(z)+20), "下の端 "+n, font=f(38), fill=NAVY)
    if dl: arrow(cx, 1.60, 1.78)
    if not i: d.line([cx, Y(S.ZC), cx, Y(S.ZT)], fill=RED, width=6); d.text((cx+14, Y(2.25)), "18cm", font=f(38), fill=RED, stroke_width=6, stroke_fill="white")
    im.paste(pane, (int(PW*i)+15, 0))
d = ImageDraw.Draw(im); [d.line([PW*k, 20, PW*k, H-110], fill=(226, 232, 240), width=4) for k in (1, 2)]
d.text((30, H-60), "横から見た2か所分。寸法は計算に使った形と同じ。先を引っ込める仕組みそのものは、まだ設計していない。", font=f(28, 0), fill=(71, 85, 105)); im.save("fig_tiplift.png")
