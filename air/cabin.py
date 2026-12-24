"""満員の車内の断面（横2.8m×高さ2.2m）で、顔の前にくる「ほかの人の息」と暑さを計算する。
人は空気を通しにくい柱として入れる（断面の手前と奥にはすき間があるため、壁にはしない）。
値の出どころ：風量＝E235系 120 m3/分・うち外気 26（文58）、息のCO2＝0.25 L/分/人（文56）、人数＝中央快速の平均 1両233人（文40）。
それ以外（体の熱、抵抗、空気の混ざりやすさ、吹き出し口の位置）は仮定。"""
from dataclasses import dataclass, replace
import numpy as np
import flow as f

W, H, CAR_L = 2.8, 2.2, 19.5
N_STAND, N_SIT = 179.0, 54.0
PER_ROW = 5                                  # 断面に並ぶ立つ人
ROW = CAR_L*PER_ROW/N_STAND                  # 断面1枚が受け持つ奥行 m
TOTAL, FRESH = 120/60, 26/60                 # m3/s
CO2 = 0.25e-3/60                             # m3/s/人
HEAT = 70.0                                  # W/人（体から空気へ）
RHO_CP, G_BETA = 1200.0, 9.81/299.0
T_SET = 26.0


@dataclass(frozen=True)
class Par:
    design: str = "NOW"      # NOW 今／TOP 上から入れて上に出す／FACE 顔まわりから上へ／FACE_COLD 同・冷たい空気／FACE_MID 真ん中の人だけ／FACE_OFF 腕が顔の真下からずれ、高さも一定／GRIP_UP・GRIP_DOWN 使いやすいつり革の高さ（身長の99%）から上向き・下向き／FLOOR30・FLOOR70 風の3割・7割を座席の下の床から／FLOOR_FRESH 外気だけを座席の下の床から（FACE と同じ量・26℃）／TUBE_OUT 外へ捨てる分（外気と同じ量）を持ち手の筒（3列・1.45〜1.905m）から吸う／TUBE_IN 外気を筒の網目から出す（26℃）
    seed: int = 0
    h: float = 0.04
    nu: float = 1.5e-3       # 空気の混ざりやすさ m2/s
    cda: float = 2.4         # 人の体の抵抗 1/m
    t_warm: float = 700.0
    t_avg: float = 600.0
    t_face: float = 26.0     # FACE で出す空気の温度
    extra: str = ""          # 2026-12-18 持ち手の空気の抵抗を足す（obstacle.py）："" なし／NET 天井の網／PIPE 鋼のパイプ
    ret: str = "TOP"         # 2026-12-23 吸う場所："TOP" 天井の真ん中（今）／"FLOOR" 両側の座席の下。NOW・TOP・FACE 系だけで使う
    rack_n: int = 2          # 2026-12-24 荷棚の下の口の高さ（セル数、1セル4cm）。前の計算は2＝8cm
    rack_z: float = 1.60     # 同じ口の真ん中の高さ m


def people(p: Par) -> list[dict]:
    rng = np.random.default_rng(p.seed)
    ys = 0.6 + 0.4*np.arange(PER_ROW) + rng.uniform(-0.05, 0.05, PER_ROW)
    out = [{"y": y, "top": rng.uniform(1.55, 1.80), "w": 1.0, "dir": rng.choice([-1, 1]), "sit": False} for y in ys]
    wt = N_SIT/N_STAND*PER_ROW/2             # 座る人は断面1枚あたり2人に足りないので重みをつける
    return out + [{"y": 0.22, "top": 1.25, "w": wt, "dir": 1, "sit": True}, {"y": W-0.22, "top": 1.25, "w": wt, "dir": -1, "sit": True}]


def run(p: Par, trace=None) -> dict:
    h = p.h
    ny, nz = round(W/h), round(H/h)
    dt = 0.4*h/0.6
    y, z = (np.arange(ny)+.5)*h, (np.arange(nz)+.5)*h
    Y, Z = np.meshgrid(y, z, indexing="ij")
    solve = f.poisson(ny, nz, h)
    ppl = people(p)
    K = len(ppl)
    box = lambda y0, y1, z0, z1: ((Y > y0) & (Y < y1) & (Z > z0) & (Z < z1)).astype(float)
    drag, heat = np.zeros((ny, nz)), np.zeros((ny, nz))
    breath, face = np.zeros((K, ny, nz)), np.zeros((K, ny, nz))
    for i, q in enumerate(ppl):
        b = box(q["y"]-.12, q["y"]+.12, 0.0, q["top"]) if not q["sit"] else box(q["y"]-.22, q["y"]+.22, 0.45, q["top"])
        drag = np.maximum(drag, b*p.cda)
        heat += b/(b.sum()*h*h)*q["w"]*HEAT/ROW/RHO_CP                   # K/s
        ym, zm = q["y"]+q["dir"]*0.16, q["top"]-0.15                     # 口の前
        m = box(ym-.05, ym+.05, zm-.05, zm+.05)
        breath[i] = m/(m.sum()*h*h)*q["w"]*CO2/ROW
        face[i] = m/m.sum()
    if p.extra:
        import obstacle
        drag = drag + obstacle.drag(p.extra, y, z, h)
    # 空気の出入り（奥行1mあたり m2/s）
    tot, fre = TOTAL/CAR_L, FRESH/CAR_L
    noz = {"FACE": range(PER_ROW), "FACE_COLD": range(PER_ROW), "FACE_OFF": range(PER_ROW), "GRIP_UP": range(PER_ROW), "GRIP_DOWN": range(PER_ROW), "FACE_MID": [PER_ROW//2]}.get(p.design, [])
    q1 = fre/PER_ROW                                                     # 1人分の外気
    q_flr = {"FLOOR30": 0.3*tot, "FLOOR70": 0.7*tot, "FLOOR_FRESH": fre, "RACKFL": 0.2*tot}.get(p.design, 0.0)   # 床から吹く量
    mixf = p.design in ("FLOOR30", "FLOOR70", "RACKFL")                            # 床からも、天井と同じ（回した空気＋外気）を出す
    tube = {"TUBE_OUT": -fre, "TUBE_IN": fre}.get(p.design, 0.0)         # 筒の出入り（＋は出す、−は吸う）
    q_in = max(tube, 0.0)
    q_rack = {"RACK": fre, "RACK70": 0.7*tot, "RACKFL": 0.5*tot}.get(p.design, 0.0)         # 2026-12-23 両側の荷棚の下から通路へ横向き。RACK 外気だけ／RACK70 風の7割（回した空気＋外気）／RACKFL 荷棚の下5割＋座席の下2割
    mixr = p.design in ("RACK70", "RACKFL")
    q_top = tot - q1*len(noz) - q_flr - q_in - q_rack                           # 天井から吹く量
    fresh_top = fre*q_top/tot if mixf or mixr else fre - q1*len(noz) - q_flr - q_in - q_rack     # そのうち外気
    under = (y < 0.45) | (y > W-0.45)
    w_bot = np.where(under, q_flr/(under.sum()*h), 0.0)
    slot = ((np.abs(y-0.7) < 0.08) | (np.abs(y-2.1) < 0.08)); ret = np.abs(y-1.4) < 0.2
    side = fre if p.design == "NOW" else 0.0
    q_out = max(-tube, 0.0)                             # 今：外気の分はドアや隙間から出る
    w_top = np.where(slot, -q_top/(slot.sum()*h), 0.0) + np.where(ret, (tot-side-q_out)/(ret.sum()*h), 0.0)
    low = p.ret == "FLOOR"
    if low:
        if q_flr or tube:
            raise ValueError("床から出す形・筒の形では、下で吸う計算は使えない")
        w_top = np.where(slot, w_top, 0.0)
        w_bot = np.where(under, -(tot-side)/(under.sum()*h), 0.0)
    u_side = side/2/H
    src, nz_cells = np.zeros((ny, nz)), []
    off = np.random.default_rng(p.seed + 10**6).uniform(-0.15, 0.15, PER_ROW)
    for i in noz:
        q = ppl[i]
        yn, zn = q["y"]+q["dir"]*0.16, q["top"]-0.45                     # 口の真下 30cm
        if p.design == "FACE_OFF":
            yn, zn = yn + off[i], 1.15
        elif p.design.startswith("GRIP"):
            yn, zn = yn + off[i], 0.99*q["top"]
        j0 = round(yn/h) - 1; k0 = int(zn/h)
        for j in (j0, j0+1):
            src[j, k0] += q1/2/h**2
            nz_cells.append((j, k0, q1/2/h))
    rk = []
    if q_rack:
        n_r = p.rack_n; k0, v = int(p.rack_z/h), q_rack/2/(n_r*h); kr = slice(k0-n_r//2, k0-n_r//2+n_r)                              # 高さ1.60m、口の高さ8cm、壁から34cm（仮定）
        for j, face_j, sg in ((int(0.34/h), int(0.34/h)+1, 1), (ny-1-int(0.34/h), ny-1-int(0.34/h), -1)):
            src[j, kr] += q_rack/2/n_r/h**2
            rk.append((face_j, kr, sg, v))
    if tube:
        tm3 = ((np.abs(y-.75) < .05) | (np.abs(y-1.4) < .05) | (np.abs(y-2.05) < .05))[:, None] & ((z > 1.45) & (z < 1.905))[None]
        src[tm3] = tube/(tm3.sum()*h*h)
    u, w = np.zeros((ny+1, nz)), np.zeros((ny, nz+1))
    u[0], u[-1] = -u_side, u_side
    w[:, -1] = w_top; w[:, 0] = w_bot
    mean = sum(q["w"] for q in ppl)*CO2/ROW/fre                           # 完全に混ざったときの濃さ
    s = np.zeros((K+1, ny, nz)); s[0] = T_SET
    for i, q in enumerate(ppl):
        s[1+i] = q["w"]*CO2/ROW/fre
    cool = sum(q["w"] for q in ppl)*HEAT/ROW/RHO_CP/tot
    t_noz = None
    S = np.concatenate([heat[None], breath])
    n_w, n_a = int(p.t_warm/dt), int(p.t_avg/dt)
    acc = np.zeros_like(s); au, aw, asp = np.zeros_like(u), np.zeros_like(w), np.zeros((ny, nz)); bal = np.zeros(K)
    for n in range(n_w+n_a):
        back = s[:, under, 0].mean(1) if low else s[:, ret, -1].mean(1)                                     # 天井の吸い込み口の空気
        sup = back*(q_top-fresh_top)/q_top                               # 外気の息は0として数える（外気との差）
        # 平均気温を26℃に保つ冷房（出入りする熱から、必要な冷やす幅を毎回求める）
        tm = s[0].mean()
        out = (np.where(w_top > 0, w_top, 0.0)*s[0, :, -1]).sum()*h + u_side*h*(s[0, 0].sum() + s[0, -1].sum())
        if q_out:
            out -= (src*s[0]).sum()*h*h
        if low:
            out += (-w_bot*s[0, :, 0]).sum()*h
        qn = q1*len(noz) + (0.0 if mixf else q_flr) + q_in + (0.0 if mixr else q_rack)
        if p.design == "FACE_COLD" or mixf or mixr:
            cool = (heat.sum()*h*h + tot*back[0] - out + W*H*(tm-T_SET)/60)/tot
        else:
            cool = (heat.sum()*h*h + q_top*back[0] + qn*p.t_face - out + W*H*(tm-T_SET)/60)/q_top
        sup[0] = back[0] - cool
        t_noz = sup[0] if p.design == "FACE_COLD" else p.t_face
        bz_top = np.where(slot, w_top*sup[:, None], w_top*s[:, :, -1])
        flr = sup if mixf else np.concatenate([[p.t_face], np.zeros(K)])
        bz_bot = w_bot*s[:, :, 0] if low else w_bot*flr[:, None]
        by = (u[0]*s[:, 0, :], u[-1]*s[:, -1, :])
        ds = f.advect(s, u, w, dt, h, bz=(bz_bot, bz_top), by=by) + p.nu*f.lap(s, h) + S
        if q_out:
            ds += src*s                                                  # 吸う所では、その場の空気がそのまま出ていく
        elif mixr:
            ds += src*sup[:, None, None]
        else:
            ds[0] += src*t_noz
        u, w = f.momentum(u, w, dt, h, p.nu, G_BETA*(s[0]-tm), drag)
        for j, k, v in nz_cells:
            if p.design == "GRIP_DOWN":
                w[j, k] = min(w[j, k], -v)
            else:
                w[j, k+1] = max(w[j, k+1], v)
        for j, k, sg, v in rk:
            u[j, k] = np.maximum(u[j, k], v) if sg > 0 else np.minimum(u[j, k], -v)
        u, w = f.project(u, w, dt, h, solve, src)
        s = s + dt*ds
        if n >= n_w:
            acc += s; au += u; aw += w
            asp += np.hypot(0.5*(u[1:]+u[:-1]), 0.5*(w[:, 1:]+w[:, :-1]))
            bal += ((-(src*s[1:]).sum((1, 2))*h*h if q_out else 0.0) + back[1:]*(tot-side-q_out-(q_top-fresh_top)-(q_flr*(1-fre/tot) if mixf else 0.0)-(q_rack*(1-fre/tot) if mixr else 0.0))*1.0 + u_side*h*(s[1:, 0].sum(1)+s[1:, -1].sum(1)))
        if trace and n % trace == 0:
            print(f"  t={n*dt:6.1f} 最大の速さ {max(abs(u).max(), abs(w).max()):.2f} 平均気温 {tm:.2f} 冷やす幅 {cool:.2f} 平均の息 {1e6*s[1:].sum(0).mean():.0f}", flush=True)
        if not np.isfinite(tm):
            raise RuntimeError(f"発散 {p}")
    acc /= n_a; au /= n_a; aw /= n_a; asp /= n_a
    tot_b = acc[1:].sum(0)
    rows = [{"sit": q["sit"], "y": float(q["y"]), "others": float(1e6*((tot_b-acc[1+i])*face[i]).sum()), "all": float(1e6*(tot_b*face[i]).sum()),
             "temp": float((acc[0]*face[i]).sum()), "speed": float((asp*face[i]).sum())} for i, q in enumerate(ppl)]
    emitted = np.array([q["w"]*CO2/ROW for q in ppl])
    return {"rows": rows, "mixed": float(1e6*mean), "cool": float(cool), "co2_out_in": float((bal/n_a).sum()/emitted.sum()), "t_mean": float(acc[0].mean()),
            "field": (tot_b*1e6, acc[0], au, aw)}


def summary(r: dict) -> dict:
    st = [q for q in r["rows"] if not q["sit"]]
    m = lambda k, g: float(np.mean([q[k] for q in g]))
    return {"others": m("others", st), "worst": max(q["others"] for q in st), "mid": st[PER_ROW//2]["others"], "temp": m("temp", st), "speed": m("speed", st),
            "sit_others": m("others", [q for q in r["rows"] if q["sit"]]), "mixed": r["mixed"], "bal": r["co2_out_in"], "cool": r["cool"], "t_mean": r["t_mean"], "t_foot": float(r["field"][1][:, int(0.1/(H/r["field"][1].shape[1]))].mean())}


if __name__ == "__main__":
    import sys, time
    for d in (sys.argv[1:] or ["NOW", "FACE"]):
        t = time.time()
        r = run(Par(design=d, seed=9000), trace=6000)
        print(d, {k: round(v, 3) for k, v in summary(r).items()}, f"{time.time()-t:.0f}秒", flush=True)
