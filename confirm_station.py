"""PREREGISTER_station.md の H36（1駅分：発車・カーブ・ブレーキ）。
実行: python -X utf8 -u confirm_station.py [smoke|judge]"""
import functools, json, statistics, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sim_dir as sd
import confirm_bio2 as b2
import confirm_fire2 as f2
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

PROFILE = (
    {"name": "発車", "dir": (-1.0, 0.0), "mag": 0.83, "up": 1.0, "hold": 4.0, "down": 1.0, "after": 1.5, "gap": 1.0},
    {"name": "カーブ", "dir": (0.0, 1.0), "mag": 0.6, "up": 2.0, "hold": 4.0, "down": 2.0, "after": 1.5, "gap": 1.0},
    {"name": "ブレーキ", "dir": (1.0, 0.0), "mag": 1.3, "up": 0.5, "hold": 2.5, "down": 0.5, "after": 1.5, "gap": 1.0},
)
EV_NAMES = tuple(e["name"] for e in PROFILE)
if not hasattr(sd, "_simulate_one"):            # 各形の job が呼ぶ sd.simulate に、揺れの並びを足す
    sd._simulate_one = sd.simulate
    sd.simulate = functools.partial(sd._simulate_one, profile=PROFILE)

SEEDS = range(46000, 46020); RATES = (1.25, 1.5, 1.75, 2.0)
DESIGNS = ("B0", "HAND", "TAKO_G", "LAT", "FIRE2", "FIRE2L")
KEYS = ("near", "press", "brace")
OUT = "RESULTS_station.json"


def job(a):
    c, r, seed = a
    out = (f2.job if c in ("FIRE2", "FIRE2L") else b2.job)((c, r, seed))[3]
    return c, r, seed, out


def ev_means(out: dict, e: int) -> dict:
    """揺れ e だけの一人ずつの平均（身構えは揺れによらない）。"""
    q = out["pp"]["ev"][e]
    return {"near": statistics.mean(q["near"][GAP_MAIN]), "press": statistics.mean(q["press"]),
            "brace": 1 - statistics.mean(out["pp"]["held"])}


def ratios(res: list, r: float, e: int | None = None) -> tuple[dict, dict]:
    f = (lambda o: person_means(o, GAP_MAIN)) if e is None else (lambda o: ev_means(o, e))
    mean = {c: {k: statistics.mean(f(q[3])[k] for q in res if q[0] == c and q[1] == r) for k in KEYS} for c in DESIGNS}
    return {c: {k: mean[c][k] / mean["B0"][k] for k in KEYS} for c in DESIGNS}, mean


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "smoke":
        for c in ("B0", "HAND", "FIRE2"):
            o = job((c, 1.25, 1))[3]
            print(c, {k: round(v, 3) for k, v in person_means(o, GAP_MAIN).items()},
                  "揺れごとの押される力", [round(ev_means(o, e)["press"], 1) for e in range(len(PROFILE))])
        return
    if mode == "judge":
        res = json.load(open(OUT, encoding="utf-8"))
    else:
        with Pool(4) as pool:
            res = pool.map(job, [(c, r, s) for c in DESIGNS for r in RATES for s in SEEDS])
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    stb = lambda c, r: statistics.mean(q[3]["stumble"] for q in res if q[0] == c and q[1] == r)
    rt, s3, ev = {}, {}, {}
    for r in RATES:
        rt[r], _ = ratios(res, r)
        s3[r] = win_share(rt[r], KEYS)
        ev[r] = [ratios(res, r, e) for e in range(len(PROFILE))]
        print(f"\n=== {r*100:.0f}% ===（B0 = 1、1駅分）")
        for c in DESIGNS:
            x = rt[r][c]
            print(f"{c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  よろけ {stb(c, r):5.1%}")
        print("勝ち割合 3つ: " + "  ".join(f"{c} {s3[r][c]:5.1%}" for c in DESIGNS))
        for e, name in enumerate(EV_NAMES):
            er, em = ev[r][e]
            ws = win_share(er, KEYS)
            print(f"  [{name}] 押される力 B0 {em['B0']['press']:.1f} N / 近さ B0 {em['B0']['near']:.2f} 人")
            print("    押される力比 " + "  ".join(f"{c} {er[c]['press']:.2f}" for c in DESIGNS))
            print("    近さ比       " + "  ".join(f"{c} {er[c]['near']:.2f}" for c in DESIGNS))
            print("    勝ち割合     " + "  ".join(f"{c} {ws[c]:5.1%}" for c in DESIGNS))
    b0_150 = {e: ev[1.5][e][1]["B0"]["press"] for e in range(len(PROFILE))}
    top = lambda r: max(s3[r], key=s3[r].get)
    h = {"H36a": top(1.25) in ("HAND", "LAT") and top(1.5) in ("HAND", "LAT"),
         "H36b": top(2.0) == "FIRE2L",
         "H36c": top(1.75) == "FIRE2L",
         "H36d": max(b0_150, key=b0_150.get) == EV_NAMES.index("ブレーキ"),
         "H36e": ev[1.25][1][0]["FIRE2"]["press"] >= 1.3 * ev[1.25][1][0]["HAND"]["press"],
         "H36f": all(rt[r]["TAKO_G"]["press"] > rt[r]["HAND"]["press"] for r in RATES)}
    print()
    for k, v in h.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
