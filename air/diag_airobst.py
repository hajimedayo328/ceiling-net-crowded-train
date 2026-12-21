"""探索：持ち手が空気の流れをじゃまするか。今の車両（つり革の抵抗は入れない＝AIR1 の NOW）に、天井の網（NET）または鋼のパイプ（PIPE）の抵抗を足す（obstacle.py）。
風量・吹き出し口・吸い込み口は今と同じ。種は AIR1 の MAIN（9100〜9111）。NOW の値は RESULTS_air.json を使う。"""
import json, sys
import numpy as np
from confirm_air import HERE, MAIN, job
import resume_pool
JOBS = [["NOW", s, {"extra": k}] for k in ("NET", "PIPE") for s in MAIN]
if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"EXPLORE_airobst_part.jsonl"), procs=4)
    if out is None: sys.exit()
    R = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))} | {json.dumps(a): o for a, o in zip(JOBS, out)}
    rng = np.random.default_rng(1); g = lambda v, k: np.array([R[json.dumps(["NOW", s, v])][k] for s in MAIN])
    def diff(v, k):
        x, y = g(v, k), g({}, k); bt = np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100; return (100*(x.mean()/y.mean()-1), *np.percentile(bt, [2.5, 97.5]))
    f = lambda v: f"{v[0]:+.1f}%（{v[1]:+.1f}〜{v[2]:+.1f}）"
    print("ほかの人の息（顔の前、外気との差 ppm）と今との差。12通り")
    for nm, v in (("今（持ち手の抵抗なし）", {}), ("天井の網", {"extra": "NET"}), ("鋼のパイプ", {"extra": "PIPE"})):
        print(f"{nm}：{g(v, 'others').mean():.0f}ppm" + ("" if not v else f" 今との差 {f(diff(v, 'others'))} ｜ 真ん中の人 {f(diff(v, 'mid'))} ｜ 一番悪い人 {f(diff(v, 'worst'))} ｜ 座る人 {f(diff(v, 'sit_others'))}") + f" ｜ 顔の気温 {g(v, 'temp').mean():.2f}℃ 顔の風 {g(v, 'speed').mean():.3f}m/s", flush=True)
