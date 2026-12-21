"""PREREGISTER_body.md の H40（体の大きさが違う国で、ホタルを点け始める混雑率）。
実行: python -X utf8 -u confirm_body.py [smoke|judge]"""
import json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import car_dyn as d
import confirm_bio2 as b2
import confirm_fire2 as f2
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

R0, M0, KA0 = d.R, d.M, d.K_A
SCALES = (0.9, 1.0, 1.1)
SEEDS = range(49000, 49020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "LAT", "FIRE2L")
KEYS = ("near", "press", "brace")
OUT = "RESULTS_body.json"
OVERPACKED = {(1.1, 2.0)}                  # 試し回しで床に入りきらない（押される力 約890 N）と分かった組。点け始めの判定から外す


def set_body(s: float) -> None:
    """体の半径・体重・踏ん張りの硬さを倍率 s に合わせる（このプロセスの中だけ）。"""
    d.R, d.M, d.K_A = R0 * s, M0 * s * s, KA0 * s * s


def job(a: tuple) -> tuple:
    c, r, s, seed = a
    set_body(s)
    try:
        out = (f2.job if c == "FIRE2L" else b2.job)((c, r, seed))[3]
    finally:
        set_body(1.0)
    return c, r, s, seed, out


def table(res: list, r: float, s: float) -> tuple[dict, dict, dict]:
    mean = {c: {k: statistics.mean(person_means(q[4], GAP_MAIN)[k] for q in res if q[:3] == [c, r, s] or q[:3] == (c, r, s))
                for k in KEYS} for c in DESIGNS}
    rt = {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in DESIGNS}
    return rt, win_share(rt, KEYS), mean


def unheld(res: list, r: float, s: float) -> float:
    return statistics.mean(q[4]["unheld"] for q in res if q[0] == "B0" and q[1] == r and q[2] == s)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":                     # 登録外の種 1。s=1.0 が H35 の job と一致するか、s=1.1・200% でめり込みが無いか
        ref = f2.job(("FIRE2L", 1.75, 1))[3]
        o = job(("FIRE2L", 1.75, 1.0, 1))[4]
        print("s=1.0 の FIRE2L が H35 の job と一致:", json.dumps(o, sort_keys=True) == json.dumps(ref, sort_keys=True))
        for s in SCALES:
            for c in ("B0", "FIRE2L"):
                o = job((c, 2.0, s, 1))[4]
                print(f"s={s} 200% {c}", {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()},
                      "つかまれない", round(o["unheld"], 3), "押される力上位10%", round(o["press_top10"], 1))
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s, sd) for s in SCALES for c in DESIGNS for r in RATES for sd in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    top = {}
    for s in SCALES:
        print(f"\n##### 体の大きさ s={s}（R={R0*s:.3f} m、体重 {M0*s*s:.0f} kg）#####")
        for r in RATES:
            rt, ws, mean = table(res, r, s)
            top[(s, r)] = max(ws, key=ws.get)
            print(f"{r*100:.0f}%  一番 {top[(s, r)]:6s}  " + "  ".join(f"{c} {ws[c]:5.1%}" for c in DESIGNS)
                  + f"  | B0 つかまれない {unheld(res, r, s):.3f}  B0 押される力 {mean['B0']['press']:.1f} N"
                  + "  押される力比 " + " ".join(f"{c} {rt[c]['press']:.3f}" for c in DESIGNS[1:])
                  + "  近さ比 FIRE2L " + f"{rt['FIRE2L']['near']:.3f}")
    h = {"H40a": all(top[(1.0, r)] in ("HAND", "LAT") for r in (1.25, 1.5)) and all(top[(1.0, r)] == "FIRE2L" for r in (1.75, 2.0)),
         "H40b": top[(1.1, 1.5)] == "FIRE2L",
         "H40c": top[(0.9, 1.75)] != "FIRE2L",
         "H40d": unheld(res, 1.5, 1.1) >= 1.2 * unheld(res, 1.5, 1.0)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")
    print("\nホタルを点け始める混雑率（その上もずっと FIRE2L が一番）")
    for s in SCALES:
        use = [q for q in RATES if (s, q) not in OVERPACKED]
        ok = [r for r in use if all(top[(s, q)] == "FIRE2L" for q in use if q >= r)]
        print(f"s={s}:", f"{min(ok)*100:.0f}%" if ok else "200% までで点けない")


if __name__ == "__main__":
    main()
