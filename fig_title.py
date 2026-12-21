"""ポスターの題の部分（試作 2026-12-21）。D のマーク＝海綿（カイロウドウケツ）の網の模様：四角の格子＋1つおきの升に斜め2本。"""
import numpy as np, matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
INK, RUST, NEW, SUB = "#0b1f3a", "#1d4ed8", "#38bdf8", "#475569"   # 青基調（2026-12-21 チーム）。RUST は名前だけ残した＝マークの青
def dpath(x0, y0, h, w):                       # D の外形：左は縦線、右は半円とつなぐ
    r = h/2; t = np.linspace(-np.pi/2, np.pi/2, 80); sx = x0+w-r
    pts = [(x0, y0), (sx, y0)] + [(sx+r*np.cos(a), y0+r+r*np.sin(a)) for a in t] + [(x0, y0+h)]
    return np.array(pts)
def dring(x0, y0, h, w, th):
    o = dpath(x0, y0, h, w); i = dpath(x0+th, y0+th, h-2*th, w-2*th)[::-1]
    v = np.vstack([o, o[:1], i, i[:1]]); c = [Path.MOVETO]+[Path.LINETO]*(len(o)-1)+[Path.CLOSEPOLY]+[Path.MOVETO]+[Path.LINETO]*(len(i)-1)+[Path.CLOSEPOLY]
    return Path(v, c)

def sponge_diag(ax, x0, y0, s, nx, ny, color, lw, clip=None):
    """diag_lattice.lines の「海綿」と同じ斜め線：v = ±u + c、c = 偶数k ± (√2−1)（u, v はマス単位）。"""
    import math
    t = math.sqrt(2)-1
    for g in (1, -1):
        for k in range(-2*max(nx, ny)-2, 2*max(nx, ny)+4, 2):
            for c in (k+t, k-t):
                u = np.array([-1, nx+1]); v = g*u+c
                ln = ax.plot(x0+u*s, y0+v*s, color=color, lw=lw)[0]
                if clip is not None: ln.set_clip_path(clip)
fig = plt.figure(figsize=(16.5, 5.4), dpi=220); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16.5); ax.set_ylim(0, 5.4); ax.axis("off")
fig.patch.set_facecolor("white")
# D のマーク
X0, Y0, H, Wd, TH = .55, .75, 3.9, 3.3, .95
P = dring(X0, Y0, H, Wd, TH); clip = PathPatch(P, transform=ax.transData, fc="#eff6ff", ec="none"); ax.add_patch(clip)
s = .325
for k in np.arange(X0-1, X0+Wd+1, s):
    for ln in (ax.plot([k, k], [Y0-1, Y0+H+1], color=RUST, lw=1.6), ax.plot([X0-1, X0+Wd+1], [k-X0+Y0, k-X0+Y0], color=RUST, lw=1.6)):
        ln[0].set_clip_path(clip)
sponge_diag(ax, X0, Y0, s, int(Wd/s)+2, int(H/s)+2, RUST, 1.0, clip=clip)
ax.add_patch(PathPatch(P, fc="none", ec=RUST, lw=3.2))
# 題・副題・英語の一言
L = 4.55
ax.text(L, 3.55, "踏ん張らなくていい満員電車", fontsize=60, fontweight="bold", color=INK, va="center")
ax.plot([L, L+11.4], [2.55, 2.55], color=NEW, lw=3)
ax.text(L, 1.95, "深海の海綿に学んだ、天井の網の持ち手", fontsize=31, color=INK, va="center")
x = L; fig.canvas.draw(); r = fig.canvas.get_renderer()
for w in ("Deep-sea", "Design", "for", "Daily", "trains", "―", "Team D"):
    big = w[0] == "D" or w == "D"
    t = ax.text(x, 1.05, w, fontsize=22, color=RUST if big or w in ("―", "Team D") else SUB, va="center", fontweight="bold" if big or w in ("―", "Team D") else "normal")
    bb = t.get_window_extent(r).transformed(ax.transData.inverted()); x = bb.x1 + (.55 if w == "trains" else .22)
fig.savefig("fig_title.png", facecolor="white"); print("ok")
