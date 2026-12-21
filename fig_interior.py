"""海綿の網目の持ち手を付けた車内の絵（透視図）。寸法と位置は車両モデルと同じ。出力 fig_interior.png"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import diag_lattice as g

W, H, SS = 1800, 1120, 2
CX, CY, CZ, F = 5.35, 1.74, 1.42, 1080                 # カメラの位置（m）と焦点（px）
WID, LEN, CEIL, PIPE, LOW, R = 2.8, 19.5, 2.28, 1.905, 1.45, .05
DOORS, SEATS = (2.4, 7.3, 12.2, 17.1), ((3.24, 6.46), (8.14, 11.36), (13.04, 16.26), (18.12, 19.5))
im = Image.new("RGB", (W*SS, H*SS), "#f3f5f7"); dr = ImageDraw.Draw(im)
FOG = np.array([240, 243, 246])


def col(c, x, k=1.0):
    c = np.array([int(c[i:i+2], 16) for i in (1, 3, 5)]) if isinstance(c, str) else np.array(c)
    t = min(.62, max(0, (x-CX-1.5)/17)); return tuple(int(v) for v in np.clip(c*k, 0, 255)*(1-t)+FOG*t)
def P(x, y, z):
    d = max(x-CX, .12); return (SS*(W/2+F*(y-CY)/d), SS*(H*.50-F*(z-CZ)/d))
def poly(pts, c, k=1.0):
    dr.polygon([P(*p) for p in pts], fill=col(c, sum(p[0] for p in pts)/len(pts), k))
def seg(a, b, r, c, k=1.0):
    x = (a[0]+b[0])/2
    if min(a[0], b[0]) < CX+.2: return
    p, q = P(*a), P(*b); w = max(1.2, 2*r*F*SS/(x-CX)); f = col(c, x, k); dr.line([p, q], fill=f, width=round(w))
    if w > 3:
        for s in (p, q): dr.ellipse([s[0]-w/2, s[1]-w/2, s[0]+w/2, s[1]+w/2], fill=f)
def disc(x, y, z, r, c, sy=1.0):
    p = P(x, y, z); w = r*F*SS/(x-CX); dr.ellipse([p[0]-w*sy, p[1]-w, p[0]+w*sy, p[1]+w], fill=col(c, x))


def room():
    xs = list(np.arange(CX+.2, LEN, .5))+[LEN]
    for a, b in list(zip(xs, xs[1:]))[::-1]:
        poly([(a, 0, 0), (b, 0, 0), (b, WID, 0), (a, WID, 0)], "#c9ced6"); poly([(a, .95, 0), (b, .95, 0), (b, 1.85, 0), (a, 1.85, 0)], "#d8dce2")
        poly([(a, 0, CEIL), (b, 0, CEIL), (b, WID, CEIL), (a, WID, CEIL)], "#fafbfc")
        for y0, y1 in ((.55, .72), (2.08, 2.25)): poly([(a, y0, CEIL-.002), (b, y0, CEIL-.002), (b, y1, CEIL-.002), (a, y1, CEIL-.002)], "#fffbe8")
        for y in (0, WID): poly([(a, y, 0), (b, y, 0), (b, y, CEIL), (a, y, CEIL)], "#e9ecf0")
    poly([(LEN, 0, 0), (LEN, WID, 0), (LEN, WID, CEIL), (LEN, 0, CEIL)], "#dfe3e9"); poly([(LEN, .95, 0), (LEN, 1.85, 0), (LEN, 1.85, 1.95), (LEN, .95, 1.95)], "#c3cad4")
    poly([(LEN, 1.1, .9), (LEN, 1.7, .9), (LEN, 1.7, 1.8), (LEN, 1.1, 1.8)], "#9fb6cc")
    lo = CX+.2
    for y in (0, WID):
        for a, b in SEATS[::-1]:
            a = max(a, lo); w = np.linspace(a+.06 if a > lo else a, b-.06, 3)
            for p, q in list(zip(w, w[1:]))[::-1]: poly([(p+.04 if p > lo else p, y, .95), (q-.04, y, .95), (q-.04, y, 1.72), (p+.04 if p > lo else p, y, 1.72)], "#a9c8e2")
        for c in DOORS[::-1]:
            if c+.65 < lo: continue
            for p, q in ((c, c+.65), (c-.65, c)):
                p, q = max(p, lo), max(q, lo)
                if q-p < .05: continue
                poly([(p, y, .02), (q, y, .02), (q, y, 1.87), (p, y, 1.87)], "#b9c0ca"); poly([(p+.1, y, .85), (q-.1, y, .85), (q-.1, y, 1.7), (p+.1, y, 1.7)], "#a9c8e2")
            poly([(max(c-.65, lo), y, 1.9), (c+.65, y, 1.9), (c+.65, y, 2.08), (max(c-.65, lo), y, 2.08)], "#3b4656")
        s = 1 if y == 0 else -1
        for a, b in SEATS[::-1]:
            a = max(a, lo); f = y+s*.45
            poly([(b, y, 0), (b, f, 0), (b, f, .43), (b, y, .43)], "#3f8f7b", .8)
            poly([(a, y+s*.09, .43), (b, y+s*.09, .43), (b, y+s*.09, .92), (a, y+s*.09, .92)], "#3f9c86"); poly([(a, y, .43), (b, y, .43), (b, f, .43), (a, f, .43)], "#4fb39b")
            poly([(a, f, .3), (b, f, .3), (b, f, .43), (a, f, .43)], "#3c8d79"); poly([(a, f, 0), (b, f, 0), (b, f, .3), (a, f, .3)], "#8d96a3")
            for z in (1.78,): poly([(a, y, z), (b, y, z), (b, y+s*.3, z), (a, y+s*.3, z)], "#cfd5dd"); poly([(a, y+s*.3, z), (b, y+s*.3, z), (b, y+s*.3, z+.03), (a, y+s*.3, z+.03)], "#9aa4b1")
            for e in (b, a):
                if e > lo+.05: poly([(e, y, .43), (e, f, .43), (e, f, 1.3), (e, y, 1.3)], "#dfe4ea")


N, M = 6, round((PIPE-LOW)/(2*math.pi*R/6)); UV, EL = g.mesh("海綿", N, M)
def tube(x, y):
    S = []
    for i, j in EL:
        (a, b), (c, d) = UV[i], UV[j]; dv = (c-a+N/2) % N-N/2; u0, u1 = (2*math.pi*(u/N)+.3 for u in (a, a+dv))
        um = (u0+u1)/2; pt = lambda u, v: (x+R*math.cos(u), y+R*math.sin(u), PIPE-(PIPE-LOW)*v/M)
        S.append((math.cos(um), [pt(u0+(u1-u0)*t, b+(d-b)*t) for t in (0, .5, 1)], abs(dv) > 1e-6 and abs(d-b) > 1e-6))
    for c, q, dg in sorted(S, key=lambda s: -s[0]):
        base = "#2a78d6" if dg else "#17406f"; k = 1.0
        if c > .1: base = "#9dbfe6" if dg else "#8ea6c2"
        for a, b in zip(q, q[1:]): seg(a, b, .0035 if c <= .1 else .0028, base, k)
    for s in np.linspace(0, 2*math.pi, 17)[:-1]: seg((x+R*math.cos(s), y+R*math.sin(s), LOW), (x+R*math.cos(s+.4), y+R*math.sin(s+.4), LOW), .006, "#17406f")
    seg((x, y-.06, PIPE-.015), (x, y+.06, PIPE-.015), .012, "#5b6573")


def person(x, y, h, top, pants, hair, ty, tz, bag=False, longhair=False):
    s = h/1.7; sh = 1.40*s; hip = .85*s; w = .19*s
    for e in (-1, 1): seg((x, y+e*.085*s, hip), (x, y+e*.09*s, .07), .072*s, pants); seg((x, y+e*.09*s, .045), (x, y+e*.10*s, .04), .05*s, "#2b2f36")
    dr.polygon([P(x, *q) for q in ((y-w, sh-.03), (y-w*.72, sh+.035), (y+w*.72, sh+.035), (y+w, sh-.03), (y+w*.85, hip-.04), (y-w*.85, hip-.04))], fill=col(top, x))
    e = 1 if ty > y else -1
    seg((x, y-e*w*.92, sh-.05), (x, y-e*(w+.05), 1.08*s), .046*s, top, .93); seg((x, y-e*(w+.05), 1.08*s), (x, y-e*(w+.02), .84*s), .038*s, "#e6b998")
    if bag: poly([(x-.01, y-.13, sh-.02), (x-.01, y+.13, sh-.02), (x-.01, y+.14, sh-.42), (x-.01, y-.14, sh-.42)], "#39424f")
    seg((x, y, sh), (x, y, sh+.10*s), .05*s, "#e6b998"); disc(x, y, h-.115*s, .115*s, hair, .84)
    if longhair: poly([(x-.01, y-.095, h-.12), (x-.01, y+.095, h-.12), (x-.01, y+.105, sh-.10), (x-.01, y-.105, sh-.10)], hair)
    el = (x, y+e*(w+.10), (sh+tz)/2-.07)
    return lambda: (seg((x, y+e*w*.9, sh-.04), el, .05*s, top, 1.06), seg(el, (x, ty, tz), .038*s, "#eec3a4"), disc(x, ty, tz, .045*s, "#eec3a4"))


def seated(x, side, top, hair):
    s = 1 if side == 0 else -1; y = side+s*.22
    seg((x, y, .5), (x, y+s*.33, .5), .075, "#3a4352"); seg((x, y+s*.33, .48), (x, y+s*.33, .07), .06, "#3a4352")
    seg((x, y-s*.02, .6), (x, y-s*.05, .93), .15, top); disc(x, y-s*.03, 1.2, .115, hair, .88); disc(x, y+s*.03, 1.17, .085, "#e6b998", .8)


room(); OB = []
near = CX+1.2
side = mid = [(k+.5)*LEN/28 for k in range(28)]          # 70cmおき、3列で84本
for y, xs in ((.75, side), (2.05, side), (1.4, mid)):
    for x in xs:
        if x > near: OB.append((x, lambda x=x, y=y: tube(x, y)))
    for a in np.arange(near-.6, LEN, .3):
        OB.append((a+.16, lambda a=a, y=y: seg((a, y, PIPE), (min(a+.3, LEN), y, PIPE), .016, "#8f99a6")))
    for x in np.arange(6.9, LEN, 1.8): OB.append((x, lambda x=x, y=y: seg((x, y, PIPE), (x, y, CEIL), .014, "#a3acb8")))
for a, b in SEATS:
    for e in (a, (a+b)/2, b):
        if e > near and e < LEN-.1:
            for y in (.47, WID-.47): OB.append((e, lambda e=e, y=y: seg((e, y, .43), (e, y, PIPE+.2), .017, "#aab3bf")))
rng = random.Random(5)
for a, b in SEATS[1:]:
    for x in np.arange(a+.25, b-.1, .46):
        for sd in (0, WID):
            if rng.random() < .75:
                c, h = rng.choice(["#6f7f95", "#b0736a", "#7c8f6b", "#8a7aa8", "#c9a25e"]), rng.choice(["#2a2523", "#3d302a", "#55463d"]); OB.append((x, lambda x=x, sd=sd, c=c, h=h: seated(x, sd, c, h)))
nearest = lambda xs, x: min(xs, key=lambda q: abs(q-x))
PEOPLE = [(8.0, 1.02, 1.53, "#d9826b", "#39424f", "#3a2c26", 1.4, mid, False, True), (8.0, 1.80, 1.81, "#3f5f8a", "#2e3540", "#1f1c1b", 1.4, mid, True, False),
          (8.7, 2.42, 1.65, "#b98bb0", "#39424f", "#4a3a32", 2.05, side, False, True), (9.4, .40, 1.72, "#8b9f5e", "#4a4f5a", "#3a2c26", .75, side, False, False),
          (10.1, 1.74, 1.58, "#c8a552", "#2e3540", "#4a3a32", 1.4, mid, False, True), (10.8, 2.40, 1.75, "#59708c", "#2e3540", "#1f1c1b", 2.05, side, False, False),
          (11.5, 1.06, 1.70, "#a65d57", "#2e3540", "#25211f", 1.4, mid, True, False), (12.2, .42, 1.60, "#5d8aa8", "#3b3f49", "#1f1c1b", .75, side, False, True), (13.6, 1.74, 1.74, "#7c8f6b", "#2e3540", "#3a2c26", 1.4, mid, False, False)]
TAG = []
for x, y, h, c, pn, hr, ty, xs, bag, lh in PEOPLE:
    tx = nearest(xs, x); z = min(max(.99*h, LOW), 1.85); px = tx+.02
    def go(px=px, y=y, h=h, c=c, pn=pn, hr=hr, ty=ty, z=z, bag=bag, lh=lh): person(px, y, h, c, pn, hr, ty, z, bag, lh)()
    # 体は持ち手より奥、手だけ手前に描く
    OB.append((tx+.03, lambda px=px, a=(y, h, c, pn, hr, ty, z, bag, lh): person(px, *a)))
    OB.append((tx-.06, lambda px=px, a=(y, h, c, pn, hr, ty, z, bag, lh): person(px, *a)()))
    TAG.append((px, y, h))
for _, f in sorted(OB, key=lambda o: -o[0]): f()
im = im.resize((W, H), Image.LANCZOS); dr = ImageDraw.Draw(im)
ft = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/"+("YuGothB.ttc" if b else "YuGothM.ttc"), s)
for (x, y, h) in TAG[:3]:
    p = P(x, y, h+.07); t = f"{h*100:.0f}cm"; f = ft(21, True); w = dr.textlength(t, font=f); X, Y = p[0]/SS, p[1]/SS
    dr.rounded_rectangle([X-w/2-8, Y-29, X+w/2+8, Y], 6, fill="white", outline="#98a2b3"); dr.text((X-w/2, Y-27), t, font=f, fill="#1f2328")
T = "海綿の網目の持ち手：1本を3人まで、好きな高さで持つ"; f = ft(34, True); w = dr.textlength(T, font=f)
dr.rounded_rectangle([24, H-84, 24+w+44, H-22], 10, fill="white", outline="#d0d5dd"); dr.text((46, H-76), T, font=f, fill="#1f2328")
im.save("fig_interior.png"); print(im.size)
