"""降りてくる硬い腕のつり革を、計算の配置（snap_*.json）から立体図にする。
実行: <numpy と matplotlib のある python> render_arms.py snap_200.json out.png [overview|close]"""
import json, math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "MS Gothic", "sans-serif"]

CEIL = 2.3            # 天井の高さ（m、仮置き）
GRIP = 1.70           # 降りてきた腕の持ち手の高さ（m）
STRAP_Z = 1.65        # 普通のつり革の持ち手の高さ（ガイドラインの一般 1,600〜1,650mm）
SEG = 10

C_FLOOR = (0.80, 0.78, 0.74, 1.0)
C_SEAT = (0.33, 0.45, 0.62, 1.0)
C_WALL = (0.85, 0.87, 0.90, 0.25)
C_BODY = (0.62, 0.63, 0.66, 1.0)
C_HEAD = (0.86, 0.76, 0.66, 1.0)
C_ARM = (0.95, 0.45, 0.08, 1.0)
C_STORED = (0.95, 0.65, 0.40, 1.0)
C_STRAP = (0.30, 0.30, 0.30, 1.0)
C_POLE = (0.75, 0.75, 0.78, 1.0)
C_FREE = (0.80, 0.25, 0.25, 1.0)


def box(x0, x1, y0, y1, z0, z1, c, faces=("top", "side")):
    P = []
    if "top" in faces:
        P.append(([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], c))
    if "side" in faces:
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            P.append(([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], c))
    return P


def cyl(x, y, r, z0, z1, c, seg=SEG, cap=True):
    pts = [(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    P = [([(*pts[k], z0), (*pts[(k + 1) % seg], z0), (*pts[(k + 1) % seg], z1), (*pts[k], z1)], c) for k in range(seg)]
    if cap:
        P.append(([(*p, z1) for p in pts], c))
    return P


def rod(a, b, w, c):
    """a から b への細い四角い棒（腕）。"""
    (x0, y0, z0), (x1, y1, z1) = a, b
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    ux, uy, uz = dx / L, dy / L, dz / L
    vx, vy, vz = (-uy, ux, 0.0) if abs(uz) < 0.9 else (1.0, 0.0, 0.0)
    n = math.sqrt(vx * vx + vy * vy + vz * vz); vx, vy, vz = vx / n * w, vy / n * w, vz / n * w
    wx, wy, wz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    corners = [(vx + wx, vy + wy, vz + wz), (vx - wx, vy - wy, vz - wz), (-vx - wx, -vy - wy, -vz - wz), (-vx + wx, -vy + wy, -vz + wz)]
    P = []
    for k in range(4):
        p, q = corners[k], corners[(k + 1) % 4]
        P.append(([(x0 + p[0], y0 + p[1], z0 + p[2]), (x0 + q[0], y0 + q[1], z0 + q[2]),
                   (x1 + q[0], y1 + q[1], z1 + q[2]), (x1 + p[0], y1 + p[1], z1 + p[2])], c))
    return P


def scene(S, xlim):
    x_lo, x_hi = xlim
    inx = lambda x: x_lo - 0.3 <= x <= x_hi + 0.3
    P = []
    L, W, SD = S["CAR_L"], S["CAR_W"], S["SEAT_D"]
    t = 0.5                                       # 床と壁はタイルに分ける（描く順番のずれを防ぐ）
    x = max(0.0, x_lo)
    while x < min(L, x_hi) - 1e-9:
        x2 = min(x + t, L, x_hi)
        y = 0.0
        while y < W - 1e-9:
            P += box(x, x2, y, min(y + t, W), -0.02, 0.0, C_FLOOR, ("top",))
            y += t
        P += [([(x, W, 0), (x2, W, 0), (x2, W, CEIL), (x, W, CEIL)], C_WALL)]
        x = x2
    seated = []
    for a, b in S["SEATS"]:
        a, b = max(a, x_lo), min(b, x_hi)
        if b <= a:
            continue
        for y0, y1 in ((0.0, SD), (W - SD, W)):
            P += box(a, b, y0, y1, 0.0, 0.45, C_SEAT)
            P += box(a, b, (y0 if y0 == 0 else y1 - 0.08), (y0 + 0.08 if y0 == 0 else y1), 0.45, 0.95, C_SEAT)
            k = int((b - a) / 0.45)
            for j in range(k):
                seated.append((a + (j + 0.5) * (b - a) / k, (y0 + y1) / 2 + (0.06 if y0 == 0 else -0.06)))
    for x, y in seated:
        P += cyl(x, y, 0.15, 0.45, 1.20, C_BODY)
        P += cyl(x, y, 0.10, 1.20, 1.40, C_HEAD)
    for x, y in S["poles"]:
        if inx(x):
            P += cyl(x, y, 0.02, 0.0, CEIL, C_POLE, seg=6, cap=False)
    used_grid = {tuple(h) for h, k in zip(S["hold_xy"], S["hold_kind"]) if k == "arm"}
    for gx, gy in S["grid"]:
        if inx(gx) and (gx, gy) not in used_grid:      # しまってある腕：天井の小さな丸
            P += cyl(gx, gy, 0.05, CEIL - 0.03, CEIL, C_STORED, seg=6)
    for x, y in S["straps"]:
        if inx(x):
            P += rod((x, y, CEIL), (x, y, STRAP_Z + 0.12), 0.012, C_STRAP)
            P += cyl(x, y, 0.06, STRAP_Z, STRAP_Z + 0.03, C_STRAP, seg=8, cap=False)
    for (px, py), k, h in zip(S["people"], S["hold_kind"], S["hold_xy"]):
        if not inx(px):
            continue
        P += cyl(px, py, 0.16, 0.0, 1.45, C_FREE if k == "none" else C_BODY)
        P += cyl(px, py, 0.105, 1.45, 1.68, C_HEAD)
        if k == "arm":
            gx, gy = h
            hx, hy = px + 0.6 * (gx - px), py + 0.6 * (gy - py)     # 腕は持ち手を人の肩の近くまで伸ばす
            P += rod((gx, gy, CEIL), (gx, gy, 2.0), 0.03, C_ARM)
            P += rod((gx, gy, 2.0), (hx, hy, GRIP), 0.022, C_ARM)
            P += cyl(hx, hy, 0.05, GRIP - 0.06, GRIP, C_ARM, seg=8)
    return P


def render(S, out, view):
    if view == "overview":
        xlim, elev, azim, size = (0, S["CAR_L"]), 30, -70, (11, 8)
    else:
        xlim, elev, azim, size = (5.6, 10.4), 14, -38, (12, 8)
    P = scene(S, xlim)
    fig = plt.figure(figsize=size, dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    pc = Poly3DCollection([p for p, _ in P], facecolors=[c for _, c in P], edgecolors=(0, 0, 0, 0.12), linewidths=0.2)
    ax.add_collection3d(pc)
    ax.set_xlim(*xlim); ax.set_ylim(0, S["CAR_W"]); ax.set_zlim(0, CEIL)
    ax.set_box_aspect((xlim[1] - xlim[0], S["CAR_W"], CEIL), zoom=1.0 if view == "overview" else 1.25)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    n_arm = sum(1 for k in S["hold_kind"] if k == "arm")
    n_st = len(S["people"])
    fig.text(0.02, 0.95, f"天井から降りてくる硬い腕（オレンジ）  立っている人 {n_st}人のうち {n_arm}人が腕につかまる", fontsize=13)
    fig.text(0.02, 0.91, "天井の薄い丸＝しまってある腕（50cmおき）  黒＝普通のつり革  赤い人＝どれにも届かない", fontsize=10, color="0.3")
    plt.subplots_adjust(0, 0, 1, 1)
    fig.savefig(out)
    print("saved", out, len(P), "faces")


if __name__ == "__main__":
    S = json.load(open(sys.argv[1], encoding="utf-8"))
    render(S, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "overview")
