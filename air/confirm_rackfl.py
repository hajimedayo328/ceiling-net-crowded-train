"""PREREGISTER_rackfl.md の AIR6。実行: python -X utf8 -u confirm_rackfl.py（止まったら同じ命令で続きから）"""
import json, sys
import numpy as np
from confirm_air import HERE, SENS
from confirm_rack import job
import resume_pool

JOBS = [["RACKFL", s, {}] for s in SENS]

if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"RESULTS_rackfl_part.jsonl"))
    if out is None:
        sys.exit()
    res = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}
    res |= resume_pool.load(HERE/"RESULTS_floor_part.jsonl") | resume_pool.load(HERE/"RESULTS_rack_part.jsonl") | {json.dumps(a): o for a, o in zip(JOBS, out)}
    rng = np.random.default_rng(1); g = lambda d, k: np.array([res[json.dumps([d, s, {}])][k] for s in SENS])
    for d in ("NOW", "RACK", "RACK70", "RACKFL"):
        foot = f"{(g(d,'temp')-g(d,'t_foot')).mean():.1f}℃"
        print(f"{d:7s} 息 {g(d,'others').mean():5.0f}  真ん中 {g(d,'mid').mean():5.0f}  座る人 {g(d,'sit_others').mean():5.0f}  顔の風 {g(d,'speed').mean():.3f}  顔−足 {foot}  釣り合い {g(d,'bal').mean():.3f}")
    for k in ("others", "mid", "sit_others"):
        for b in ("NOW", "RACK70", "RACK"):
            x, y = g("RACKFL", k), g(b, k); q = np.percentile(np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100, [2.5, 97.5])
            print(f"{k:10s} RACKFL − {b}: {100*(x.mean()/y.mean()-1):+.1f}%（{q[0]:+.1f}〜{q[1]:+.1f}）")
