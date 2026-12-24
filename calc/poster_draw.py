"""ポスターの図の部品。1目盛り＝紙の上の1mm なので、字の pt がそのまま刷り上がりの大きさになる（A3 等倍）。
網の形は net_shape.py（計算と同じ）を、横（x）か幅（y）の向きに写して描く。使う側：poster_figs.py"""
import math, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, Ellipse, Wedge
import net_shape as S
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
NAVY, BLUE, SKY, LIGHT, PALE, SUB, GRAY, LINE = "#0b1f3a", "#1d4ed8", "#0ea5e9", "#eff6ff", "#a5c8f5", "#475569", "#cbd5e1", "#94a3b8"
SKIN, HAIR, PANTS = "#edbf9d", "#2a2320", "#26334a"
TOPS = ("#5b7fa6", "#8a99ad", "#3f5673", "#b9a78c", "#6f8f8a", "#7c86a8", "#a3b4c6")
DPI, MINPT = 200, []                                     # MINPT：使った字の大きさの記録


def sheet(w, h):
    fig = plt.figure(figsize=(w/25.4, h/25.4), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off"); return fig, ax
def text(ax, x, y, s, pt, color=NAVY, bold=True, ha="center", va="center", z=30, **k):
    MINPT.append((pt, s)); return ax.text(x, y, s, fontsize=pt, color=color, fontweight="bold" if bold else "normal", ha=ha, va=va, zorder=z, **k)
def save(fig, name):
    fig.canvas.draw(); r = fig.canvas.get_renderer(); W, H = fig.bbox.width, fig.bbox.height; bad = []
    bbs = [(t.get_text(), t.get_window_extent(r)) for a in fig.axes for t in a.texts if t.get_text()]
    for s, b in bbs:
        if b.x0 < 0 or b.y0 < 0 or b.x1 > W or b.y1 > H: bad.append(f"はみ出し：{s!r}")
    for i, (s, b) in enumerate(bbs):
        for s2, b2 in bbs[i+1:]:
            if min(b.x1, b2.x1)-max(b.x0, b2.x0) > 2 and min(b.y1, b2.y1)-max(b.y0, b2.y0) > 2: bad.append(f"重なり：{s!r} と {s2!r}")
    fig.savefig(name, facecolor="white"); plt.close(fig); print(name, f"一番小さい字 {min([p for p, _ in MINPT] or [0]):.0f}pt", *bad, sep="\n  " if bad else " "); MINPT.clear()


class View:
    """実物の m を紙の mm に直す（k：1m が何mmか）"""
    def __init__(s, x0, y0, k): s.x0, s.y0, s.k = x0, y0, k
    def __call__(s, x, z): return s.x0+s.k*x, s.y0+s.k*z
    def pts(s, P): return [s(*p) for p in P]


def net(ax, v, pos, axis=0, lift=0., faint=False, z=4, lw=1.0, hang=True):
    """網の先を1か所ずつ、横から見た形で描く。pos：先の位置（m）、axis：0＝車両の長さの向き、1＝幅の向き"""
    lo, hi = [], []
    for p in pos:
        for a, b, _ in S.CELL: (lo if S.low(a, b) else hi).append(v.pts([(p+a[axis], a[2]+lift), (p+b[axis], b[2]+lift)]))
    ax.add_collection(LineCollection(hi, colors=PALE, linewidths=.8*lw, zorder=z, alpha=.45 if faint else 1))
    ax.add_collection(LineCollection(lo, colors=PALE if faint else BLUE, linewidths=1.9*lw, zorder=z+1, capstyle="round"))
    r, z0 = S.LO[0][1], S.LO[0][0]+lift
    for p in pos:
        a, b = v(p-r, z0), v(p+r, z0); ax.plot([a[0], b[0]], [a[1], b[1]], color=PALE if faint else SKY, lw=6*lw, solid_capstyle="round", zorder=z+2)
        if hang and S.ZT+lift < S.ZC-.01:
            for a, b in S.hang(p, p): q = v.pts([(a[axis], a[2]+lift), (b[axis], b[2])]); ax.plot(*zip(*q), color=LINE, lw=1.1*lw, zorder=z-1)


def grip(tip, ht, x, lift=0.):
    """身長 ht の人がつかむ輪（身長の97%に一番近い、90〜105%の範囲だけ）。届かなければ None"""
    c = [(abs(q+lift-.97*ht), q+lift, r) for q, r in S.LO if .90*ht <= q+lift <= 1.05*ht]
    if not c: return None
    _, q, r = min(c); return tip+math.copysign(r*.8, x-tip), q


def person(ax, v, x, ht, top, hand=None, look="前", hair=HAIR, z=10, lean=0., pants=PANTS, skin=SKIN, walk=False):
    """立つ人。look：前・後・左・右（顔の向き）、hand：つかむ点（m）、lean：上体の傾き（m）"""
    s = ht/1.7; k = v.k; P = lambda dx, q: v(x+dx*s+lean*max(0, q-.85)/.6, q*s); side = look in "左右"; w = .125 if side else .175
    def limb(pts, r, c, zz): ax.plot(*zip(*pts), color=c, lw=2*r*s*k*72/25.4, solid_capstyle="round", solid_joinstyle="round", zorder=zz)
    st = .10 if walk else 0
    for e in (-1, 1): limb([P(e*(.04 if side else .078), .84), P(e*((.04 if side else .078)+st), .05)], .062, pants, z)
    for e in (-1, 1): d = {"左": -1, "右": 1}.get(look, 0); limb([P(e*((.04 if side else .078)+st), .03), P(e*((.04 if side else .078)+st)+d*.07+.001, .03)], .035, "#141c2b", z)
    ax.add_patch(Polygon([P(-w, 1.36), P(-w*.72, 1.43), P(w*.72, 1.43), P(w, 1.36), P(w*.86, .82), P(-w*.86, .82)], closed=True, fc=top, ec=top, lw=.05*s*k*72/25.4, joinstyle="round", zorder=z+1))
    limb([P(0, 1.42), P(0, 1.50)], .042, skin, z+1)
    c = P(0, 1.585); R = .108*s*k
    if look == "後": ax.add_patch(Ellipse(c, 2*R*.94, 2*R*1.06, color=hair, zorder=z+3))
    else:
        ax.add_patch(Ellipse(c, 2*R*.90, 2*R*1.04, color=skin, zorder=z+2)); d = {"左": -1, "右": 1}.get(look, 0)
        if d == 0: ax.add_patch(Wedge((c[0], c[1]+R*.10), R*.98, 8, 172, color=hair, zorder=z+3))
        else:
            ax.add_patch(Wedge((c[0], c[1]+R*.04), R*1.0, *((25, 235) if d > 0 else (-55, 155)), color=hair, zorder=z+3)); ax.add_patch(Circle((c[0]+d*R*.90, c[1]-R*.12), R*.13, color=skin, zorder=z+2))
    def arm(e, h):
        sh = P(e*w*.86, 1.36)
        if h is None: limb([sh, P(e*(w+.035), 1.10)], .046, top, z+4); limb([P(e*(w+.035), 1.10), P(e*(w+.02), .86)], .034, skin, z+4); return
        hx, hy = v(*h); d = np.array([hx-sh[0], hy-sh[1]]); L = np.linalg.norm(d); a = .27*s*k; m = min(max(a*a-(L/2)**2, 0)**.5, .10*k); n = np.array([d[1], -d[0]])/max(L, 1e-6)*(1 if e > 0 else -1); el = np.array(sh)+d/2+n*max(m, .03*k)
        limb([sh, tuple(el)], .046, top, z+4); limb([tuple(el), (hx, hy)], .034, skin, z+4); ax.add_patch(Circle((hx, hy), .043*s*k, color=skin, zorder=z+5))
    if hand is None: arm(-1, None); arm(1, None)
    else: e = 1 if hand[0] > x else -1; arm(-e, None); arm(e, hand)


def seated(ax, v, x, top, hair=HAIR, z=3, pants=PANTS):
    """長いすに座る人を正面から"""
    P = lambda dx, q: v(x+dx, q); k = v.k; limb = lambda p, r, c, zz: ax.plot(*zip(*p), color=c, lw=2*r*k*72/25.4, solid_capstyle="round", zorder=zz)
    ax.add_patch(Polygon([P(-.17, .98), P(-.12, 1.04), P(.12, 1.04), P(.17, .98), P(.16, .50), P(-.16, .50)], closed=True, fc=top, ec=top, lw=.05*k*72/25.4, joinstyle="round", zorder=z))
    for e in (-1, 1): limb([P(e*.085, .50), P(e*.085, .06)], .07, pants, z+1); limb([P(e*.17, .95), P(e*.18, .62)], .045, top, z+1)
    c = P(0, 1.19); R = .108*k; limb([P(0, 1.03), P(0, 1.10)], .042, SKIN, z); ax.add_patch(Ellipse(c, 2*R*.9, 2*R*1.04, color=SKIN, zorder=z+1)); ax.add_patch(Wedge((c[0], c[1]+R*.1), R*.98, 8, 172, color=hair, zorder=z+2))
