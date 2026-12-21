"""PREREGISTER_floor.md の AIR2。実行: python -X utf8 -u confirm_floor.py（止まったら同じ命令で続きから）"""
import json, sys
import numpy as np
from confirm_air import HERE, MAIN, SENS, job
import resume_pool

NEW = ("FLOOR30", "FLOOR70", "FLOOR_FRESH")
NUS = ({}, {"nu": 0.75e-3}, {"nu": 3e-3})
# NOW は足元の気温を出し直すために本番の種だけもう一度回す（息の値は AIR1 と同じになるはず）
JOBS = [[d, s, {}] for s in MAIN for d in ("NOW", *NEW)] + [[d, s, v] for v in NUS[1:] for s in SENS for d in NEW[1:]]

if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"RESULTS_floor_part.jsonl"))
    if out is None:
        sys.exit()
    old = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}
    new = {json.dumps(a): o for a, o in zip(JOBS, out)}
    print("NOW が AIR1 と同じ:", all(new[json.dumps(["NOW", s, {}])]["others"] == old[json.dumps(["NOW", s, {}])]["others"] for s in MAIN))
    res = {**new, **old}; rng = np.random.default_rng(1)
    def diff(a, b, v, seeds, k="others"):
        g = lambda d: np.array([res[json.dumps([d, s, v])][k] for s in seeds])
        x, y = g(a), g(b); bt = np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100
        return x.mean(), 100*(x.mean()/y.mean()-1), *np.percentile(bt, [2.5, 97.5])
    R = {}
    for v in NUS:
        seeds = SENS if v else MAIN
        for a, b in ((("FLOOR30", "NOW"),) if not v else ()) + (("FLOOR70", "NOW"), ("FLOOR_FRESH", "NOW"), ("FACE_OFF", "NOW"), ("FACE_OFF", "FLOOR70"), ("FACE_OFF", "FLOOR_FRESH")):
            m, p, lo, hi = R[a, b, str(v)] = diff(a, b, v, seeds)
            print(f"{v or '本番'}  {a:11s} {m:6.0f} ppm  {b} との差 {p:+.1f}%（{lo:+.1f}〜{hi:+.1f}）")
    tg = {d: np.mean([new[json.dumps([d, s, {}])]["temp"] - new[json.dumps([d, s, {}])]["t_foot"] for s in MAIN]) for d in ("NOW", *NEW)}
    print("口の高さ − 足元の気温", {k: round(float(x), 1) for k, x in tg.items()})
    z = str({}); ok = {"F1": R["FLOOR70", "NOW", z][1] <= -10 and R["FLOOR70", "NOW", z][3] < 0, "F2": abs(R["FLOOR30", "NOW", z][1]) <= 10,
        "F3": R["FACE_OFF", "FLOOR70", z][3] < 0, "F4": R["FACE_OFF", "FLOOR_FRESH", z][3] < 0, "F5": tg["FLOOR70"] - tg["NOW"] >= 2,
        "F6": all(R["FACE_OFF", b, str(v)][1] < 0 for v in NUS[1:] for b in ("FLOOR70", "FLOOR_FRESH"))}
    for k, x in ok.items(): print(k, "当たり" if x else "外れ")
