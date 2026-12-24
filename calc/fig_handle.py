"""持ち手の立体画像（海綿の筒／折り紙の筒：伸ばす・途中・畳む）。丸い棒を1本ずつ光線で描く。出力 fig_handle.png"""
import math, numpy as np, diag_lattice as g, diag_kresling as K
from PIL import Image, ImageDraw, ImageFont
W, H, SS = 520, 820, 2; w, h = W*SS, H*SS
CAM, TGT, FOC = np.array([1.25, .50, .06]), np.array([0, .035, -.255]), 2.05
fw = (TGT-CAM)/np.linalg.norm(TGT-CAM); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); SC = h/2*FOC*1.72
LIGHT = np.array([.55, .75, .9]); LIGHT /= np.linalg.norm(LIGHT); rgb = lambda c: np.array([int(c[i:i+2], 16) for i in (1, 3, 5)])/255
SKIN, SLEEVE, STEEL = rgb("#e9b792"), rgb("#4b6a8f"), rgb("#9aa4b1")


def scr(p): d = p-CAM; z = d@fw; return w/2+SC*(d@rt)/z, h/2-SC*(d@up)/z, z
def draw(caps):
    img = np.ones((h, w, 3))*np.linspace(.985, .93, h)[:, None, None]; zb = np.full((h, w), 9.)
    for a, b, r, c, gl in caps:
        (x0, y0, z0), (x1, y1, z1) = scr(a), scr(b); m = SC*r/min(z0, z1)*1.15+2
        X0, X1, Y0, Y1 = max(0, int(min(x0, x1)-m)), min(w, int(max(x0, x1)+m)+1), max(0, int(min(y0, y1)-m)), min(h, int(max(y0, y1)+m)+1)
        if X0 >= X1 or Y0 >= Y1: continue
        px, py = np.meshgrid(np.arange(X0, X1)+.5, np.arange(Y0, Y1)+.5); D = fw+((px-w/2)/SC)[..., None]*rt-((py-h/2)/SC)[..., None]*up; D /= np.linalg.norm(D, axis=-1, keepdims=True)
        ba, oa = b-a, CAM-a; bb, bo = ba@ba, ba@oa; bd, ro = D@ba, D@oa
        A = bb-bd**2; B = bb*ro-bo*bd; C = bb*(oa@oa)-bo*bo-r*r*bb; q = B*B-A*C; t = np.full(px.shape, 9.); ok = (q >= 0) & (A > 1e-12)
        tt = np.where(ok, (-B-np.sqrt(np.maximum(q, 0)))/np.maximum(A, 1e-12), 9.); yy = bo+tt*bd; body = ok & (yy > 0) & (yy < bb); t[body] = tt[body]
        for e in (a, b):
            oc = CAM-e; B2 = D@oc; q2 = B2*B2-(oc@oc-r*r); s = np.where(q2 >= 0, -B2-np.sqrt(np.maximum(q2, 0)), 9.); t = np.minimum(t, np.where(q2 >= 0, s, 9.)) if True else t
        hit = t < zb[Y0:Y1, X0:X1]
        if not hit.any(): continue
        P = CAM+t[..., None]*D; s = np.clip(((P-a)@ba)/max(bb, 1e-12), 0, 1); N = (P-a-s[..., None]*ba)/r
        dif = np.clip(N@LIGHT, 0, 1); rim = np.clip(-(N*D).sum(-1), 0, 1); R = D-2*(N*D).sum(-1, keepdims=True)*N; sp = np.clip(R@LIGHT, 0, 1)**30*gl
        col = c*(.42+.30*rim+.42*dif)[..., None]+sp[..., None]; f = np.clip((t-1.22)/.75, 0, .5)[..., None]; col = col*(1-f)+.95*f
        img[Y0:Y1, X0:X1][hit] = np.clip(col, 0, 1)[hit]; zb[Y0:Y1, X0:X1][hit] = t[hit]
    return Image.fromarray((img*255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def pipe(): return [(np.array([0, -.6, .016]), np.array([0, .6, .016]), .016, STEEL, .5), (np.array([0, 0, .016]), np.array([0, 0, .3]), .010, STEEL, .5), (np.array([0, -.052, -.004]), np.array([0, .052, -.004]), .008, STEEL, .4)]
def hand(x, z, th, pitch=.0165):
    """輪を上からつかむ手。x：輪までの半径、th：筒の周りの向き。"""
    c, s = math.cos(th), math.sin(th); T = lambda a, b, q: np.array([c*a-s*b, s*a+c*b, q]); out = []
    for k, L in zip((-1.5, -.5, .5, 1.5), (.94, 1.04, 1, .86)):
        y = k*pitch; p = [T(x+.034, y*1.08, z-.004), T(x+.012, y, z+.023*L), T(x-.017, y, z+.016), T(x-.022, y, z-.010)]
        out += [(a, b, r, SKIN, .05) for a, b, r in zip(p, p[1:], (.0098, .0090, .0082))]
        out += [(p[0], T(x+.052, y*.62, z-.085), .0135, SKIN, .04)]
    out += [(T(x+.050, -.026, z-.062), T(x+.030, -.045, z-.030), .0125, SKIN, .05), (T(x+.030, -.045, z-.030), T(x+.006, -.036, z-.014), .0100, SKIN, .05)]
    return out+[(T(x+.052, 0, z-.085), T(x+.085, .004, z-.17), .0255, SKIN, .03), (T(x+.083, .004, z-.165), T(x+.275, .035, z-.78), .040, SLEEVE, .0)]


def sponge(n=4, m=6, R=.05, r=.00245):
    uv, el = g.mesh("海綿", n, m); P = lambda u, v: np.array([R*math.cos(2*math.pi*u/n+TH), R*math.sin(2*math.pi*u/n+TH), -g.L*v/m]); TH = math.radians(22)-math.pi/4; out = []
    for i, j in el:
        (a, b), (c, d) = uv[i], uv[j]; dv = (c-a+n/2) % n-n/2; dg = abs(dv) > 1e-6 and abs(d-b) > 1e-6; s = np.linspace(0, 1, 7 if abs(dv) > 1e-6 else 2)
        q = [P(a+dv*t, b+(d-b)*t) for t in s]; out += [(p, z, r, rgb("#2f86e6") if dg else rgb("#1c4f8c"), .35) for p, z in zip(q, q[1:])]
    k = 3                   # 上のマスが「開いた八角の穴」になる輪
    return out+pipe()+hand(R, -g.L*k/m, math.radians(112))
def origami(mode, n=5, R=.05, m=6, r=.00275):
    t1 = math.radians(10); hh, t2 = K.size(n, R, t1); X, el, kind, _ = K.build(n, R, t1, m)
    if mode != "伸":
        t = t2 if mode == "畳" else math.radians(62); dz = .011 if mode == "畳" else .038; a, X = 0., []
        for k in range(m+1): X += [[R*math.cos(a+2*math.pi*i/n), R*math.sin(a+2*math.pi*i/n), -dz*k] for i in range(n)]; a += t if k % 2 == 0 else -t
        X = np.array(X)
    an = math.radians(22)-math.radians(36) if mode == "伸" else math.radians(22-36); c, s = math.cos(an), math.sin(an); X = X@np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); X[:, 2] -= .014
    C = {"輪": rgb("#8a3f1c"), "山": rgb("#ef8a3c"), "谷": rgb("#f6b26b")}; out = [(X[i], X[j], r, C[k], .35) for (i, j), k in zip(el, kind)]+pipe()
    return out+(hand(R*math.cos(math.pi/n), X[4*n, 2], math.radians(94), .0148) if mode == "伸" else [])


if __name__ == "__main__":
    P = [("海綿の持ち手", "輪が縦に並んだ形。\nどの段でもつかめる", sponge()), ("折り紙の持ち手（伸ばした時）", "長さ45cm。三角の網目で\n形が崩れにくい", origami("伸")), ("畳んでいる途中", "ひねりながら縮む。\n段ごとに逆に回る", origami("途中")), ("畳んだ時", "天井ぎわに収まる。\n下の端は床から約180cm", origami("畳"))]
    top, bot = 130, 120; im = Image.new("RGB", (W*4+30*5, H+top+bot), "white"); d = ImageDraw.Draw(im); f = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/"+("YuGothB.ttc" if b else "YuGothM.ttc"), s)
    d.text((30, 22), "つり革の代わりに、天井のパイプに付ける持ち手（太さ10cm）", font=f(40, True), fill="#1f2328")
    for i, (t, s, c) in enumerate(P):
        x = 30+i*(W+30); im.paste(draw(c), (x, top)); d.text((x, top-42), t, font=f(29, True), fill="#1f2328"); d.multiline_text((x, top+H+12), s, font=f(27), fill="#475467", spacing=8)
    im.save("fig_handle.png"); print(im.size)
