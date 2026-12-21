"""探索：折り紙の筒（クレスリング折り）は、伸ばした形でカチッと止まるか。1段分。
輪は伸びないと置き、斜めの棒2種の伸び縮みだけのばねとする（折り目の重さ・摩擦・重力は入れない）。
高さ h を決め、ねじれ t を一番楽な向きに取った時のエネルギー U(h) から、力 dU/dh を出す。"""
import math, numpy as np
R, n = .05, 5; w = 2*math.pi/n
def run(deg, EA, soft=1.0):
    """soft：1段の斜めの棒の硬さを何分の1に落とすか（つなぎ目に柔らかい部品を入れた場合）。"""
    t1 = math.radians(deg); t2 = math.pi-w-t1; H = R*math.sqrt(2*(math.cos(t1)-math.cos(t2))); L = lambda h, t: np.sqrt(h*h+2*R*R*(1-np.cos(t)))
    a0, b0 = L(H, t1), L(H, t1+w); hs = np.linspace(0, H*1.02, 1500); t = np.linspace(t1-.2, t2+.2, 6001); U, sa, sb = [], [], []
    for h in hs:
        a, b = L(h, t), L(h, t+w); u = n*EA*soft/2*((a-a0)**2/a0+(b-b0)**2/b0); i = int(u.argmin()); U.append(u[i]); sa.append((a[i]-a0)/a0); sb.append((b[i]-b0)/b0)
    U = np.array(U); F = np.gradient(U, hs); k = hs <= H; j = int(np.argmax(U*k))
    return dict(H=H, a0=a0, b0=b0, peak=hs[j]/H, Ub=U[j], push=-F[k].min(), pull=F[k].max(), sa=100*np.abs(np.array(sa)[k]).max(), sb=100*np.abs(np.array(sb)[k]).max(), da=1000*a0*np.abs(np.array(sa)[k]).max(), db=1000*b0*np.abs(np.array(sb)[k]).max())
if __name__ == "__main__":
    d, E = .003, 30e9; EA = E*math.pi*d*d/4; EI = E*math.pi*d**4/64
    for deg in (10, 20, 30, 40, 45, 50):
        r = run(deg, EA); print(f"ねじれ{deg}° 段{r['H']*100:.1f}cm 斜めの棒 {r['a0']*100:.1f}/{r['b0']*100:.1f}cm ｜ 途中で要る伸び縮み {r['sa']:.1f}%/{r['sb']:.1f}% ＝ {r['da']:.2f}/{r['db']:.2f}mm ｜ 山の位置 高さの{r['peak']*100:.0f}% ｜ 骨のまま：伸ばす力 {r['pull']:.0f}N、伸びた形を押しつぶす力 {r['push']:.0f}N")
    r = run(10, EA); print("曲がって逃げる力（1本、両端が回る棒）", [round(math.pi**2*EI/l**2) for l in (r['a0'], r['b0'])], "N")
    for F in (30, 50, 100): s = F/r['pull']; q = run(10, EA, s); print(f"伸ばす力を{F}Nにするには硬さ {s:.2e} 倍（1本 {EA*s/r['a0']/1000:.1f} N/mm）→ 押しつぶす力 {q['push']:.0f}N")
