"""PREREGISTER_rack.md の AIR5。実行: python -X utf8 -u confirm_rack.py（止まったら同じ命令で続きから）"""
import json, sys
import numpy as np
from confirm_air import HERE, SENS
from cabin import Par, run, summary
import resume_pool


def job(a) -> dict:
    d, s, v = a
    r = run(Par(design=d, seed=s, **v))
    return {**summary(r), "rows": r["rows"]}


JOBS = [["NOW", 9100, {}]] + [[d, s, {}] for s in SENS for d in ("RACK", "RACK70")]
NAME = {"NOW": "今", "FACE_OFF": "顔の近く（1人ずつ）", "RACK": "荷棚の下（外気だけ）", "RACK70": "荷棚の下（風の7割）"}

if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"RESULTS_rack_part.jsonl"))
    if out is None:
        sys.exit()
    old = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}
    new = {json.dumps(a): o for a, o in zip(JOBS, out)}; k0 = json.dumps(JOBS[0])
    print("今の形は前と同じ:", new[k0]["others"] == old[k0]["others"])
    res = {**old, **new}; rng = np.random.default_rng(1)
    g = lambda d, k: np.array([res[json.dumps([d, s, {}])][k] for s in SENS])
    for d in NAME:
        print(f"{NAME[d]:14s} 息 {g(d,'others').mean():5.0f}  真ん中 {g(d,'mid').mean():5.0f}  一番多い人 {g(d,'worst').mean():5.0f}  座る人 {g(d,'sit_others').mean():5.0f}  顔の気温 {g(d,'temp').mean():.1f}  顔の風 {g(d,'speed').mean():.3f} m/s  釣り合い {g(d,'bal').mean():.3f}")
    for k in ("others", "mid", "sit_others"):
        for a, b in (("RACK", "NOW"), ("RACK70", "NOW"), ("FACE_OFF", "NOW"), ("RACK", "FACE_OFF"), ("RACK70", "FACE_OFF")):
            x, y = g(a, k), g(b, k); q = np.percentile(np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100, [2.5, 97.5])
            print(f"{k:10s} {NAME[a]} − {NAME[b]}: {100*(x.mean()/y.mean()-1):+.1f}%（{q[0]:+.1f}〜{q[1]:+.1f}）")
    for d in ("RACK", "RACK70"):
        sp = [r["speed"] for s in SENS for r in new[json.dumps([d, s, {}])]["rows"] if not r["sit"]]
        print(NAME[d], "顔の風が一番強い人", round(max(sp), 2), "m/s")
