"""2次元の空気の流れ（非圧縮・浮力つき・有限体積・圧力は DCT で解く）。縦横の格子は正方形。
u[ny+1, nz]：横の速さ、w[ny, nz+1]：上向きの速さ、s[K, ny, nz]：温度や息などの量（セルの中心）。"""
import numpy as np
from scipy.fft import dctn, idctn


def poisson(ny: int, nz: int, h: float):
    ky = 2*np.cos(np.pi*np.arange(ny)/ny) - 2
    kz = 2*np.cos(np.pi*np.arange(nz)/nz) - 2
    lam = (ky[:, None] + kz[None, :]) / h**2
    lam[0, 0] = 1.0

    def solve(rhs: np.ndarray) -> np.ndarray:
        c = dctn(rhs, type=2, norm="ortho")
        c /= lam
        c[0, 0] = 0.0
        return idctn(c, type=2, norm="ortho")
    return solve


def tvd(q: np.ndarray, v: np.ndarray, dt: float, h: float) -> np.ndarray:
    """最後の軸の面の流束（van Leer 制限つき）。q は両側に2つずつ余分なセルを持つ。v は面の速さ。"""
    d = np.diff(q, axis=-1)                       # d[i] = q[i+1]-q[i]
    dm, dc, dp = d[..., :-2], d[..., 1:-1], d[..., 2:]
    pos = v > 0
    up = np.where(pos, q[..., 1:-2], q[..., 2:-1])
    r = np.where(pos, dm, dp)
    prod = r*dc
    lim = np.where(prod > 0, 2*prod/(r + dc + 1e-300*np.sign(dc) + (np.abs(r + dc) < 1e-30)), 0.0)  # 制限つきの傾き
    return v*up + 0.5*np.abs(v)*(1 - np.abs(v)*dt/h)*lim


def pad(q: np.ndarray, lo, hi) -> np.ndarray:
    return np.concatenate([lo, lo, q, hi, hi], axis=-1)


def advect(q: np.ndarray, vy: np.ndarray, vz: np.ndarray, dt: float, h: float, gy=1.0, gz=1.0,
           bz=None, by=None) -> np.ndarray:
    """−div(v q)。vy[ny+1,nz], vz[ny,nz+1]。gy,gz：壁の外側の値（+1＝同じ値、−1＝壁で0）。bz,by：境界の流束の上書き。"""
    qt = np.swapaxes(q, -1, -2)
    fy = tvd(pad(qt, gy*qt[..., :1], gy*qt[..., -1:]), vy.T, dt, h)
    fz = tvd(pad(q, gz*q[..., :1], gz*q[..., -1:]), vz, dt, h)
    if by is not None:
        fy[..., 0], fy[..., -1] = by
    if bz is not None:
        fz[..., 0], fz[..., -1] = bz
    return -np.swapaxes(np.diff(fy, axis=-1), -1, -2)/h - np.diff(fz, axis=-1)/h


def lap(q: np.ndarray, h: float, gy=1.0, gz=1.0, ty=None) -> np.ndarray:
    """ty=(左の壁の値, 右の壁の値) を渡すと、その値に保つ壁になる。"""
    a = np.concatenate([gy*q[..., :1, :], q, gy*q[..., -1:, :]], axis=-2)
    if ty is not None:
        a[..., 0, :], a[..., -1, :] = 2*ty[0] - q[..., 0, :], 2*ty[1] - q[..., -1, :]
    b = np.concatenate([gz*q[..., :1], q, gz*q[..., -1:]], axis=-1)
    return (np.diff(a, n=2, axis=-2) + np.diff(b, n=2, axis=-1))/h**2


def momentum(u, w, dt, h, nu, buoy, drag):
    """圧力をかける前の速さ。buoy[ny, nz]：上向きの加速度。drag[ny, nz]：人の体の抵抗（Cd・a、1/m）。"""
    ui, wi = u[1:-1], w[:, 1:-1]
    # u の箱：左右の面は隣の u の平均、上下の面は w の平均
    uc = 0.5*(u[1:] + u[:-1]); wn = 0.5*(w[1:] + w[:-1])
    uy = np.concatenate([u[:1], ui, u[-1:]])
    fy = tvd(np.concatenate([uy[:1], uy, uy[-1:]]).T, uc.T, dt, h)
    fz = tvd(pad(ui, -ui[:, :1], -ui[:, -1:]), wn, dt, h)
    a = np.diff(uy, n=2, axis=0)/h**2
    b = np.diff(np.concatenate([-ui[:, :1], ui, -ui[:, -1:]], 1), n=2, axis=1)/h**2
    us = ui + dt*(-np.diff(fy.T, axis=0)/h - np.diff(fz, axis=1)/h + nu*(a + b))
    # w の箱
    wc = 0.5*(w[:, 1:] + w[:, :-1]); un = 0.5*(u[:, 1:] + u[:, :-1])
    wz = w
    gz = tvd(np.concatenate([wz[:, :1], wz, wz[:, -1:]], 1), wc, dt, h)
    wt = wi.T
    gy = tvd(pad(wt, -wt[:, :1], -wt[:, -1:]), un.T, dt, h)
    a = np.diff(wz, n=2, axis=1)/h**2
    b = np.diff(np.concatenate([-wi[:1], wi, -wi[-1:]]), n=2, axis=0)/h**2
    ws = wi + dt*(-np.diff(gz, axis=1)/h - np.diff(gy.T, axis=0)/h + nu*(a + b) + 0.5*(buoy[:, 1:] + buoy[:, :-1]))
    if drag is not None:
        sp = np.hypot(0.5*(u[1:] + u[:-1]), 0.5*(w[:, 1:] + w[:, :-1]))*drag
        us = us/(1 + dt*0.5*(sp[1:] + sp[:-1]))
        ws = ws/(1 + dt*0.5*(sp[:, 1:] + sp[:, :-1]))
    return np.concatenate([u[:1], us, u[-1:]]), np.concatenate([w[:, :1], ws, w[:, -1:]], 1)


def project(u, w, dt, h, solve, src):
    """div = src になるように直す。境界の速さは変えない。"""
    div = np.diff(u, axis=0)/h + np.diff(w, axis=1)/h - src
    p = solve(div)
    u2, w2 = u.copy(), w.copy()
    u2[1:-1] -= np.diff(p, axis=0)/h
    w2[:, 1:-1] -= np.diff(p, axis=1)/h
    return u2, w2
