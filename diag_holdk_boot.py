"""H49 の後付け確認：175% の FIRE2L 対 LAT の差は種のぶれより大きいか。
種20本を組のまま引き直す（1000回、全部の形で同じ種の組を使う）。新しいシミュレーションは回さない。"""
import json, random, statistics
import confirm_station as st
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

N_BOOT = 1000
R = 1.75


def main() -> None:
    load = lambda p: json.load(open(p, encoding="utf-8"))
    res = [[1.4] + q for q in load(st.OUT)] + load("RESULTS_holdk.json") + load("RESULTS_holdk2.json")
    pm = {(q[0], q[1], q[3]): person_means(q[4], GAP_MAIN) for q in res if q[2] == R}
    seeds = list(st.SEEDS)

    def share(h: float, ss: list) -> float:
        m = {c: {k: statistics.mean(pm[(h, c, s)][k] for s in ss) for k in st.KEYS} for c in st.DESIGNS}
        ws = win_share({c: {k: m[c][k] / m["B0"][k] for k in st.KEYS} for c in st.DESIGNS}, st.KEYS)
        return ws["FIRE2L"] - ws["LAT"]

    rng = random.Random(0)
    draws = [rng.choices(seeds, k=len(seeds)) for _ in range(N_BOOT)]
    for h in (1.2, 1.4, 2.0, 2.5, 3.0):
        v = sorted(share(h, ss) for ss in draws)
        print(f"{h}: 差(FIRE2L-LAT) {share(h, seeds):+.3f}  95%区間 {v[24]:+.3f}〜{v[974]:+.3f}  FIRE2L が上の割合 {sum(x > 0 for x in v)/N_BOOT:.1%}")


if __name__ == "__main__":
    main()
