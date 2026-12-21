"""探索（事前登録なし）：1人分の計算。つり革（揺れる）と固定の棒で、手・足・体のずれがどう変わるか。周りの人との接触は無し。
床と一緒に動く座標で M x'' + C x' + K_FOOT x + F_hand(x) = -M a(t)。腕のばね K_ARM と支えのばねは直列。"""
import math
import car_dyn as d
M, KF, KARM = d.M, d.K_A, d.K_A*(d.HOLD_STIFF-1)
C = 2*0.3*math.sqrt(KF*M)            # 足の減衰比0.3は仮定
DT = 0.0005


def ser(a, b):
    return a*b/(a+b)


def soft_then_stop(gap):
    """gap までは柔らかく、超えると腕のばねだけの硬さになる（電気なしのストッパー）。"""
    ks = ser(KARM, 100/0.275)
    return lambda x: ks*x if abs(x) <= gap else math.copysign(ks*gap + KARM*(abs(x)-gap), x)


GRIPS = {
    "つかまらない": lambda x: 0.0,
    "固定の棒": lambda x: KARM*x,
    "つり革27.5cm・軽く持つ30N": lambda x: ser(KARM, 30/0.275)*x,
    "つり革27.5cm・しっかり100N": lambda x: ser(KARM, 100/0.275)*x,
    "遊び1cmのあと止まる": soft_then_stop(0.01),
    "遊び2cmのあと止まる": soft_then_stop(0.02),
}


def run(acc, grip, T):
    x = v = 0.0; hand = foot = big = 0.0
    for i in range(int(T/DT)):
        t = i*DT; f = grip(x)
        v += DT*(-acc(t) - (C*v + KF*x + f)/M); x += DT*v
        if t > T/2 or T < 8:
            hand, foot, big = max(hand, abs(f)), max(foot, abs(KF*x + C*v)), max(big, abs(x))
    return hand, foot, big*100


def shake(amp, hz):
    return lambda t: amp*math.sin(2*math.pi*hz*t)


CASES = {f"小さな揺れ {h}Hz・0.2m/s2": (shake(0.2, h), 20) for h in (0.5, 1, 2, 4)}
CASES["ブレーキ 1.3m/s2（1秒で立ち上がる）"] = (lambda t: 1.3*min(t, 1.0), 6)
CASES["急ブレーキ 2.5m/s2（0.5秒で立ち上がる）"] = (lambda t: 2.5*min(t/0.5, 1.0), 6)
if __name__ == "__main__":
    print(f"腕のばね {KARM:.0f} N/m、つり革の横の硬さ 30N:{30/0.275:.0f} 100N:{100/0.275:.0f} N/m")
    for c, (a, T) in CASES.items():
        print(c)
        for g, f in GRIPS.items():
            print("   手 {:6.1f} N  足 {:6.1f} N  体のずれ {:5.2f} cm".format(*run(a, f, T)), g)
