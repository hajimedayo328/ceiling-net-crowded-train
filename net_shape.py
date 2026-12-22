"""天井の網目（海綿をもとに並べ替えた模様を1枚の面にして、110か所だけ手の高さまで下ろす形）の節点と線。
両側の列 37か所×2、真ん中 36か所（両側の列と半分ずらす）。絵（fig_net.py）と固さの計算（diag_net.py）で同じ形を使う。"""
import json, math, os, numpy as np, diag_lattice as g
from pathlib import Path
R90 = os.environ.get("NET_ROWS") != "75"                 # 2026-12-18 チーム決定：座席に近い列を壁から90cmへ（diag_rowshift.py・diag_row90.py）。NET_ROWS=75 で前の形（0.75・1.4・2.05m、列の間0.65m）
LEN, NX, ROWS = 19.5, 37, ((.9, 1.4, 1.9) if R90 else (.75, 1.4, 2.05))
A, DY, ZC, ZT = LEN/NX, (.5 if R90 else .65), 2.28, 2.10                # すき間、列の間、天井、網目の一番高い所
NLO = 4                                                 # 下の部分の周りのマス数。H61（RESULTS_pattern.md）で 6マス×4段 から 4マス×3段 に替えた（穴 3.2→5.2cm）
LO = [(1.55, .0600), (1.6333, .0665), (1.7167, .0785), (1.80, .094)]      # (高さ, 半径)。下の端は H62 で 150→155cm。2026-12-18 先の半径 5.0→6.0cm（下を10mmに巻いても穴 5.2・5.8・6.6cm、diag_wrap2.py）。前の形は先5.0cm
WRAP = .005                                             # 手と顔が届く下の部分（180cmまで）は傘の布を巻いて太さ10mm（diag_wrap.py）
low = lambda a, b: max(a[2], b[2]) <= LO[-1][0]+1e-6
CUSH = .012                                             # 先を包むクッションの輪の太さ（半径 m）
HI = [(1.80, .094), (1.96, .165)]                       # 周り12マス、最後は六角の境目
yv = (DY**2-(A/2)**2)/(2*DY)
Q = [(A/2, 0), (A/2, yv), (A/4, DY/2), (0, DY-yv)]; HEX = np.array(Q+[(-Q[2][0], Q[2][1]), (-Q[1][0], Q[1][1]), (-Q[0][0], 0), (-Q[1][0], -Q[1][1]), (-Q[2][0], -Q[2][1]), (0, -Q[3][1]), (Q[2][0], -Q[2][1]), (Q[1][0], -Q[1][1])])
TIPS = [(A*(k+.5), y) for y in (ROWS[0], ROWS[2]) for k in range(NX)]+[(A*(k+1), ROWS[1]) for k in range(NX-1)]
def ring(i, n, tab):                                    # i 段目の輪の角（n個）
    if tab is HI and i == len(HI): return np.c_[HEX, np.full(12, ZT)]
    z, r = tab[i]; t = np.arange(n)*2*math.pi/n; return np.c_[r*np.cos(t), r*np.sin(t), np.full(n, z)]
def cell():
    """1か所分：(端点, 端点, 種類) のならび。種類は 斜め／たて横"""
    out = []
    for n, tab, m in ((NLO, LO, len(LO)-1), (12, HI, len(HI))):
        uv, el = g.mesh("海綿", n, m); RG = [ring(i, n, tab) for i in range(m+1)]
        def at(u, v):
            i = min(int(v+1e-9), m-1); s = v-i; k = int(math.floor(u+1e-9)); w = u-k; p = lambda R: R[k % n]*(1-w)+R[(k+1) % n]*w; return p(RG[i])*(1-s)+p(RG[i+1])*s
        for a, b in el:
            (u0, v0), (u1, v1) = uv[a], uv[b]; du = (u1-u0+n/2) % n-n/2; out.append((at(u0, v0), at((u0+du) % n, v1), abs(du) > 1e-6 and abs(v1-v0) > 1e-6))
    return out
CELL = cell()
def doubled(a, b):                                      # 2本束ねる骨か（make_double.py が書いた net_double.json）
    m = (a+b)/2; m = np.array([abs(m[0]), abs(m[1]), m[2]])
    for (p, q), n in DBL:
        e = q-p; t = np.clip((m-p)@e/(e@e), 0, 1); w = np.abs(b-a)/np.linalg.norm(b-a)
        if np.linalg.norm(p+t*e-m) < 1.5e-3 and np.linalg.norm(np.abs(e)/np.linalg.norm(e)-w) < .02: return n
    return 0
_f = Path(__file__).with_name("net_double_fatigue_r90.json" if R90 else "net_double_brake.json")   # 2026-12-18 チーム決定：疲労対応（傷のある骨でも20年、diag_fatigue2.py）。前は net_double_brake_r90.json   # 2026-12-18 急ブレーキ対応の束ね方（diag_upper.py、[両端, 本数]）。前は net_double.json（4種類を2本）
DBL = [(tuple(np.array(v) for v in sg), n) for sg, n in json.loads(_f.read_text())] if _f.exists() else []
TWO = [doubled(a, b) for a, b, _ in CELL]                  # 0 = 1本、2・3 = 束ねる本数
def pair(a, b, h=.0034, n=2):                           # 束ねた n 本の位置（2本は上下、3本は三角）
    u = (b-a)/np.linalg.norm(b-a); e = np.array([0, 0, 1.])-u[2]*u; e /= np.linalg.norm(e); f = np.cross(u, e)
    off = [e, -e] if n == 2 else [e*np.cos(t)+f*np.sin(t) for t in (0, 2.0944, 4.1888)]; return [(a+o*h, b+o*h) for o in off]
def hang(x, y):                                         # 天井から支える短い棒（六角の角6つ）
    return [((x+p[0], y+p[1], ZT), (x+p[0], y+p[1], ZC)) for p in HEX[[1, 3, 5, 7, 9, 11]]]
if __name__ == "__main__":
    L = sum(np.linalg.norm(b-a) for a, b, _ in CELL); print("高さの点", len(TIPS), "1か所の線", len(CELL), f"長さ {L:.2f}m", f"最小 {min(np.linalg.norm(b-a) for a,b,_ in CELL)*1000:.0f}mm")
# 2026-12-20 H65（RESULTS_doortip.md、7勝0敗）：ドアの中央・壁から0.30mに先を1つずつ（片側4ドア×両側＝8か所、計118）。
# TIPS は110のまま（前の計算の再現のため）。118か所を使うときは ALL を使う。ドアの位置は car_dyn.DOORS と同じ。
DOORS, CAR_W, DOOR_Y, DOOR_LEAN = (2.4, 7.3, 12.2, 17.1), 2.8, .30, .04
DOOR = [(c, y) for c in DOORS for y in (DOOR_Y, CAR_W-DOOR_Y)]
ALL = TIPS+DOOR
def door_cell(y):                                       # ドアの先の1か所分。天井側（180cmより上）を車両の内側へ最大4cm寄せる（六角の上の端が壁から出ないように）
    s = 1 if y < CAR_W/2 else -1; sh = lambda p: p+np.array([0, s*DOOR_LEAN*max(0., p[2]-LO[-1][0])/(ZT-LO[-1][0]), 0])
    return [(sh(a), sh(b), dg) for a, b, dg in CELL]
def door_hang(x, y):
    s = 1 if y < CAR_W/2 else -1; return hang(x, y+s*DOOR_LEAN)
