"""答えの分かっている問題で flow.py を確かめる：左右の壁の温度が違う箱の自然対流（de Vahl Davis 1983）。
正解の平均ヌセルト数：Ra=1e4 で 2.243、Ra=1e5 で 4.519。"""
import numpy as np
import flow as f


def nusselt(ra: float, n: int, t_end: float, pr=0.71) -> float:
    h = 1/n
    nu = pr; dt = 0.2*h*h/max(nu, 1); dt = min(dt, 0.3*h/(0.5*(ra**0.5)))
    solve = f.poisson(n, n, h)
    u, w, s = np.zeros((n+1, n)), np.zeros((n, n+1)), np.tile(1 - (np.arange(n)+.5)[:, None]/n, (1, n))[None]
    for _ in range(int(t_end/dt)):
        u, w = f.momentum(u, w, dt, h, nu, ra*pr*(s[0]-0.5), None)
        u, w = f.project(u, w, dt, h, solve, 0.0)
        s = s + dt*(f.advect(s, u, w, dt, h) + f.lap(s, h, ty=(1.0, 0.0)))
    assert abs(np.diff(u, axis=0)/h + np.diff(w, axis=1)/h).max() < 1e-8*ra
    return float(((1 - s[0, 0])*2/h).mean()), float((s[0, -1]*2/h).mean())


for ra, want, t in ((1e4, 2.243, 0.4), (1e5, 4.519, 0.25)):
    for n in (32, 64):
        a, b = nusselt(ra, n, t)
        print(f"Ra={ra:.0e} 格子{n}: 左 {a:.3f} 右 {b:.3f}  正解 {want}  ずれ {100*(a/want-1):+.1f}%", flush=True)
