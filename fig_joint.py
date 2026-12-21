"""つなぎ目の絵：傘の骨を重ね、燃えにくいガラス繊維のテープを巻き、燃えにくい接着剤で固める（2026-12-18、傘の布はやめた）。出力 fig_joint.png（寸法は5倍に拡大した座標で描く）"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import fig_handle as G, fig_net as FN, net_shape as S
f = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/"+("YuGothB.ttc" if b else "YuGothM.ttc"), s)
INK, SUB, K = "#1f2328", "#475467", 5.; RIB, DK = G.rgb("#e8792a"), G.rgb("#c2571a"); CL = [G.rgb("#dcd8cc"), G.rgb("#c9c4b6")]
LINES = [(0., np.array([0, 1., 0]), DK), (.0030, np.array([0, .7071, .7071]), RIB), (-.0030, np.array([0, -.7071, .7071]), RIB)]   # (奥行きのずれ, 向き, 色) 横1本・斜め2本
X = np.array([1., 0, 0])
def ribs(): return [(K*(X*o-u*.075), K*(X*o+u*.075), K*.0015, c, .35) for o, u, c in LINES]
def arm(o, u, smooth, upto=1.):
    out = []; n = 6
    for j in range(n):
        if (j+1)/n > upto+1e-9: break
        a, b = .004+.0030*j, .004+.0030*(j+1.15); q = min(1, (n-j)/3); r = (.0031+.0006*q) if smooth else (.0026+.00035*(j % 2)); tl = X*(0 if smooth else .0007)
        out.append((K*(X*o*(1-j/n*.0)+u*a-tl), K*(X*o+u*b+tl), K*r, CL[0] if smooth or j % 2 == 0 else CL[1], .55 if smooth else .08))
    return out
def cross(smooth, which=(0, 1)):                        # 交わる所に、向きを変えて2回かける帯
    if smooth: return [(K*X*-.0036, K*X*.0036, K*.0060, CL[0], .55)]
    out = []
    for w in which:
        e, p = (np.array([0, 0, 1.]), np.array([0, 1., 0])) if w == 0 else (np.array([0, 1., 0]), np.array([0, 0, 1.])); t = np.linspace(0, 2*math.pi, 25); ax, ay = (.0064, .0056) if w == 0 else (.0070, .0050)
        for k in np.linspace(-.0042, .0042, 22):
            q = [K*(X*ax*math.cos(v)+e*ay*math.sin(v)+p*(k+.0012*math.sin(v))) for v in t]; out += [(a, b, K*(.0013 if smooth else .0010), CL[0] if smooth else CL[w], .55 if smooth else .08) for a, b in zip(q, q[1:])]
    return out
def tail():                                             # 巻いている途中の帯の端
    c = lambda s: np.array([.0075+.010*math.sin(2.2*s), .004+.040*s, -.004-.030*s+.016*s*s]); out = []; ts = np.linspace(0, 1, 30)
    for k in np.linspace(-.0055, .0055, 48):
        q = [K*(c(s)+np.array([0, .55, .83])*k) for s in ts]; out += [(a, b, K*.0006, CL[1], .0) for a, b in zip(q, q[1:])]
    return out
def shot(caps, w, h):
    old = (G.W, G.H, G.w, G.h, G.SC, G.CAM, G.TGT, G.fw, G.rt, G.up); G.W, G.H, G.w, G.h = w, h, w*G.SS, h*G.SS; G.CAM = np.array([1.0, .34, .30]); G.TGT = np.zeros(3); v = G.TGT-G.CAM; G.fw = v/np.linalg.norm(v); G.rt = np.cross(G.fw, [0, 0, 1.]); G.rt /= np.linalg.norm(G.rt); G.up = np.cross(G.rt, G.fw); G.SC = G.h/2*4.3
    im = G.draw(caps); G.W, G.H, G.w, G.h, G.SC, G.CAM, G.TGT, G.fw, G.rt, G.up = old; return im
if __name__ == "__main__":
    M, gap, pw, ph = 40, 30, 640, 720; TW = 2*M+4*pw+3*gap; y = 210; im = Image.new("RGB", (TW, y+ph+170), "white"); d = ImageDraw.Draw(im)
    d.text((M, 26), "燃えにくいテープで、傘の骨をつなぐ", font=f(64, True), fill=INK)
    net = FN.close(pw, ph, hand=False); q = FN.spot(pw, ph); dd = ImageDraw.Draw(net); dd.ellipse([q[0]-46, q[1]-46, q[0]+46, q[1]+46], outline="#1f2328", width=6)
    A = [arm(o, s*u, False) for o, u, _ in LINES for s in (1, -1)]; B = [arm(o, s*u, True) for o, u, _ in LINES for s in (1, -1)]; sm = lambda L: [c for a in L for c in a]
    for i, (t, s, p) in enumerate((("網のつなぎ目", "下はゴム、上の濃い色は2本束ね", net), ("1  骨を重ねる", "横の骨1本と、斜めの骨2本", shot(ribs(), pw, ph)), ("2  テープを巻く", "燃えにくいガラス繊維のテープ", shot(ribs()+sm(A[:4])+cross(False)+tail(), pw, ph)), ("3  接着剤で固める", "燃えにくい接着剤", shot(ribs()+sm(B)+cross(True), pw, ph)))):
        x = M+i*(pw+gap); d.text((x, y-60), t, font=f(42, True), fill=INK); im.paste(p, (x, y)); d.text((x, y+ph+14), s, font=f(34), fill=SUB)
    d.text((M, y+ph+92), "イメージ図。骨の太さは3mm、つなぎ目を巻いた後は約8mm。手が届く下の部分（180cmまで）は、つないだ後に燃えにくいゴムで包んで太さ10mmにする。強さと燃えにくさは実物で確かめていない。", font=f(28), fill=SUB); im.save("fig_joint.png"); print(im.size)
