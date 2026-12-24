"""探索：荷棚の下の口を、高さ何cmにするか・どの高さに置くか（荷棚の下5割＋座席の下2割＋天井3割、cabin.py の RACKFL）。断面だけの計算なので、前後の間隔は diag_spacing.py で見る。
実行: python -X utf8 -u diag_slot.py"""
import json, sys, numpy as np
from confirm_air import HERE, SENS
from cabin import Par, run, summary
import resume_pool
CASES = [("高さ8cm・真ん中160cm（前と同じ）", {}), ("高さ16cm", {"rack_n": 4}), ("高さ24cm", {"rack_n": 6}), ("高さ16cm・真ん中150cm", {"rack_n": 4, "rack_z": 1.50})]
def job(a) -> dict:
    d, s, v = a; r = run(Par(design=d, seed=s, **v)); return {**summary(r), "rows": r["rows"]}
JOBS = [["RACKFL", s, v] for s in SENS for _, v in CASES]
if __name__ == "__main__":
    out = resume_pool.run(job, JOBS, str(HERE/"EXPLORE_slot_part.jsonl"))
    if out is None: sys.exit()
    new = {json.dumps(a): o for a, o in zip(JOBS, out)}
    old = {json.dumps(json.loads(k)): v for k, v in resume_pool.load(HERE/"RESULTS_rackfl_part.jsonl").items()}
    k = json.dumps(JOBS[0]); print("前の計算と同じ値か：", old[k]["others"] == new[k]["others"] if k in old else "比べる記録なし", "　通り数", len(SENS))
    now = {json.dumps(a): o for a, o in json.loads((HERE/"RESULTS_air.json").read_text(encoding="utf-8"))}; g0 = lambda key: np.mean([now[json.dumps(["NOW", s, {}])][key] for s in SENS])
    print("口 ／ 人の息（立つ人・真ん中・座る人、今との差） ／ 顔の風 平均・一番強い人 m/s ／ 頭と足の温度差")
    for nm, v in CASES:
        q = [new[json.dumps(["RACKFL", s, v])] for s in SENS]; m = lambda key: np.mean([o[key] for o in q]); sp = [r["speed"] for o in q for r in o["rows"] if not r["sit"]]
        print(f"{nm} ／ {100*(m('others')/g0('others')-1):+.1f}%・{100*(m('mid')/g0('mid')-1):+.1f}%・{100*(m('sit_others')/g0('sit_others')-1):+.1f}% ／ {np.mean(sp):.2f}・{max(sp):.2f} ／ {m('temp')-m('t_foot'):.1f}℃", flush=True)
