"""人のもとへ動く・降ってくるつり革（PREREGISTER_ai_strap.md）。car_dyn.simulate に「届く時刻」を足した版。"""
import math, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import explore_round10 as x10

B0 = x10.B0
SLOT_KINDS = ("strap", "pole", "bar")


def plan(pos, k_extra):
    """B0 で割り当てたあと、余った持ち手＋k_extra 本を、つかめない人の手元へ送る。"""
    hold0 = d.match(pos, B0.facs)
    used = sum(1 for h in hold0 if h >= 0 and B0.facs[h].kind in SLOT_KINDS)
    spare = B0.slots() - used
    unheld = [i for i, h in enumerate(hold0) if h < 0]
    m = len(unheld) if k_extra is None else min(len(unheld), spare + k_extra)
    facs = list(B0.facs)
    hold1 = list(hold0)
    for i in unheld[:m]:
        facs.append(d.Fac("strap", 1, tuple(pos[i]), None, 0.05, False))
        hold1[i] = len(facs) - 1
    return hold0, hold1, d.Layout("AI", facs, B0.panels)


def simulate_late(pos0, hold0, hold1, lay, rng, t_arr):
    """t_arr 秒（ブレーキのかけ始めから）までは hold0、その後は hold1。t_arr=None は最初から hold1。"""
    n = len(pos0)
    px = [p[0] for p in pos0]; py = [p[1] for p in pos0]
    vx = [0.0] * n; vy = [0.0] * n
    poles = lay.poles()
    kind = lambda h: (lay.facs[h].lim_kind or lay.facs[h].kind) if h >= 0 else "none"
    k0 = [kind(h) for h in (hold1 if t_arr is None else hold0)]
    k1 = [kind(h) for h in hold1]
    z = [rng.gauss(0.0, 1.0) for _ in range(n)]
    lim = lambda k, i: max(d.LIM_FLOOR, d.LIM[k] + d.LIM_SD * z[i]) * d.M * d.G
    lim0 = [lim(k0[i], i) for i in range(n)]; lim1 = [lim(k1[i], i) for i in range(n)]
    st0 = [d.K_A * (d.HOLD_STIFF if k != "none" else 1.0) for k in k0]
    st1 = [d.K_A * (d.HOLD_STIFF if k != "none" else 1.0) for k in k1]
    d0 = 2 * d.R
    peak0 = [0.0] * n; peak1 = [0.0] * n; press_peak = [0.0] * n; touch_sum = [0] * n
    ss = int(1.0 / d.DT); steps = int(d.T_BRAKE / d.DT)
    sw = ss if t_arr is None else ss + int(t_arr / d.DT)
    ax = px[:]; ay = py[:]
    for s in range(ss + steps):
        brake = s >= ss
        late = s >= sw
        acc = d.A_BRAKE * min(1.0, (s - ss) * d.DT / d.RAMP) if brake else 0.0
        fx = [0.0] * n; fy = [0.0] * n; press = [0.0] * n; touch = [0] * n
        grid = {}
        for i in range(n):
            grid.setdefault((int(px[i] / d0), int(py[i] / d0)), []).append(i)
        for (gx, gy), mem in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), ())]
            for i in mem:
                for j in near:
                    if j <= i:
                        continue
                    dx = px[j] - px[i]; dy = py[j] - py[i]
                    d2 = dx * dx + dy * dy
                    if d2 >= d0 * d0 or d2 == 0.0:
                        continue
                    dd = math.sqrt(d2); nx = dx / dd; ny = dy / dd
                    vn = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
                    f = d.K_C * (d0 - dd) - d.C_C * vn
                    if f <= 0.0:
                        continue
                    fx[i] -= f * nx; fy[i] -= f * ny; fx[j] += f * nx; fy[j] += f * ny
                    press[i] += f; press[j] += f; touch[i] += 1; touch[j] += 1
        for i in range(n):
            wx, wy = d.rect_push(px[i], py[i])
            fx[i] += wx; fy[i] += wy; press[i] += math.hypot(wx, wy)
            for qx, qy in poles:
                dx, dy = px[i] - qx, py[i] - qy
                d2 = dx * dx + dy * dy
                if 0 < d2 < (d.R + d.POLE_R) ** 2:
                    dd = math.sqrt(d2); fpo = d.K_C * (d.R + d.POLE_R - dd)
                    fx[i] += fpo * dx / dd; fy[i] += fpo * dy / dd; press[i] += fpo
            if not brake:
                ax[i] = px[i]; ay[i] = py[i]
            k = st1[i] if late else st0[i]
            sx = k * (ax[i] - px[i]); sy = k * (ay[i] - py[i])
            if brake:
                sup = math.hypot(sx, sy)
                if late:
                    peak1[i] = max(peak1[i], sup)
                else:
                    peak0[i] = max(peak0[i], sup)
                press_peak[i] = max(press_peak[i], press[i])
                touch_sum[i] += touch[i]
            fx[i] += sx + d.M * acc - d.C_GLOBAL * vx[i]
            fy[i] += sy - d.C_GLOBAL * vy[i]
            vx[i] += fx[i] / d.M * d.DT; vy[i] += fy[i] / d.M * d.DT
            px[i] += vx[i] * d.DT; py[i] += vy[i] * d.DT
    stumble = [peak0[i] > lim0[i] or peak1[i] > lim1[i] for i in range(n)]
    return {
        "stumble": sum(stumble) / n,
        "unheld": sum(1 for h in hold1 if h < 0) / n,
        "press_top10": statistics.mean(sorted(press_peak, reverse=True)[: max(1, n // 10)]),
        "touch3": sum(1 for v in touch_sum if v / steps >= 3) / n,
    }


# 条件：名前 → (降らせる本数 K（None＝全員分、-1＝動かさない）, 届く時刻)
COND = {
    "B0": (-1, None), "K0": (0, None), "K25": (25, None), "K50": (50, None), "K100": (100, None), "Kall": (None, None),
    "L0.25": (None, 0.25), "L0.5": (None, 0.5), "L1.0": (None, 1.0),
}


def run(cond, rate, seed):
    rng = random.Random(seed)
    n = round(rate * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, B0)
    d.relax(pos, B0)
    k, t = COND[cond]
    if k == -1:
        h = d.match(pos, B0.facs)
        return simulate_late(pos, h, h, B0, rng, None)
    h0, h1, lay = plan(pos, k)
    return simulate_late(pos, h0, h1, lay, rng, t)
