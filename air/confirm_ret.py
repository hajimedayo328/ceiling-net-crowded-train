"""PREREGISTER_ret.md の AIR4。実行: python -X utf8 -u confirm_ret.py（止まったら同じ命令で続きから）"""
import json, sys
import numpy as np
from confirm_air import HERE, MAIN, job
import resume_pool

LOW = {"ret": "FLOOR"}
# 天井で吸う形は AIR1 の保存済みの値を使い、種9100だけ回し直して一致を見る
JOBS = [[d, s, v] for s in MAIN for d in ("NOW", "FACE_OFF") for v in (({}, LOW) if s == MAIN[0] else (LOW,))]
NAME = {"NOW{}": "今（天井から・天井で吸う）", "NOW"+str(LOW): "天井から・下で吸う", "FACE_OFF{}": "顔の近くから・天井で吸う", "FACE_OFF"+str(LOW): "顔の近くから・下で吸う"}

if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"RESULTS_ret_part.jsonl"))
    if out is None:
        sys.exit()
    old = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}
    new = {json.dumps(a): o for a, o in zip(JOBS, out)}; res = {**old, **new}
    print("下で吸わない形は前と同じ:", all(new[json.dumps([d, MAIN[0], {}])]["others"] == old[json.dumps([d, MAIN[0], {}])]["others"] for d in ("NOW", "FACE_OFF")))
    g = lambda c, k: np.array([res[json.dumps([c[0], s, c[1]])][k] for s in MAIN])
    rng = np.random.default_rng(1)
    A = [("NOW", {}), ("NOW", LOW), ("FACE_OFF", {}), ("FACE_OFF", LOW)]
    for c in A:
        dT = np.array([o["temp"]-o["t_foot"] for a, o in ((json.loads(k), o) for k, o in new.items()) if a[0] == c[0] and a[2] == c[1]])
        print(f"{NAME[c[0]+str(c[1])]:16s} 息 {g(c,'others').mean():5.0f} ppm  一番多い人 {g(c,'worst').mean():5.0f}  座る人 {g(c,'sit_others').mean():5.0f}  顔の気温 {g(c,'temp').mean():.1f}  顔−足 {dT.mean():.1f}℃（{len(dT)}通り）  顔の風 {g(c,'speed').mean():.3f} m/s  出入りの釣り合い {g(c,'bal').mean():.3f}")
    for a, b in ((1, 0), (2, 0), (3, 0), (3, 2)):
        x, y = g(A[a], "others"), g(A[b], "others")
        q = np.percentile(np.mean(rng.choice(x-y, (10000, len(x))), 1)/y.mean()*100, [2.5, 97.5])
        print(f"{NAME[A[a][0]+str(A[a][1])]} − {NAME[A[b][0]+str(A[b][1])]}: {100*(x.mean()/y.mean()-1):+.1f}%（{q[0]:+.1f}〜{q[1]:+.1f}）")
