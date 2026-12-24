"""PREREGISTER_start.md の H50（B を足し始める混雑率）。
実行: python -X utf8 -u confirm_start.py [smoke|judge]"""
import json, random, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import confirm_station as st
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

OLD_SEEDS = range(46000, 46020)
NEW_SEEDS = range(46020, 46080)
ALL_SEEDS = range(46000, 46080)
R1, R2 = 1.75, 1.875
N_BOOT = 1000
OUT = "RESULTS_start.json"


def shares(pm: dict, r: float, seeds: list) -> tuple[dict, dict]:
    m = {c: {k: statistics.mean(pm[(c, r, s)][k] for s in seeds) for k in st.KEYS} for c in st.DESIGNS}
    rt = {c: {k: m[c][k] / m["B0"][k] for k in st.KEYS} for c in st.DESIGNS}
    return rt, win_share(rt, st.KEYS)


def margin(pm: dict, r: float, seeds: list) -> float:
    ws = shares(pm, r, seeds)[1]
    return ws["FIRE2L"] - ws["LAT"]


def boot(pm: dict, r: float, seeds: list) -> tuple[float, float, float]:
    rng = random.Random(0)
    v = sorted(margin(pm, r, rng.choices(seeds, k=len(seeds))) for _ in range(N_BOOT))
    return v[24], v[974], sum(x > 0 for x in v) / N_BOOT


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    old = json.load(open(st.OUT, encoding="utf-8"))
    if mode == "smoke":
        pm6 = lambda o: {k: round(v, 6) for k, v in person_means(o, GAP_MAIN).items()}
        stored = {(q[0], q[1], q[2]): q[3] for q in old}
        print("HOLD_STIFF", d.HOLD_STIFF)
        print("H36 の保存値（LAT・175%・種 46000）:", pm6(stored[("LAT", R1, 46000)]), pm6(st.job(("LAT", R1, 46000))[3]))
        for r in (R1, R2, 2.0):                         # 登録外の種 1
            print(f"{r*100:.1f}% 立っている人 {round(r * d.CAP) - d.N_SEATS}", {c: pm6(st.job((c, r, 1))[3]) for c in ("B0", "LAT", "FIRE2L")})
        return
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        jobs = [(c, R1, s) for c in st.DESIGNS for s in NEW_SEEDS] + [(c, R2, s) for c in st.DESIGNS for s in ALL_SEEDS]
        with Pool(4) as pool:
            new = pool.map(st.job, jobs)
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    pm = {(q[0], q[1], q[2]): person_means(q[3], GAP_MAIN) for q in old + [list(q) for q in new]}
    res = {}
    for name, r, ss in (("175% 新60本（判定）", R1, NEW_SEEDS), ("175% 前20本（参考）", R1, OLD_SEEDS),
                        ("175% 全80本（参考）", R1, ALL_SEEDS), ("187.5% 80本（判定）", R2, ALL_SEEDS)):
        ss = list(ss)
        rt, ws = shares(pm, r, ss)
        lo, hi, p = boot(pm, r, ss)
        res[name] = (margin(pm, r, ss), lo)
        print(f"\n=== {name} ===（B0 = 1、1駅分）")
        for c in st.DESIGNS:
            x = rt[c]
            print(f"   {c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  勝ち割合 {ws[c]:5.1%}")
        print(f"   差(FIRE2L-LAT) {res[name][0]:+.3f}  95%区間 {lo:+.3f}〜{hi:+.3f}  FIRE2L が上の割合 {p:.1%}")
    a, b = res["175% 新60本（判定）"], res["187.5% 80本（判定）"]
    hy = {"H50a": a[0] > 0, "H50b": a[1] > 0, "H50c": b[1] > 0, "H50d": b[0] > a[0]}
    print()
    for k, v in hy.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
