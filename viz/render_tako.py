"""タコの足（場所があれば腰まで降りて座れる、無ければ手の高さで止まる）の立体図。
実行: <numpy と matplotlib のある python> render_tako.py tako_150.json out.png x0 x1"""
import json, math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from render_arms import box, cyl, rod, CEIL, C_FLOOR, C_SEAT, C_WALL, C_BODY, C_HEAD, C_STRAP, C_POLE, C_FREE

plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "MS Gothic", "sans-serif"]
C_TAKO = (0.80, 0.27, 0.33, 1.0)
C_SUCK = (0.96, 0.78, 0.74, 1.0)
C_STORED = (0.88, 0.62, 0.64, 1.0)
C_SIT = (0.50, 0.56, 0.66, 1.0)
HIP_Z, ARM_Z, STRAP_Z = 0.78, 1.72, 1.65


def tentacle(x, y, z0, z1, r0, r1):
    """天井から下がる、先が細くなるタコの足。吸盤を少し付ける。"""
    P, k = [], 6
    for s in range(k):
        a, b = z0 + (z1 - z0) * s / k, z0 + (z1 - z0) * (s + 1) / k
        r = r0 + (r1 - r0) * (s + 0.5) / k
        P += cyl(x, y, r, b, a, C_TAKO, seg=8, cap=False)
        P += cyl(x + r * 0.9, y, r * 0.35, (a + b) / 2 - 0.02, (a + b) / 2 + 0.02, C_SUCK, seg=6)
    return P


def scene(S, x_lo, x_hi):
    inx = lambda x: x_lo - 0.3 <= x <= x_hi + 0.3
    P = []
    L, W, SD = S["CAR_L"], S["CAR_W"], S["SEAT_D"]
    x = x_lo
    while x < x_hi - 1e-9:
        x2 = min(x + 0.5, x_hi)
        y = 0.0
        while y < W - 1e-9:
            P += box(x, x2, y, min(y + 0.5, W), -0.02, 0.0, C_FLOOR, ("top",))
            y += 0.5
        P += [([(x, W, 0), (x2, W, 0), (x2, W, CEIL), (x, W, CEIL)], C_WALL)]
        x = x2
    for a, b in S["SEATS"]:
        a, b = max(a, x_lo), min(b, x_hi)
        if b <= a:
            continue
        for y0, y1 in ((0.0, SD), (W - SD, W)):
            P += box(a, b, y0, y1, 0.0, 0.45, C_SEAT)
            P += box(a, b, (y0 if y0 == 0 else y1 - 0.08), (y0 + 0.08 if y0 == 0 else y1), 0.45, 0.95, C_SEAT)
            k = int((b - a) / 0.45)
            for j in range(k):
                sx, sy = a + (j + 0.5) * (b - a) / k, (y0 + y1) / 2 + (0.06 if y0 == 0 else -0.06)
                P += cyl(sx, sy, 0.15, 0.45, 1.20, C_BODY) + cyl(sx, sy, 0.10, 1.20, 1.40, C_HEAD)
    for px, py in S["poles"]:
        if inx(px):
            P += cyl(px, py, 0.02, 0.0, CEIL, C_POLE, seg=6, cap=False)
    used = {tuple(h) for h, k in zip(S["hold_xy"], S["hold_kind"]) if k in ("arm", "leg") and h}
    for gx, gy in S["grid"]:
        if inx(gx) and (gx, gy) not in used:
            P += cyl(gx, gy, 0.03, CEIL - 0.02, CEIL, C_STORED, seg=5)
    for sx, sy in S["straps"]:
        if inx(sx):
            P += rod((sx, sy, CEIL), (sx, sy, STRAP_Z + 0.12), 0.012, C_STRAP)
            P += cyl(sx, sy, 0.06, STRAP_Z, STRAP_Z + 0.03, C_STRAP, seg=8, cap=False)
    for (px, py), k, h, f in zip(S["people"], S["hold_kind"], S["hold_xy"], S["foot"]):
        if not inx(px):
            continue
        if k == "leg":                                  # 腰掛けた人：タコの足に腰を預け、足を前に出す
            lx, ly = h
            ux, uy = (lx - px) / 0.23, (ly - py) / 0.23
            P += tentacle(lx, ly, CEIL, HIP_Z - 0.02, 0.07, 0.045)
            P += cyl(px + 0.10 * ux, py + 0.10 * uy, 0.13, HIP_Z - 0.06, HIP_Z, C_TAKO, seg=10)   # 腰を受ける面
            P += rod((lx, ly, 1.05), (px + 0.05 * ux, py + 0.05 * uy, 1.05), 0.018, C_TAKO)         # 手でつかむ所
            P += cyl(px, py, 0.16, HIP_Z, 1.33, C_SIT)
            P += cyl(px, py, 0.105, 1.33, 1.56, C_HEAD)
            vx, vy = -uy, ux
            for s in (-0.08, 0.08):
                P += rod((px + s * vx, py + s * vy, HIP_Z), (f[0] + s * vx, f[1] + s * vy, 0.06), 0.05, C_SIT)
                P += box(f[0] + s * vx - 0.05, f[0] + s * vx + 0.05, f[1] + s * vy - 0.05, f[1] + s * vy + 0.05, 0.0, 0.06, C_STRAP)
            continue
        P += cyl(px, py, 0.16, 0.0, 1.45, C_FREE if k == "none" else C_BODY)
        P += cyl(px, py, 0.105, 1.45, 1.68, C_HEAD)
        if k == "arm":                                  # 手の高さで止まるタコの足
            gx, gy = h
            P += tentacle(gx, gy, CEIL, ARM_Z + 0.04, 0.045, 0.03)
            P += cyl(gx, gy, 0.05, ARM_Z, ARM_Z + 0.04, C_TAKO, seg=8, cap=False)
    return P


def render(S, out, x_lo, x_hi):
    P = scene(S, x_lo, x_hi)
    fig = plt.figure(figsize=(12, 8), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection([p for p, _ in P], facecolors=[c for _, c in P], edgecolors=(0, 0, 0, 0.12), linewidths=0.2))
    ax.set_xlim(x_lo, x_hi); ax.set_ylim(0, S["CAR_W"]); ax.set_zlim(0, CEIL)
    ax.set_box_aspect((x_hi - x_lo, S["CAR_W"], CEIL), zoom=1.25)
    ax.view_init(elev=14, azim=-38)
    ax.set_axis_off()
    k = S["hold_kind"]
    fig.text(0.02, 0.95, f"タコの足のつり革　混雑率 {S['rate']*100:.0f}%（1両で 腰掛ける {k.count('leg')}人・腕につかまる {k.count('arm')}人）", fontsize=13)
    fig.text(0.02, 0.91, "赤＝タコの足（場所があれば腰まで降りて座れる、無ければ手の高さで止まる）　薄い赤の点＝しまってある足（25cmおき）"
             "　黒＝普通のつり革　赤い人＝どれにも届かない", fontsize=9.5, color="0.3")
    plt.subplots_adjust(0, 0, 1, 1)
    fig.savefig(out)
    print("saved", out, len(P), "faces")


if __name__ == "__main__":
    S = json.load(open(sys.argv[1], encoding="utf-8"))
    render(S, sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
