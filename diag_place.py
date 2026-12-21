"""探索（事前登録なし）：棒を「いつものつり革の位置」「車両の真ん中」「ドア付近」のどこに付けるか。揺れは計算しない。"""
import math, random, statistics as S, sys
from multiprocessing import Pool
import car_dyn as d
import confirm_tako_feet as tf
from diag_pattern import chunks, length, zig, hl, M, L

STRAPS = [f for f in tf.B0.facs if f.kind == "strap"]
REST = [f for f in tf.B0.facs if f.kind != "strap"]
Y1, Y2 = sorted({round(f.a[1], 3) for f in STRAPS})[0], sorted({round(f.a[1], 3) for f in STRAPS})[-1]
D = d.DOORS


def shift(polys: list, dy: float) -> list:
    return [[(x, y+dy) for x, y in p] for p in polys]


def ring(r: float) -> list:
    return [[(q + r*math.cos(2*math.pi*i/24), M + r*math.sin(2*math.pi*i/24)) for i in range(25)] for q in D]


def cross(r: float) -> list:
    return [p for q in D for p in ([(q-r, M), (q+r, M)], [(q, M-r), (q, M+r)])]


def xs(r: float) -> list:
    return [p for q in D for p in ([(q-r, M-r), (q+r, M+r)], [(q-r, M+r), (q+r, M-r)])]


def side(r: float) -> list:
    """ドアからドアへ、車両を横切る棒。"""
    return [[(q, M-r), (q, M+r)] for q in D]


def door_line(half: float) -> list:
    return [[(q-half, M), (q+half, M)] for q in D]


def between() -> list:
    e = [0.0] + [v for q in D for v in (q-.65, q+.65)] + [L]
    return [[(e[i], M), (e[i+1], M)] for i in range(0, len(e), 2)]


usual = [hl(Y1), hl(Y2)]
uz = shift(zig(.1, .5), Y1-M) + shift(zig(.1, .5), Y2-M)
Z = zig(.2, .5)
# 名前: (つり革を残すか, 足す棒)
CASES = {
    "今の車両": (True, []),
    "A いつもの位置だけ：つり革を棒に替える": (False, usual),
    "A' いつもの位置だけ：ジグザグの棒に替える": (False, uz),
    "B 真ん中だけ足す：まっすぐ": (True, [hl(M)]),
    "B' 真ん中だけ足す：ジグザグ": (True, Z),
    "C ドア付近だけ足す：前後の棒1.3m": (True, door_line(.65)),
    "C ドア付近だけ足す：前後の棒2.6m": (True, door_line(1.3)),
    "C ドア付近だけ足す：横切る棒1.2m": (True, side(.6)),
    "C ドア付近だけ足す：十字（±65cm）": (True, cross(.65)),
    "C ドア付近だけ足す：ななめ十字（±45cm）": (True, xs(.45)),
    "C ドア付近だけ足す：輪（半径40cm）": (True, ring(.4)),
    "C ドア付近だけ足す：輪（半径65cm）": (True, ring(.65)),
    "D 真ん中（座席の間だけ）＋ドアは輪（40cm）": (True, between() + ring(.4)),
    "D 真ん中（座席の間だけ）＋ドアは輪（65cm）": (True, between() + ring(.65)),
    "D 真ん中を通す＋ドアに横切る棒": (True, [hl(M)] + side(.6)),
    "D 真ん中を通す＋ドアは輪（40cm）": (True, [hl(M)] + ring(.4)),
    "E 3列とも棒（つり革なし）：まっすぐ": (False, usual + [hl(M)]),
    "E 3列とも棒（つり革なし）：ジグザグ": (False, uz + Z),
}
FACS = {k: (STRAPS if keep else []) + REST + chunks(v) for k, (keep, v) in CASES.items()}
RATES = (1.25, 1.5, 1.75)


def job(a: tuple) -> tuple:
    r, s = a
    sys.setrecursionlimit(20000)
    rng = random.Random(s)
    pos = d.board(round(r*d.CAP) - d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    door = [min(abs(p[0]-q) for q in D) < .65 for p in pos]
    res = {}
    for k, f in FACS.items():
        h = d.match(pos, f)
        res[k] = (sum(v < 0 for v in h), sum(v < 0 and q for v, q in zip(h, door)))
    return r, res


if __name__ == "__main__":
    print(f"つり革 {len(STRAPS)}本（y={Y1}, {Y2}）")
    with Pool(2) as pool:
        out = pool.map(job, [(r, s) for r in RATES for s in range(62000, 62040)], chunksize=2)
    print("つかまれない人（かっこ内はドアの前の人）  40通りの平均")
    for k, (keep, v) in CASES.items():
        t = [(S.mean(q[1][k][0] for q in out if q[0] == r), S.mean(q[1][k][1] for q in out if q[0] == r)) for r in RATES]
        print(f"  足す棒 {length(v):5.1f} m  " + "  ".join(f"{round(r*d.CAP)}人: {a:5.1f}（{b:4.1f}）" for r, (a, b) in zip(RATES, t)) + f"  {k}")
