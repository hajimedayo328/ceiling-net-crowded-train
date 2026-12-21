"""car_dyn.simulate の一般化：揺れの向き（前後・横）とかけ始めの長さを変えられる。仕切り・ポールも扱う。
向き (1, 0) のブレーキでは car_dyn.simulate と同じ計算になる（check() で確かめる）。"""
import math, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d

H_C = 0.30      # 体が当たる縦の高さ（m）。仮置き（UNVERIFIED）。全接触で同じなので比べるのは倍率
W_MIN = 0.01    # 接触の幅の下限（m）。重なりが極小のときの割り算を防ぐ


def chord_flat(dep):
    """平らな面に深さ dep だけめり込んだ円（半径 R）の、接触の幅（弦）。"""
    dep = min(max(dep, 0.0), d.R)
    return 2 * math.sqrt(max(0.0, 2 * d.R * dep - dep * dep))


def chord_circ(r2, dd):
    """半径 R の人と半径 r2 の円（人・ポール）が中心距離 dd で重なるときの、接触の幅（弦）。"""
    a = (dd * dd + d.R * d.R - r2 * r2) / (2 * dd)
    return 2 * math.sqrt(max(0.0, d.R * d.R - a * a))


def pres(f, w):
    return f / (max(w, W_MIN) * H_C)


def feet_contacts(feet, fidx, grid, d0, px, py, vx, vy, fx, fy, press, touch, qb):
    """前に出た足の円と、ほかの人の体・ほかの足・車両の壁との接触。力は足の持ち主にかかる。"""
    rf, off = feet["r"], feet["off"]
    K_C, C_C = d.K_C, d.C_C
    dbf = rf + d.R
    for a, i in enumerate(fidx):
        fxc = px[i] + off[i][0]; fyc = py[i] + off[i][1]
        gx0, gy0 = int(fxc / d0), int(fyc / d0)
        for j in (j for ex in (-1, 0, 1) for ey in (-1, 0, 1) for j in grid.get((gx0 + ex, gy0 + ey), ())):
            if j == i:
                continue
            dx = px[j] - fxc; dy = py[j] - fyc
            d2 = dx * dx + dy * dy
            if d2 >= dbf * dbf or d2 == 0.0:
                continue
            dd = math.sqrt(d2); nx = dx / dd; ny = dy / dd
            vn = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
            f = K_C * (dbf - dd) - C_C * vn
            if f <= 0.0:
                continue
            fx[i] -= f * nx; fy[i] -= f * ny; fx[j] += f * nx; fy[j] += f * ny
            press[i] += f; press[j] += f; touch[i] += 1; touch[j] += 1
            q = pres(f, chord_circ(rf, dd))
            if q > qb[i]: qb[i] = q
            if q > qb[j]: qb[j] = q
        for j in fidx[a + 1:]:
            dx = px[j] + off[j][0] - fxc
            if dx >= 2 * rf or dx <= -2 * rf:
                continue
            dy = py[j] + off[j][1] - fyc
            d2 = dx * dx + dy * dy
            if d2 >= 4 * rf * rf or d2 == 0.0:
                continue
            dd = math.sqrt(d2); nx = dx / dd; ny = dy / dd
            vn = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
            f = K_C * (2 * rf - dd) - C_C * vn
            if f <= 0.0:
                continue
            fx[i] -= f * nx; fy[i] -= f * ny; fx[j] += f * nx; fy[j] += f * ny
            press[i] += f; press[j] += f
        wx = K_C * max(0.0, rf - fxc) - K_C * max(0.0, fxc - (d.CAR_L - rf))
        wy = K_C * max(0.0, rf - fyc) - K_C * max(0.0, fyc - (d.CAR_W - rf))
        fx[i] += wx; fy[i] += wy; press[i] += math.hypot(wx, wy)


NEAR_EVERY = 25          # 近さを数える間隔（ステップ。0.004 s × 25 = 0.1 s）


def near_counts(px, py, gaps):
    """体の表面どうしの間が gap 以内の人の数（一人ずつ）。gaps ごとに一覧を返す。"""
    n = len(px)
    reach = [2 * d.R + g for g in gaps]
    cell = max(reach)
    grid = {}
    for i in range(n):
        grid.setdefault((int(px[i] / cell), int(py[i] / cell)), []).append(i)
    out = [[0] * n for _ in gaps]
    for (gx, gy), mem in grid.items():
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), ())]
        for i in mem:
            for j in near:
                if j <= i:
                    continue
                dd = math.hypot(px[j] - px[i], py[j] - py[i])
                for k, rr in enumerate(reach):
                    if dd <= rr:
                        out[k][i] += 1; out[k][j] += 1
    return out


def schedule(acc_mag, ramp, direction, dur, profile):
    """1ステップごとの (揺れの最中か, 揺れの大きさ, 向きx, 向きy, 何番目の揺れか)。
    profile が None なら今まで通り（1秒の静止のあと、ramp 秒で立ち上げて dur 秒）。
    profile は揺れの並び。各要素 dict(dir, mag, up, hold, down, after, gap)：
      gap 秒の静止（足を置き直す）→ up 秒で立ち上げ → hold 秒 → down 秒で 0 へ → after 秒（揺り戻し）。"""
    out = [(False, 0.0, 0.0, 0.0, -1)] * int(1.0 / d.DT)
    if profile is None:
        ux, uy = direction
        return out + [(True, acc_mag * min(1.0, k * d.DT / ramp), ux, uy, 0) for k in range(int(dur / d.DT))]
    def one(e, ev):
        ux, uy = ev["dir"]
        t1 = ev["up"]; t2 = t1 + ev["hold"]; t3 = t2 + ev["down"]
        quiet = [(False, 0.0, 0.0, 0.0, -1)] * (int(ev["gap"] / d.DT) if e else 0)
        shake = [(True, ev["mag"] * (min(1.0, k * d.DT / t1) if k * d.DT < t2
                                     else max(0.0, 1.0 - (k * d.DT - t2) / ev["down"])), ux, uy, e)
                 for k in range(int((t3 + ev["after"]) / d.DT))]
        return quiet + shake
    return out + [x for e, ev in enumerate(profile) for x in one(e, ev)]


def simulate(pos0, hold, lay, rng, acc_mag=d.A_BRAKE, ramp=d.RAMP, direction=(1.0, 0.0), dur=d.T_BRAKE,
             panel_soft=None, soft_k=1000.0, soft_t=0.08, pole_soft=False, columns=None, feet=None,
             near_gaps=None, brace_unheld=1.0, profile=None, lock=None, visc=None, stiff_mult=None, grip=None, hang=None):
    """panel_soft：仕切りごとに柔らかいか（True なら厚さ soft_t のクッション（硬さ soft_k）を、硬い芯の上に貼る）。
    columns：天井から下がる動く柱（海藻の柱）。dict(pos, fac_col, r, k, m, soft_t, soft_k, n_static)。
      pos 柱の位置、fac_col 設備番号→柱番号、r 半径、k 天井へのばね（None なら動かない）、m 質量、
      soft_t/soft_k 表面のクッション、n_static 動かない仕切りの数（lay.panels の残りは乗る位置を決めるための柱の形なので、ここでは使わない）。
      柱につかまる人の手は柱と一緒に動き、手の力は柱に返る。柱どうし・柱と壁はぶつからない（簡略化）。
    feet：腰掛けて前に出た足。dict(off, r)。off は人ごとの (dx, dy)（None なら足は出ていない）、r は足の円の半径。
      足の円は本人と一緒に動き、ほかの人の体・ほかの足・車両の壁に当たる（座席・ポール・柱・仕切りには当たらない。簡略化）。
    near_gaps：与えると、一人ずつの記録を結果の "pp" に入れる（押される力の最大、支えた力の最大、
      ブレーキ中 0.1 秒おきに数えた「体の表面どうしの間が gap 以内の人の数」の平均）。None なら今までと同じ結果。
    lock：揺れで固まる腕（H39）。dict(theta, delay, arm)。arm[i] が True の人は、踏ん張りを足の分 K_A と腕の分
      (HOLD_STIFF−1)×K_A に分け、腕の分は「加速度が theta を超えてから delay 秒後」の位置に戻るばねにする。
      固まったら、その揺れが終わって静かになるまで固まったまま。None なら今までと同じ結果。
      ramp（任意、H45）：固まり始めてから腕の分の硬さが 0 から全部まで直線で上がる秒。0 か無しなら一瞬で固まる（今まで通り）。
    visc：速さで粘る腕（H46）。dict(c, arm)。arm[i] が True の人は、踏ん張りを足の分 K_A だけにし、
      腕から「車両に対する速さ×c」の逆向きの力を受ける（ばねではないので位置には戻さない）。lock と一緒に使える。None なら今までと同じ結果。
    stiff_mult：人ごとの踏ん張りの倍率（H47）。None でない人だけ K_A×倍率 に置き換える。None なら今までと同じ結果。
    grip：揺れるほど固くなる持ち手（H52）。dict の並び [dict(a1, a2, delay, k)]。k は人ごとの足す硬さ（N/m、0 なら無し）。
      delay 秒前の加速度が a1 を超えた所の位置を覚え、a1→a2 で硬さを 0→k に上げる。揺れが終わるまで戻らない。None なら今までと同じ結果。
    hang：振れるつり革（H57）。人ごとの (前後の向き, 左右の向き)。それぞれ (k0, cap, k1)：ずれに k0 で力が増え、
      cap（N）を超えた分は k1 で増える。None の人は無し。足の分は stiff_mult で 1.0 にしておく。None なら今までと同じ結果。"""
    n = len(pos0)

    def swing(u: float, law: tuple) -> float:
        k0, cap, k1 = law
        f = k0 * abs(u)
        f = f if f <= cap else cap + k1 * (abs(u) - cap / k0)
        return f if u > 0 else -f

    sched = schedule(acc_mag, ramp, direction, dur, profile)
    n_ev = 1 + max(x[4] for x in sched)
    px = [p[0] for p in pos0]; py = [p[1] for p in pos0]
    vx = [0.0] * n; vy = [0.0] * n
    poles = lay.poles()
    kinds = [(lay.facs[h].lim_kind or lay.facs[h].kind) if h >= 0 else "none" for h in hold]
    stiff = [d.K_A * (d.HOLD_STIFF if h >= 0 else brace_unheld) for h in hold]   # brace_unheld：つかまっていない人の踏ん張りの倍率（H34 の予告）
    lim = [max(d.LIM_FLOOR, rng.gauss(d.LIM[k], d.LIM_SD)) * d.M * d.G for k in kinds]
    if lock is not None:
        assert columns is None
        larm = lock["arm"]; lk_extra = d.K_A * (d.HOLD_STIFF - 1.0)
        stiff = [d.K_A if larm[i] else stiff[i] for i in range(n)]
        lx = px[:]; ly = py[:]; locked = False; over = -1
        ramp = lock.get("ramp", 0.0); lk_t = 0; lk_now = lk_extra   # ramp：固まり始めてから全部の硬さになるまでの秒（H45）
    if stiff_mult is not None:
        stiff = [stiff[i] if stiff_mult[i] is None else d.K_A * stiff_mult[i] for i in range(n)]
    if visc is not None:
        assert columns is None
        varm = visc["arm"]; vc = visc["c"]
        stiff = [d.K_A if varm[i] else stiff[i] for i in range(n)]
    grips = [dict(g, lag=round(g["delay"] / d.DT), f=0.0, x=None, y=None) for g in (grip or ())]
    d0 = 2 * d.R
    st_at = [0.0] * n; st_peak = [0.0] * n        # 一番押された時の、壁・座席・ポールの分／その分だけの最大
    peak = [0.0] * n; press_peak = [0.0] * n; touch_sum = [0] * n
    pb_peak = [0.0] * n; ps_peak = [0.0] * n      # 圧力の最大（人どうし／壁・座席・仕切り・ポール）
    steps = sum(1 for x in sched if x[0])
    ax = px[:]; ay = py[:]
    K_C, C_C = d.K_C, d.C_C
    panels = lay.panels if columns is None else lay.panels[: columns["n_static"]]
    if columns is not None:
        cx = [c[0] for c in columns["pos"]]; cy = [c[1] for c in columns["pos"]]
        hx, hy = cx[:], cy[:]
        cvx = [0.0] * len(cx); cvy = [0.0] * len(cx)
        ck, cm, cr = columns["k"], columns["m"], columns["r"]
        cst, csk = columns["soft_t"], columns["soft_k"]
        cdamp = 2 * 0.7 * math.sqrt(ck * cm) if ck else 0.0
        col_of = [columns["fac_col"].get(h, -1) if h >= 0 else -1 for h in hold]
        ox = [0.0] * n; oy = [0.0] * n
    x_start = px[:]; y_start = py[:]; move_peak = [0.0] * n
    fidx = [i for i in range(n) if feet is not None and feet["off"][i] is not None]
    near_sum = [[0] * n for _ in (near_gaps or ())]; near_k = 0
    ev_press = [[0.0] * n for _ in range(n_ev)]; ev_peak = [[0.0] * n for _ in range(n_ev)]   # 揺れごとの最大
    ev_near = [[[0] * n for _ in (near_gaps or ())] for _ in range(n_ev)]; ev_k = [0] * n_ev
    ka = 0                                   # 揺れの最中のステップを数える
    for s, (brake, acc, ux, uy, ev) in enumerate(sched):
        if near_gaps and brake and ka % NEAR_EVERY == 0:
            for g, (acc_l, cnt) in enumerate(zip(near_sum, near_counts(px, py, near_gaps))):
                for i in range(n):
                    acc_l[i] += cnt[i]; ev_near[ev][g][i] += cnt[i]
            near_k += 1; ev_k[ev] += 1
        if brake:
            ka += 1
        if lock is not None:
            if not brake:
                locked = False; over = -1; lk_t = 0
            else:
                if over < 0 and acc >= lock["theta"]:
                    over = 0
                if over >= 0 and not locked and over * d.DT >= lock["delay"] - 1e-12:
                    locked = True; lx = px[:]; ly = py[:]
                if over >= 0:
                    over += 1
                if locked:
                    lk_now = lk_extra if ramp <= 0 else lk_extra * min(1.0, lk_t * d.DT / ramp)
                    lk_t += 1
        for g in grips:
            if not brake:
                g["f"] = 0.0; g["x"] = None
            else:
                b = sched[s - g["lag"]] if s >= g["lag"] else None
                past = b[1] if b is not None and b[0] and b[4] == ev else 0.0
                if past > g["a1"]:
                    if g["x"] is None:
                        g["x"] = px[:]; g["y"] = py[:]
                    g["f"] = max(g["f"], min(1.0, (past - g["a1"]) / (g["a2"] - g["a1"])))
        fx = [0.0] * n; fy = [0.0] * n; press = [0.0] * n; touch = [0] * n
        qb = [0.0] * n; qs = [0.0] * n
        if columns is not None:
            cfx = [0.0] * len(cx); cfy = [0.0] * len(cx)
        grid = {}
        for i in range(n):
            grid.setdefault((int(px[i] / d0), int(py[i] / d0)), []).append(i)
        for (gx, gy), mem in grid.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((gx + dx, gy + dy), ())]
            for i in mem:
                xi, yi = px[i], py[i]
                for j in near:
                    if j <= i:
                        continue
                    dx = px[j] - xi; dy = py[j] - yi
                    d2 = dx * dx + dy * dy
                    if d2 >= d0 * d0 or d2 == 0.0:
                        continue
                    dd = math.sqrt(d2); nx = dx / dd; ny = dy / dd
                    vn = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
                    f = K_C * (d0 - dd) - C_C * vn
                    if f <= 0.0:
                        continue
                    fx[i] -= f * nx; fy[i] -= f * ny; fx[j] += f * nx; fy[j] += f * ny
                    press[i] += f; press[j] += f; touch[i] += 1; touch[j] += 1
                    q = pres(f, chord_circ(d.R, dd))
                    if q > qb[i]: qb[i] = q
                    if q > qb[j]: qb[j] = q
        if feet is not None:
            feet_contacts(feet, fidx, grid, d0, px, py, vx, vy, fx, fy, press, touch, qb)
        for i in range(n):
            body = press[i]
            wx, wy = d.rect_push(px[i], py[i])
            fx[i] += wx; fy[i] += wy; fw = math.hypot(wx, wy); press[i] += fw
            if fw > 0:
                q = pres(fw, chord_flat(fw / K_C))
                if q > qs[i]: qs[i] = q
            for pk, (pa, pb) in enumerate(panels):
                dd, ex, ey = d.seg_dist(px[i], py[i], pa, pb)
                if panel_soft is not None and panel_soft[pk]:
                    ov = d.R + d.PANEL_T + soft_t - dd
                    if dd > 0 and ov > 0:
                        fpa = soft_k * min(ov, soft_t) + K_C * max(0.0, ov - soft_t)
                        fx[i] += fpa * ex / dd; fy[i] += fpa * ey / dd; press[i] += fpa
                        q = pres(fpa, chord_flat(ov))           # クッションは体に沿って深さ ov まで包む
                        if q > qs[i]: qs[i] = q
                elif 0 < dd < d.R + d.PANEL_T:
                    fpa = K_C * (d.R + d.PANEL_T - dd)
                    fx[i] += fpa * ex / dd; fy[i] += fpa * ey / dd; press[i] += fpa
                    q = pres(fpa, chord_flat(d.R + d.PANEL_T - dd))
                    if q > qs[i]: qs[i] = q
            prad = d.POLE_R + (soft_t if pole_soft else 0.0)
            for qx, qy in poles:
                dx, dy = px[i] - qx, py[i] - qy
                d2 = dx * dx + dy * dy
                if d2 < (d.R + prad) ** 2 and d2 > 0:
                    dd = math.sqrt(d2); ov = d.R + prad - dd
                    if pole_soft:      # ポールに厚さ soft_t のクッションを巻く
                        fpo = soft_k * min(ov, soft_t) + K_C * max(0.0, ov - soft_t)
                    else:
                        fpo = K_C * ov
                    fx[i] += fpo * dx / dd; fy[i] += fpo * dy / dd; press[i] += fpo
                    q = pres(fpo, chord_circ(prad, dd))
                    if q > qs[i]: qs[i] = q
            if columns is not None and columns.get("contact", True):     # contact=False：体には当たらない（手の高さのつり革など）
                for c in range(len(cx)):
                    dx, dy = px[i] - cx[c], py[i] - cy[c]
                    if dx > d.R + cr or dx < -(d.R + cr):       # 遠い柱は飛ばす（結果は同じ）
                        continue
                    d2 = dx * dx + dy * dy
                    if 0 < d2 < (d.R + cr) ** 2:
                        dd = math.sqrt(d2); ov = d.R + cr - dd
                        fco = csk * min(ov, cst) + K_C * max(0.0, ov - cst)
                        fx[i] += fco * dx / dd; fy[i] += fco * dy / dd; press[i] += fco
                        cfx[c] -= fco * dx / dd; cfy[c] -= fco * dy / dd
                        q = pres(fco, chord_circ(cr, dd))
                        if q > qs[i]: qs[i] = q
            if not brake:
                ax[i] = px[i]; ay[i] = py[i]
                if columns is not None and col_of[i] >= 0:
                    ox[i] = px[i] - cx[col_of[i]]; oy[i] = py[i] - cy[col_of[i]]
                x_start[i] = px[i]; y_start[i] = py[i]
            if columns is not None and col_of[i] >= 0:      # 手は柱と一緒に動く
                c = col_of[i]
                sx = stiff[i] * (cx[c] + ox[i] - px[i]); sy = stiff[i] * (cy[c] + oy[i] - py[i])
                cfx[c] -= sx; cfy[c] -= sy
            else:
                sx = stiff[i] * (ax[i] - px[i]); sy = stiff[i] * (ay[i] - py[i])
                if lock is not None and locked and larm[i]:
                    sx += lk_now * (lx[i] - px[i]); sy += lk_now * (ly[i] - py[i])
                for g in grips:
                    if g["x"] is not None and g["k"][i]:
                        sx += g["f"] * g["k"][i] * (g["x"][i] - px[i]); sy += g["f"] * g["k"][i] * (g["y"][i] - py[i])
                if hang is not None and hang[i] is not None:
                    sx += swing(ax[i] - px[i], hang[i][0]); sy += swing(ay[i] - py[i], hang[i][1])
                if visc is not None and varm[i]:
                    sx -= vc * vx[i]; sy -= vc * vy[i]
            if brake:
                sup = math.hypot(sx, sy)
                if sup > peak[i]: peak[i] = sup
                if press[i] > press_peak[i]: press_peak[i] = press[i]; st_at[i] = press[i] - body
                if press[i] - body > st_peak[i]: st_peak[i] = press[i] - body
                if press[i] > ev_press[ev][i]: ev_press[ev][i] = press[i]
                if sup > ev_peak[ev][i]: ev_peak[ev][i] = sup
                touch_sum[i] += touch[i]
                if qb[i] > pb_peak[i]: pb_peak[i] = qb[i]
                if qs[i] > ps_peak[i]: ps_peak[i] = qs[i]
                mv = math.hypot(px[i] - x_start[i], py[i] - y_start[i])
                if mv > move_peak[i]: move_peak[i] = mv
            fx[i] += sx + d.M * acc * ux - d.C_GLOBAL * vx[i]
            fy[i] += sy + d.M * acc * uy - d.C_GLOBAL * vy[i]
            vx[i] += fx[i] / d.M * d.DT; vy[i] += fy[i] / d.M * d.DT
            px[i] += vx[i] * d.DT; py[i] += vy[i] * d.DT
        if columns is not None and ck:               # 柱を動かす（天井へのばね＋減衰＋車両の揺れ）
            for c in range(len(cx)):
                gx = cfx[c] - ck * (cx[c] - hx[c]) - cdamp * cvx[c] + cm * acc * ux
                gy = cfy[c] - ck * (cy[c] - hy[c]) - cdamp * cvy[c] + cm * acc * uy
                cvx[c] += gx / cm * d.DT; cvy[c] += gy / cm * d.DT
                cx[c] += cvx[c] * d.DT; cy[c] += cvy[c] * d.DT
    stumble = [peak[i] > lim[i] for i in range(n)]
    top = lambda v: statistics.mean(sorted(v, reverse=True)[: max(1, n // 10)])
    held = [peak[i] for i in range(n) if hold[i] >= 0]
    extra = {}
    if near_gaps:
        extra["pp"] = {"press": press_peak[:], "peak": peak[:], "struct_at": st_at[:], "struct_peak": st_peak[:], "move": move_peak[:],
                       "near": {str(g): [v / near_k for v in acc_l] for g, acc_l in zip(near_gaps, near_sum)}}
        if profile is not None:          # 揺れごとの一人ずつの記録（1駅分の計算のとき）
            extra["pp"]["ev"] = [{"press": ev_press[e], "peak": ev_peak[e],
                                  "near": {str(g): [v / max(1, ev_k[e]) for v in ev_near[e][k]] for k, g in enumerate(near_gaps)}}
                                 for e in range(n_ev)]
    return extra | {
        "stumble": sum(stumble) / n,
        "unheld": sum(1 for h in hold if h < 0) / n,
        "press_top10": statistics.mean(sorted(press_peak, reverse=True)[: max(1, n // 10)]),
        "touch3": sum(1 for v in touch_sum if v / steps >= 3) / n,
        "touch_mean": sum(touch_sum) / steps / n,     # 1人が平均で何人と触れているか（ブレーキ中）
        "pres_top10": top([max(a, b) for a, b in zip(pb_peak, ps_peak)]),   # 圧力（Pa）上位10%の平均
        "pres_body_top10": top(pb_peak),             # 人どうしの圧力
        "pres_struct_top10": top(ps_peak),           # 壁・座席・仕切り・ポールからの圧力
        "move_top10": top(move_peak),               # ブレーキ中に動いた距離（m）上位10%
        "grip_top10": statistics.mean(sorted(held, reverse=True)[: max(1, len(held) // 10)]) if held else 0.0,  # 手で支えた力（N）上位10%
    }


def run(lay, rate, seed, **kw):
    rng = random.Random(seed)
    n = round(rate * d.CAP) - d.N_SEATS
    pos = d.board(n, rng, lay)
    d.relax(pos, lay)
    hold = d.match(pos, lay.facs)
    return simulate(pos, hold, lay, rng, **kw)


def check():
    """前後のブレーキで car_dyn.run と同じ値が出るか。"""
    import explore_round8 as x8
    for name in ("B0 今の車両", "H4 通路の真ん中に背もたれ壁"):
        f, p = x8.DES[name]
        L = d.Layout(name, f, p)
        a = d.run(L, 2.0, 1); b = run(L, 2.0, 1)
        print(name, all(abs(a[k] - b[k]) < 1e-9 for k in a if k in b), {k: round(b[k], 4) for k in b})


if __name__ == "__main__":
    check()
