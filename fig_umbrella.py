"""イメージ図：忘れ物の傘 → 骨 → 折り紙の持ち手、と車内（混んでいる時／空いている時）。出力 fig_umbrella.png
車内の持ち手の位置は、計算で選んだ55本（diag_place_tube.py）と同じ。人の数と並びは絵のためのもの。"""
import math, random, numpy as np
from PIL import Image, ImageDraw, ImageFont
import car_draw as C, diag_kresling as K, fig_handle as G
f = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/"+("YuGothB.ttc" if b else "YuGothM.ttc"), s)
INK, SUB, ORG = "#1f2328", "#475467", "#ef8a3c"

# ---- 上の段：傘と骨 ----
S0, TIP, RIB = .46, np.array([0, .065, .045]), .60*.43          # 見やすいよう縮めて描く
AX = np.array([0, -.20, -1.]); AX /= np.linalg.norm(AX); E1 = np.array([1., 0, 0]); E2 = np.cross(AX, E1)
def rib(k, s):                                                # 骨 k の、先端から s（0〜1）の点
    a = 2*math.pi*(k+.35)/8; th = 1.05*s; r = RIB*math.sin(th)/1.05*1.0; z = RIB*(1-math.cos(th))/1.05*1.35
    return TIP+AX*z+r*(math.cos(a)*E1+math.sin(a)*E2)
def shaft(gray):
    P = lambda z, y=0: TIP+AX*z+E2*y; c = G.rgb("#b4bcc7") if gray else G.rgb("#7d8794"); h = G.rgb("#b4bcc7") if gray else G.rgb("#6b4a35"); L = .47
    out = [(P(-.03), P(L), .0042, c, .4)]; q = [P(L-.05), P(L)]+[P(L+.034*math.sin(t), .034*(1-math.cos(t))) for t in np.linspace(0, math.pi, 9)]
    return out+[(a, b, .0085, h, .3) for a, b in zip(q, q[1:])]
def ribs(col, r=.0036):
    out = []
    for k in range(8):
        q = [rib(k, s) for s in np.linspace(0, 1, 8)]; out += [(a, b, r, col, .4) for a, b in zip(q, q[1:])]
        out.append((rib(k, .48), TIP+AX*.17, .0019, G.rgb("#b4bcc7"), .3))
    return out
def umbrella(cloth=(58, 110, 165), seam="#274f7a"):
    im = G.draw(shaft(False)).resize((G.W*2, G.H*2), Image.LANCZOS); d = ImageDraw.Draw(im); T = []
    sc = lambda p: tuple(v*2/G.SS for v in G.scr(p)[:2])
    for k in range(8):
        for i in range(10):
            for j in range(6):
                q = []
                for s, u in ((i/10, j/6), ((i+1)/10, j/6), ((i+1)/10, (j+1)/6), (i/10, (j+1)/6)):
                    p = rib(k, s)*(1-u)+rib(k+1, s)*u; q.append(p+AX*(-.030*s*(1-s**3)*4*u*(1-u)*.5-.016*s**6*4*u*(1-u)))
                n = np.cross(q[2]-q[0], q[3]-q[1]); n /= np.linalg.norm(n)+1e-12; m = sum(q)/4; n = -n if n@AX > 0 else n
                T.append((np.linalg.norm(m-G.CAM), q, n, (m-G.CAM)@n < 0))
    for _, q, n, out in sorted(T, key=lambda t: -t[0]):
        k = .50+.55*max(0, n@G.LIGHT); c = np.array(cloth)*(k if out else .42); c = tuple(int(min(255, v)) for v in c); d.polygon([sc(p) for p in q], fill=c, outline=c)
    for k in range(8):
        q = [rib(k, s)-AX*.002 for s in np.linspace(0, 1, 12)]
        if (rib(k, .7)-TIP)@(G.CAM-TIP) > 0: d.line([sc(p) for p in q], fill=seam, width=3)
    return im.resize((G.W, G.H), Image.LANCZOS)

# ---- 下の段：車内 ----
DOORS = C.DOORS; PLACE = sorted({(round(x, 2), y) for c in DOORS for y, o in ((.75, (0, -1.75, 1.75)), (2.05, (0, -1.75, 1.75)), (1.4, (0, -.35, .35, -1.05, 1.05, -1.75, 1.75, -2.45, 2.45))) for x in (c+v for v in o) if .1 < x < C.LEN-.1})
T1 = math.radians(10); X0, EL, KIND, HH = K.build(5, .05, T1, 6); XF = K.build(5, .05, T1, 6, flat=True)[0].copy(); XF[:, 2] *= .011/.006
RING = [C.PIPE-.015-HH*k for k in range(1, 7)]
def handle(x, y, flat):
    X = (XF if flat else X0)+np.array([x, y, C.PIPE-.015]); s = sorted(range(len(EL)), key=lambda i: -(X[EL[i][0]][0]+X[EL[i][1]][0]))
    for i in s:
        a, b = X[EL[i][0]], X[EL[i][1]]; back = (a[0]+b[0])/2 > x+.01; c = {"輪": "#8a3f1c", "山": "#e8792a", "谷": "#f0a04e"}[KIND[i]] if not back else {"輪": "#c79a84", "山": "#f3c6a0", "谷": "#f7d9b8"}[KIND[i]]
        C.seg(a, b, .0048 if KIND[i] == "輪" else .0036, c)
    C.seg((x, y-.06, C.PIPE-.015), (x, y+.06, C.PIPE-.015), .012, "#5b6573")
COL = ["#d9826b", "#3f5f8a", "#b98bb0", "#8b9f5e", "#c8a552", "#59708c", "#a65d57", "#5d8aa8", "#7c8f6b", "#8a7aa8"]; HAIR = ["#3a2c26", "#1f1c1b", "#4a3a32", "#25211f"]
def car(busy, w=1330, h=860):
    C.W, C.H, C.F, C.CX, C.CY, C.CZ = w, h, 960, 4.85, 1.62, 1.56; C.im = Image.new("RGB", (w*C.SS, h*C.SS), "#f3f5f7"); C.dr = ImageDraw.Draw(C.im); C.room(); OB, rng = [], random.Random(8 if busy else 3); near = C.CX+1.75
    hs = [p for p in PLACE if p[0] > near]; OB += [(x, lambda x=x, y=y: handle(x, y, not busy)) for x, y in hs]
    for y in (.75, 2.05, 1.4):
        for a in np.arange(C.CX+.3, C.LEN, .3): OB.append((a+.16, lambda a=a, y=y: C.seg((a, y, C.PIPE), (min(a+.3, C.LEN), y, C.PIPE), .016, "#8f99a6")))
        for x in np.arange(6.9, C.LEN, 1.8): OB.append((x, lambda x=x, y=y: C.seg((x, y, C.PIPE), (x, y, C.CEIL), .014, "#a3acb8")))
    for a, b in C.SEATS:
        for e in (a, (a+b)/2, b):
            if near < e < C.LEN-.1: OB += [(e, lambda e=e, y=y: C.seg((e, y, .43), (e, y, C.PIPE+.2), .017, "#aab3bf")) for y in (.47, C.WID-.47)]
    for a, b in C.SEATS[1:]:
        for x in np.arange(a+.25, b-.1, .46):
            for sd in (0, C.WID):
                if rng.random() < (.95 if busy else .35): c, hr = rng.choice(COL), rng.choice(HAIR); OB.append((x, lambda x=x, sd=sd, c=c, hr=hr: C.seated(x, sd, c, hr)))
    def stand(x, y, ht, grip, side, c, hr, bag, lh):
        a = (x, y, ht, c, rng.choice(["#39424f", "#2e3540", "#4a4f5a"]), hr, y+side, 0, bag, lh); OB.append((x, lambda: C.person(*a)))
        s = ht/1.7; sh = 1.40*s; w = .19*s
        if grip is None: g = (x, y+side*(w+.02), .84*s); e = (x, y+side*(w+.05), 1.08*s)
        else: gx, gy = grip; z = min(RING, key=lambda r: abs(r-.99*ht)); g = (gx-.045, gy-side*.045, z); e = ((x+gx)/2, y+side*max(w*.9, abs(gy-y)*.62), (sh+z)/2-.08)
        def arm(): C.seg((x, y+side*w*.9, sh-.04), e, .05*s, c, 1.06); C.seg(e, g, .038*s, "#e6b998" if grip is None else "#eec3a4"); C.disc(*g, .043*s, "#eec3a4")
        OB.append((min(x, g[0])-.07, arm))
    P = lambda: (rng.choice(COL), rng.choice(HAIR), rng.random() < .4, rng.random() < .45)
    if busy:
        front = [((6.95, 1.4), 7.10, .93, 1.55, 1, ("#d9826b", "#3a2c26", False, True)), ((6.95, 1.4), 7.10, 1.86, 1.80, -1, ("#3f5f8a", "#1f1c1b", True, False)), ((7.3, 2.05), 7.55, 2.45, 1.66, -1, ("#b98bb0", "#4a3a32", False, True)), ((7.3, .75), 7.55, .34, 1.72, 1, ("#8b9f5e", "#3a2c26", False, False)), ((7.65, 1.4), 7.85, 1.36, 1.62, 1, ("#c8a552", "#4a3a32", False, False))]
        for g, x, y, ht, sd, p in front: stand(x, y, ht, g, sd, *p)
        for g in hs:
            if g[0] < 7.7: continue
            for dy in ((-.40, .40) if g[1] == 1.4 else ((-.36,) if g[1] < 1 else (.36,))):
                stand(g[0]+rng.uniform(.0, .14), g[1]+dy, rng.uniform(1.52, 1.82), g, 1 if dy < 0 else -1, *P())
    else:
        stand(9.4, .95, 1.62, None, 1, "#5d8aa8", "#3a2c26", False, True); stand(12.2, 2.2, 1.75, None, -1, "#7c8f6b", "#25211f", True, False)
    for _, fn in sorted(OB, key=lambda o: -o[0]): fn()
    return C.im.resize((w, h), Image.LANCZOS)

if __name__ == "__main__":
    M, GAP, WW = 40, 60, 1330; TW = M*2+WW*2+40; pw = (TW-2*M-3*GAP)//4; ph = 850; y1 = 190
    im = Image.new("RGB", (TW, y1+ph+170+90+860+100), "white"); d = ImageDraw.Draw(im)
    d.text((M, 26), "忘れ物の傘の骨で作る、折り紙の持ち手", font=f(64, True), fill=INK)
    P = [("1  電車に忘れられた傘", "持ち主に戻らなかったものを使う", umbrella()), ("2  骨だけを取り出す", "持ち手1本に、傘 約1.6本分の骨", G.draw(shaft(True)+ribs(G.rgb(ORG)))), ("3  折り紙の形に組む", "長さ45cm。どの段でも持てる", G.draw(G.origami("伸"))), ("4  使わない時は畳む", "約7cmになり、パイプのすぐ下に収まる", G.draw(G.origami("畳")))]
    for i, (t, s, p) in enumerate(P):
        x = M+i*(pw+GAP); k = pw/p.width; q = p.resize((pw, int(p.height*k)), Image.LANCZOS); q = q.crop((0, 0, pw, ph)); im.paste(q, (x, y1)); d.text((x, y1-56), t, font=f(38, True), fill=INK); d.text((x, y1+ph+14), s, font=f(32), fill=SUB)
        if i < 3: a, b = x+pw+12, y1+ph//2; d.polygon([(a, b-26), (a+36, b), (a, b+26)], fill=ORG)
    y2 = y1+ph+170
    for i, (t, b) in enumerate((("混んでいる時：伸ばして、好きな高さを持つ", True), ("空いている時：畳んで、パイプのすぐ下に収める", False))):
        x = M+i*(WW+40); d.text((x, y2-58), t, font=f(38, True), fill=INK); im.paste(car(b), (x, y2))
    im = im.crop((0, 0, TW, y2+860+70)); d = ImageDraw.Draw(im); d.text((M, y2+872), "イメージ図。持ち手の形・寸法・1両55本の位置は計算と同じ。人の数、傘の大きさは見やすく変えている。骨の本数は8本骨・1本60cmと置いた計算。", font=f(26), fill=SUB)
    im.save("fig_umbrella.png"); print(im.size, len(PLACE))
