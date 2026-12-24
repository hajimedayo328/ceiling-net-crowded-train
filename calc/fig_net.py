"""イメージ図：天井の網目（海綿の模様の1枚の面が、110か所だけ手の高さまで下りてくる）。形は net_shape.py（固さの計算と同じ）。出力 fig_net.png"""
import math, random, numpy as np
from PIL import Image, ImageDraw, ImageFont
import car_draw as C, net_shape as S, fig_handle as G, diag_lattice as g, fig_umbrella as UM
f = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/"+("YuGothB.ttc" if b else "YuGothM.ttc"), s)
INK, SUB = "#1f2328", "#475467"; HZ = .60
mix = lambda a, b, t: tuple(int(round(x+(y-x)*t)) for x, y in zip(a, b)); DEEP, PALE, WHITE = (190, 78, 22), (244, 166, 88), (255, 240, 224)
def tone(z, dg, back):
    c = mix(DEEP, PALE, min(1, max(0, (z-1.5)/.55))); c = mix(c, WHITE, .22 if dg else 0); return mix(c, WHITE, .50 if back else 0)
TWOC = (206, 98, 32)                                    # 束ねた骨の色
WRAPC = [(176, 70, 24), (214, 112, 52)]                 # 下の部分（燃えにくいゴムで包んだ骨）の色：たて横・斜め。網とつながって見える色（2026-12-18、傘の布はやめた）
def P(x, y, z): d = max(x-C.CX, .12); return (C.SS*(C.W/2+C.F*(y-C.CY)/d), C.SS*(C.H*HZ-C.F*(z-C.CZ)/d))
COL = ["#5f86a8", "#3f5f8a", "#8f8fb0", "#7c8f6b", "#8d96a3", "#59708c", "#6f7f8f", "#5d8aa8", "#93a08a", "#8a7aa8"]; HAIR = ["#3a2c26", "#1f1c1b", "#4a3a32", "#25211f"]
RING = [z for z, _ in S.LO[:4]]; SOFT = "#1f7a8c"
def cushion(x, y):                                      # 先を包む柔らかい輪（下の端の四角に沿う）
    z, q = S.LO[0]; p = [np.array([x+q*math.cos(k*math.pi/2), y+q*math.sin(k*math.pi/2), z]) for k in range(4)]; return [(p[k], p[(k+1) % 4]) for k in range(4)]
CORE = "#4b5563"                                         # 芯（先から天井まで通す鋼のワイヤー）。ぶら下がったときの体重を受ける（diag_hang.py）
def core(x, y):
    z, r = S.LO[0]; return [(np.array([x, y, z]), np.array([x, y, S.ZC]))]+[(np.array([x-r*c, y-r*s, z]), np.array([x+r*c, y+r*s, z])) for c, s in ((1, 0), (0, 1))]
def net(x, y, cell=None, hangf=None):
    cell = cell or S.CELL; hangf = hangf or S.hang
    q = [(a+[x, y, 0], b+[x, y, 0], d, t) for (a, b, d), t in zip(cell, S.TWO)]+[(a, b, None, None) for a, b in core(x, y)]
    for a, b, d, t in sorted(q, key=lambda s: -(s[0][0]+s[1][0])):
        if d is None: C.seg(a, b, .0030, CORE); continue
        m = (a+b)/2; back = m[0] > x+.012 and m[2] < 1.97
        if S.low(a, b): C.seg(a, b, S.WRAP, mix(WRAPC[1 if d else 0], (255, 255, 255), .35 if back else 0)); continue
        for p, q in (S.pair(a, b, .0052, t) if t else [(a, b)]): C.seg(p, q, .0042 if not d or t else .0034, TWOC if t else tone(m[2], d, back))
    for a, b in sorted(cushion(x, y), key=lambda s: -(s[0][0]+s[1][0])): C.seg(a, b, S.CUSH, SOFT, .82 if a[0]+b[0] > 2*x else 1.0)
    for a, b in hangf(x, y): C.seg(a, b, .006, "#b9c0ca")
def car(w, h, busy=True):
    C.W, C.H, C.F, C.CX, C.CY, C.CZ = w, h, w*.60, 4.60, 1.07, 1.52; C.P = P; C.im = Image.new("RGB", (w*C.SS, h*C.SS), "#f3f5f7"); C.dr = ImageDraw.Draw(C.im); C.room()
    rng = random.Random(8); near = C.CX+1.75; OB = [(x, lambda x=x, y=y: net(x, y)) for x, y in S.TIPS if x > C.CX+.8]+[(x, lambda x=x, y=y: net(x, y, S.door_cell(y), S.door_hang)) for x, y in S.DOOR if x > C.CX+.8]
    for a, b in C.SEATS:
        for e in (a, b):
            if near < e < C.LEN-.1: OB += [(e, lambda e=e, y=y: C.seg((e, y, .43), (e, y, 2.1), .017, "#aab3bf")) for y in (.47, C.WID-.47)]
    for a, b in C.SEATS[1:]:
        for x in np.arange(a+.25, b-.1, .46):
            for sd in (0, C.WID): c, hr = rng.choice(COL), rng.choice(HAIR); OB.append((x, lambda x=x, sd=sd, c=c, hr=hr: C.seated(x, sd, c, hr)))
    def stand(x, y, ht, tip, side, c, hr, bag, lh):
        a = (x, y, ht, c, rng.choice(["#39424f", "#2e3540", "#4a4f5a"]), hr, y+side, 0, bag, lh); OB.append((x, lambda: C.person(*a))); s = ht/1.7; sh = 1.40*s; w = .19*s
        k = min(range(4), key=lambda i: abs(RING[i]-.97*ht)); z, r = S.LO[k]; p = (tip[0]-r*.6, tip[1]-side*r*.8, z); e = ((x+p[0])/2, y+side*max(w*.9, abs(p[1]-y)*.62), (sh+z)/2-.08)
        def arm(): C.seg((x, y+side*w*.9, sh-.04), e, .05*s, c, 1.06); C.seg(e, p, .038*s, "#eec3a4"); C.disc(*p, .043*s, "#eec3a4")
        OB.append((min(x, p[0])-.07, arm))
    hs = [p for p in S.TIPS if p[0] > near]; fr = lambda y, n: sorted([p for p in hs if p[1] == y])[n]; R0, R1, R2 = S.ROWS
    for t, x, y, ht, sd, p in ((fr(R1, 1), 7.15, R1+.53, 1.76, -1, ("#3f5f8a", "#1f1c1b", True, False)), (fr(R1, 0), 7.02, R1-.18, 1.55, 1, ("#5f86a8", "#3a2c26", False, True)), (fr(R2, 1), 7.5, R2+.41, 1.66, -1, ("#8f8fb0", "#4a3a32", False, True)), (fr(R0, 0), 6.95, R0-.33, 1.70, 1, ("#7c8f6b", "#3a2c26", False, False)), ((7.3, S.DOOR_Y), 7.42, S.DOOR_Y+.34, 1.62, -1, ("#8d96a3", "#25211f", True, False)), ((7.3, C.WID-S.DOOR_Y), 7.38, C.WID-S.DOOR_Y-.36, 1.72, 1, ("#6f7f8f", "#1f1c1b", False, True))): stand(x, y, ht, t, sd, *p)
    for i, t in enumerate(sorted(hs)):
        if t[0] < 7.75: continue
        for dy in ((-.33, .33) if t[1] == S.ROWS[1] else ((-.34,) if t[1] < 1 else (.34,))):
            if rng.random() < .62: stand(t[0]+rng.uniform(.02, .16), t[1]+dy, rng.uniform(1.52, 1.80), t, 1 if dy < 0 else -1, rng.choice(COL), rng.choice(HAIR), rng.random() < .4, rng.random() < .45)
    for _, fn in sorted(OB, key=lambda o: -o[0]): fn()
    return C.im.resize((w, h), Image.LANCZOS)

def flat(w, h):                                         # 平らに広げた模様
    im = Image.new("RGB", (w*2, h*2), "#f7f8fa"); d = ImageDraw.Draw(im); n = 8; uv, el = g.mesh("海綿", n, n); s = w*2/5.2
    for i, j in el:
        (a, b), (c, e) = uv[i], uv[j]; dv = (c-a+n/2) % n-n/2; dg = abs(dv) > 1e-6 and abs(e-b) > 1e-6
        for k in (-n, 0, n): d.line([((a+k-1.4)*s, (b-1.4)*s), ((a+k+dv-1.4)*s, (e-1.4)*s)], fill=(244, 166, 88) if dg else DEEP, width=11 if dg else 15)
    return im.resize((w, h), Image.LANCZOS)
def close(w, h, hand=True):                                        # 1か所の近く＋手
    W0 = (G.W, G.H, G.w, G.h, G.SC, G.CAM, G.TGT, G.fw, G.rt, G.up); G.W, G.H = w, h; G.w, G.h = w*G.SS, h*G.SS; G.CAM = np.array([1.02, .30, -.40]); G.TGT = np.array([0, .03, -.10]); v = G.TGT-G.CAM; G.fw = v/np.linalg.norm(v); G.rt = np.cross(G.fw, [0, 0, 1.]); G.rt /= np.linalg.norm(G.rt); G.up = np.cross(G.rt, G.fw); G.SC = G.h/2*2.5
    caps = []
    for x, y in ((0, 0), (0-S.A, 0), (-S.A/2, S.DY), (-S.A/2, -S.DY), (S.A/2, S.DY), (S.A/2, -S.DY)):
        for (a, b, d), t in zip(S.CELL, S.TWO):
            m = (a+b)/2
            if S.low(a, b): caps.append((a+[x, y, -1.8], b+[x, y, -1.8], S.WRAP, np.array(WRAPC[1 if d else 0])/255, .25)); continue
            for p, q in (S.pair(a, b, .0034, t) if t else [(a, b)]): caps.append((p+[x, y, -1.8], q+[x, y, -1.8], .0030 if d or t else .0036, np.array(TWOC if t else tone(m[2], d, False))/255, .35))
    for x, y in ((0, 0), (0-S.A, 0), (-S.A/2, S.DY), (-S.A/2, -S.DY), (S.A/2, S.DY), (S.A/2, -S.DY)): caps += [(a-[0, 0, 1.8], b-[0, 0, 1.8], S.CUSH, G.rgb(SOFT), .1) for a, b in cushion(x, y)]+[(a-[0, 0, 1.8], b-[0, 0, 1.8], .0016, G.rgb(CORE), .35) for a, b in core(x, y)]
    return G.draw(caps+(G.hand(S.LO[1][1], S.LO[1][0]-1.8, math.radians(60), .0150) if hand else []))
def spot(w, h):                                         # close() の直後に呼ぶ。横の骨と斜めの骨2本が交わる、手前のつなぎ目の画面位置
    z = S.LO[2][0]; c = [p-[0, 0, 1.8] for a, b, dg in S.CELL if dg for p in (a, b) if abs(p[2]-z) < 1e-6]; return tuple(v/G.SS for v in G.scr(min(c, key=lambda p: np.linalg.norm(p-G.CAM)))[:2])
def side(w, h):                                         # 横から見た断面（真ん中の列）
    im = Image.new("RGB", (w*2, h*2), "#f7f8fa"); d = ImageDraw.Draw(im); s = 2*h/2.42; X0 = 9.0; px = lambda x, z: ((x-X0)*s, 2*h-(z+.04)*s)
    d.rectangle([0, px(0, 0)[1], w*2, h*2], fill="#c9ced6"); d.rectangle([0, 0, w*2, px(0, S.ZC)[1]], fill="#b9c0ca")
    def man(x, ht, c, tip, k):
        q = ht/1.7; L = lambda a, b, r, cc: (d.line([px(*a), px(*b)], fill=cc, width=int(2*r*s)), [d.ellipse([px(*p)[0]-r*s, px(*p)[1]-r*s, px(*p)[0]+r*s, px(*p)[1]+r*s], fill=cc) for p in (a, b)])
        L((x, .85*q), (x, .06), .07*q, "#4a4f5a"); L((x, 1.33*q), (x, .9*q), .11*q, c); L((x, 1.40*q), (x, 1.5*q), .045*q, "#e6b998"); e = px(x, ht-.115*q); r = .11*q*s; d.ellipse([e[0]-r*.92, e[1]-r, e[0]+r*.92, e[1]+r], fill="#3a2c26")
        z, r = S.LO[k]; p = (tip-math.copysign(r, tip-x), z); m = ((x+p[0])/2+.02, 1.27*q); return lambda: (L((x, 1.34*q), m, .045*q, c), L(m, p, .035*q, "#eec3a4"), L(p, p, .042*q, "#eec3a4"))
    T = [x for x, y in S.TIPS if y == S.ROWS[1] and X0-.6 < x < X0+3]; arms = [man(T[3]-.27, 1.55, "#5f86a8", T[3], 0), man(T[4]+.27, 1.75, "#3f5f8a", T[4], 2)]
    for t in T:
        for a, b, dg in sorted(S.CELL, key=lambda q: q[0][1]+q[1][1]):
            m = (a+b)/2; lw = S.low(a, b); d.line([px(t+a[0], a[2]), px(t+b[0], b[2])], fill=mix(WRAPC[1 if dg else 0], (255, 255, 255), .4 if m[1] < -.012 else 0) if lw else tone(m[2], dg, m[1] < -.012), width=int(2*S.WRAP*s) if lw else 5 if dg else 6)
        z, q = S.LO[0]; d.line([px(t-q, z), px(t+q, z)], fill=SOFT, width=int(2*S.CUSH*s)); [d.ellipse([px(t+e*q, z)[0]-S.CUSH*s, px(t, z)[1]-S.CUSH*s, px(t+e*q, z)[0]+S.CUSH*s, px(t, z)[1]+S.CUSH*s], fill=SOFT) for e in (-1, 1)]
        for a, b in S.hang(t, 0): d.line([px(a[0], a[2]), px(b[0], b[2])], fill="#9aa4b1", width=6)
        d.line([px(t, S.LO[0][0]), px(t, S.ZC)], fill=CORE, width=5)
    for fn in arms: fn()
    for z, t in ((2.10, "210cm"), (1.55, "155cm")): y = px(0, z)[1]; [d.line([(u, y), (u+16, y)], fill="#475467", width=3) for u in range(0, w*2, 30)]; d.rectangle([10, y+12, 190, y+72], fill="#f7f8fa"); d.text((18, y+10), t, font=f(54, True), fill=SUB)
    return im.resize((w, h), Image.LANCZOS)

def parts(w, h):                                        # 傘から骨だけを外して網にする（布は燃えるので使わない）
    im = Image.new("RGB", (w, h), "#f7f8fa"); d = ImageDraw.Draw(im); a = UM.umbrella((31, 122, 140), "#155260"); b = G.draw(UM.shaft(True)+UM.ribs(G.rgb("#e8792a"))); iw = w//2-6
    for i, (p, t, u, c) in enumerate(((a, "傘", "骨だけ外す", SUB), (b, "骨", "天井の網に", "#c2571a"))):
        p = p.crop((0, 20, p.width, 620)); q = p.resize((iw, int(p.height*iw/p.width)), Image.LANCZOS); x = i*(iw+12); im.paste(q, (x, 40)); y = 40+q.height+40; cx = x+iw//2
        d.text((cx, y), t, font=f(64, True), fill=c, anchor="ma"); d.polygon([(cx-24, y+100), (cx+24, y+100), (cx, y+134)], fill=c); d.text((cx, y+156), u, font=f(36, True), fill=INK, anchor="ma")
    return im

if __name__ == "__main__":
    M, TW, HH = 40, 2780, 1500; pw = (TW-2*M-90)//4; ph = 700; y1 = 150; y2 = y1+HH+110
    im = Image.new("RGB", (TW, y2+ph+190), "white"); d = ImageDraw.Draw(im); d.text((M, 30), "天井の網目が、そのまま持ち手になる", font=f(72, True), fill=INK); im.paste(car(TW-2*M, HH), (M, y1))
    for i, (t, s, p) in enumerate((("1  忘れ物の傘の骨を使う", "電車で忘れられ、持ち主に戻らない傘", parts(pw, ph)), ("2  深海の海綿をもとにした網目", "たて・横・斜めの線の模様", flat(pw, ph)), ("3  手の高さまで下ろす", "118か所（ドアの前に8）。下の端155cm", side(pw, ph)), ("4  下りてきた先をつかむ", "下の部分は燃えにくいゴムで包む", close(pw, ph)))):
        x = M+i*(pw+30); d.text((x, y2-62), t, font=f(42, True), fill=INK); im.paste(p.resize((pw, ph)), (x, y2)); d.text((x, y2+ph+14), s, font=f(34), fill=SUB)
    d.text((M, y2+ph+84), "イメージ図。網目の形と位置は、固さの計算に使ったものと同じ。天井側の濃い色の骨は2本束ねてある。人の数と並びは見やすく変えている。ドアの前（壁から30cm）にも1か所ずつ下ろす。", font=f(28), fill=SUB); d.text((M, y2+ph+124), "手と顔が届く下の部分（180cmまで）と先の輪は、燃えにくいゴムで包む（太さ1cm）。真ん中の灰色の線は先と天井をつなぐ鋼のワイヤーの芯で、体重を受ける。", font=f(28), fill=SUB); im.save("fig_net.png"); print(im.size)
