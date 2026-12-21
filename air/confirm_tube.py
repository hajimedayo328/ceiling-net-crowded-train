"""PREREGISTER_tube.md の AIR3。実行: python -X utf8 -u confirm_tube.py（止まったら同じ命令で続きから）"""
import json, sys
import numpy as np
from confirm_air import HERE, MAIN, job
import resume_pool
JOBS = [["NOW", 9100, {}]] + [[d, s, {}] for s in MAIN for d in ("TUBE_OUT", "TUBE_IN")]
if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"RESULTS_tube_part.jsonl"), procs=3)
    if out is None: sys.exit()
    R = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}
    k0 = json.dumps(["NOW", 9100, {}]); print("NOW が AIR1 と同じ:", out[0]["others"] == R[k0]["others"])
    R |= {json.dumps(a): o for a, o in zip(JOBS[1:], out[1:])}; rng = np.random.default_rng(1)
    g = lambda d, k: np.array([R[json.dumps([d, s, {}])][k] for s in MAIN])
    def diff(a, b, k="others"):
        x, y = g(a, k), g(b, k); bt = np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100; return (100*(x.mean()/y.mean()-1), *np.percentile(bt, [2.5, 97.5]))
    f = lambda v: f"{v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）"
    for d in ("NOW", "TOP", "GRIP_DOWN", "TUBE_OUT", "TUBE_IN", "FACE_OFF"):
        print(f"{d:9s} ほかの人の息 {g(d,'others').mean():5.0f} ppm 今との差 {f(diff(d, 'NOW'))} ｜ 真ん中の人 {f(diff(d, 'NOW', 'mid'))} ｜ 一番悪い人 {f(diff(d, 'NOW', 'worst'))} ｜ 座る人 {f(diff(d, 'NOW', 'sit_others'))} ｜ 顔の気温 {g(d,'temp').mean():.2f} 風 {g(d,'speed').mean():.3f} 収支 {g(d,'bal').mean():.3f}")
    a, b, c = diff("TUBE_OUT", "NOW"), diff("TUBE_IN", "NOW"), diff("TUBE_IN", "TUBE_OUT"); print("TUBE_IN−TUBE_OUT", f(c))
    for k, v in {"V1": a[0] <= -10 and a[2] < 0, "V2": b[0] <= -10 and b[2] < 0, "V3": c[2] < 0}.items(): print(k, "当たり" if v else "外れ")
