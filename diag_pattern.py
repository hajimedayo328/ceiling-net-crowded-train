"""探索（事前登録なし）：天井の棒の模様くらべ。棒は30cmごとに1人。揺れは計算しない。立つ位置は今の車両と同じ。"""
import bisect, math, random, statistics as S, sys
from multiprocessing import Pool
import car_dyn as d
import confirm_tako_feet as tf

L, M, PITCH = d.CAR_L, d.CAR_W/2, 0.30
LO, HI = 0.55, d.CAR_W-0.55          # 座席の前の線の少し内側まで


def chunks(polys: list) -> list:
    """折れ線を30cmずつに切り、それぞれ1人がつかめる棒にする。"""
    out = []
    for p in polys:
        acc = [0.0]
        for a, b in zip(p, p[1:]):
            acc.append(acc[-1] + math.dist(a, b))

        def at(t: float) -> tuple:
            k = min(max(bisect.bisect_right(acc, t) - 1, 0), len(p) - 2)
            u = (t - acc[k])/(acc[k+1] - acc[k])
            return (p[k][0] + (p[k+1][0]-p[k][0])*u, p[k][1] + (p[k+1][1]-p[k][1])*u)
        n = max(1, int(acc[-1]/PITCH + 1e-9))        # 曲がり角をまたいでも、棒に沿って30cmに1人
        out += [d.Fac("bar", 1, at(acc[-1]*i/n), at(acc[-1]*(i+1)/n), d.BAR_REACH) for i in range(n)]
    return out


def length(polys: list) -> float:
    return sum(math.dist(a, b) for p in polys for a, b in zip(p, p[1:]))


def zig(amp: float, half: float) -> list:
    n = round(L/half)
    return [[(L*i/n, M + (amp if i % 2 else -amp)) for i in range(n+1)]]


def wave(amp: float, period: float, phase: float = 0.0) -> list:
    n = 130
    return [[(L*i/n, M + amp*math.cos(2*math.pi*(L*i/n)/period + phase)) for i in range(n+1)]]


def square(amp: float, half: float) -> list:
    n = round(L/half); p = []
    for i in range(n):
        y = M + (amp if i % 2 else -amp)
        p += [(L*i/n, y), (L*(i+1)/n, y)]
    return [p]


def ladder(amp: float, step: float) -> list:
    n = round(L/step)
    return [[(0.0, M), (L, M)]] + [[(L*(i+.5)/n, M-amp), (L*(i+.5)/n, M+amp)] for i in range(n)]


def honey(s: float) -> list:
    """六角形を1列につなげた形（2本のジグザグ＋つなぎ）。"""
    w = math.sqrt(3)*s; n = round(L/w); w = L/n; up, dn, j = [], [], []
    for i in range(2*n+1):
        x, peak = i*w/2, i % 2
        up.append((x, M + s/2 + (s/2 if peak else 0))); dn.append((x, M - s/2 - (s/2 if peak else 0)))
        if not peak:
            j.append([(x, M-s/2), (x, M+s/2)])
    return [up, dn] + j


def braid(amp: float, half: float) -> list:
    """鎖型（ジグザグ2本を交差させたひし形）。"""
    a = zig(amp, half)[0]
    return [a, [(x, 2*M-y) for x, y in a]]


hl = lambda y: [(0.0, y), (L, y)]
SHAPES = {
    "今の車両": [], "直線1本": [hl(M)], "直線2本（間隔40cm）": [hl(M-.2), hl(M+.2)], "直線2本（間隔60cm）": [hl(M-.3), hl(M+.3)],
    "ゆるいジグザグ（±20cm）": zig(.2, 1.0), "ジグザグ（±40cm、1mごと）": zig(.4, 1.0), "ジグザグ（±40cm、50cmごと）": zig(.4, .5), "大きいジグザグ（±70cm、1mごと）": zig(.7, 1.0),
    "ゆるいジグザグ（±20cm、50cmごと）": zig(.2, .5), "ジグザグ（±30cm、50cmごと）": zig(.3, .5), "ゆるいジグザグ（±10cm、50cmごと）": zig(.1, .5), "直線1本＋ドア前だけ2本": [hl(M)] + [[(q-.65, M-.3), (q+.65, M-.3)] for q in d.DOORS] + [[(q-.65, M+.3), (q+.65, M+.3)] for q in d.DOORS],
    "波（±30cm、2m）": wave(.3, 2.0), "波（±50cm、ドアに合わせ4.9m）": wave(.5, 4.9), "四角い波（±30cm、60cmごと）": square(.3, .6),
    "背骨＋横棒（±40cm、1mごと）": ladder(.4, 1.0), "背骨＋横棒（±60cm、50cmごと）": ladder(.6, .5),
    "ハチの巣（一辺40cm）": honey(.4), "ひし形の鎖（±30cm、60cmごと）": braid(.3, .6),
}
FACS = {k: chunks(v) for k, v in SHAPES.items()}
RATES = (1.25, 1.5, 1.75)


def job(a: tuple) -> tuple:
    r, s = a
    sys.setrecursionlimit(20000)
    n = round(r*d.CAP) - d.N_SEATS
    rng = random.Random(s)
    pos = d.board(n, rng, tf.B0); d.relax(pos, tf.B0)
    res = {k: sum(h < 0 for h in d.match(pos, list(tf.B0.facs) + f)) for k, f in FACS.items()}
    hold = d.match(pos, list(tf.B0.facs))
    return r, res, [(p[0], p[1]) for p, h in zip(pos, hold) if h < 0]


if __name__ == "__main__":
    seeds = range(61000, 61000 + (int(sys.argv[1]) if len(sys.argv) > 1 else 24))
    with Pool(2) as pool:                                # 空気の計算が動いているので2つだけ使う
        out = pool.map(job, [(r, s) for r in RATES for s in seeds], chunksize=2)
    base = {r: S.mean(q[1]["今の車両"] for q in out if q[0] == r) for r in RATES}
    print(f"つかまれない人（{len(seeds)}通りの平均）   棒の長さ   " + "  ".join(f"{round(r*d.CAP)}人" for r in RATES) + "   1mあたり減る人数(312人)")
    for k, v in SHAPES.items():
        m = [S.mean(q[1][k] for q in out if q[0] == r) for r in RATES]
        ln = length(v)
        print(f"  {ln:5.1f} m  " + "  ".join(f"{x:5.1f}" for x in m) + (f"   {(base[1.75]-m[2])/ln:4.2f}" if ln else "       ") + f"  {k}（{len(FACS[k])}人分）")
    pts = [p for q in out if q[0] == 1.5 for p in q[2]]
    print("\n今つかまれない人の位置（267人）：横方向 10cmごとの割合")
    for i in range(5, 23):
        c = sum(i*.1 <= y < (i+1)*.1 for _, y in pts)/len(pts)
        print(f"  y {i*.1:.1f}m {c*100:5.1f}% " + "#"*round(c*200))
    dd = [min(abs(x-q) for q in d.DOORS) for x, _ in pts]
    print("ドアの中心から0.65m以内", round(100*sum(v < .65 for v in dd)/len(dd)), "%  0.65〜1.3m", round(100*sum(.65 <= v < 1.3 for v in dd)/len(dd)), "%  それより奥", round(100*sum(v >= 1.3 for v in dd)/len(dd)), "%")
