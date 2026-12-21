"""探索（事前登録なし）：通路の真ん中に、天井から横一線の棒を足すと、つかまれない人は何人残るか。揺れは計算しない。
立つ位置は今の車両と同じ（棒があっても人は動かない）。"""
import random, statistics as S, sys, time
import car_dyn as d
import confirm_tako_feet as tf

L, Y = d.CAR_L, d.CAR_W/2
DOOR = [(x-d.DOOR_HALF, x+d.DOOR_HALF) for x in d.DOORS]


def line(x0: float, x1: float, y: float, pitch: float, reach: float = d.BAR_REACH) -> d.Fac:
    return d.Fac("bar", max(1, int((x1-x0)/pitch + 1e-9)), (x0, y), (x1, y), reach)


def between_doors(pitch: float) -> list:
    """ドアの前は空ける。"""
    xs = [0.0] + [e for a in DOOR for e in a] + [L]
    return [line(xs[i], xs[i+1], Y, pitch) for i in range(0, len(xs), 2)]


SHAPES = {
    "今の車両": [],
    "横一線・45cmに1人": [line(0, L, Y, .45)],
    "横一線・30cmに1人": [line(0, L, Y, .30)],
    "横一線・22.5cmに1人（両側45cmずつ）": [line(0, L, Y, .225)],
    "横一線・30cm・ドア前は無し": between_doors(.30),
    "横一線・30cm・届く幅25cm": [line(0, L, Y, .30, .25)],
    "2本線（y=1.2と1.6）・45cm": [line(0, L, 1.2, .45), line(0, L, 1.6, .45)],
}

if __name__ == "__main__":
    n_seed = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    sys.setrecursionlimit(20000)
    for r in (1.25, 1.5, 1.75, 2.0):
        n = round(r*d.CAP) - d.N_SEATS
        acc = {k: [] for k in SHAPES}
        for s in range(60000, 60000+n_seed):
            rng = random.Random(s)
            pos = d.board(n, rng, tf.B0); d.relax(pos, tf.B0)
            for k, f in SHAPES.items():
                acc[k].append(sum(h < 0 for h in d.match(pos, list(tf.B0.facs) + f))/n)
        print(f"\n{n+54}人/両（立つ人 {n}人、{n_seed}通り）", flush=True)
        for k, v in acc.items():
            print(f"  つかまれない {S.mean(v)*100:5.1f}% ＝ {S.mean(v)*n:5.1f}人  最悪の回 {max(v)*n:3.0f}人  {k}（持てる数 {sum(f.cap for f in SHAPES[k])}）", flush=True)
