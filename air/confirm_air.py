"""PREREGISTER_air.md の AIR1。実行: python -X utf8 -u confirm_air.py [judge]（止まったら同じ命令で続きから）"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from cabin import Par, run, summary
import resume_pool

MAIN, SENS = range(9100, 9112), range(9100, 9106)
DESIGNS = ("NOW", "TOP", "FACE", "FACE_OFF", "FACE_COLD", "FACE_MID", "GRIP_UP", "GRIP_DOWN")
KEY3 = ("NOW", "TOP", "FACE_OFF")
VARY = ({"nu": 0.75e-3}, {"nu": 3e-3}, {"cda": 1.2}, {"cda": 4.8})
PART, OUT = HERE/"RESULTS_air_part.jsonl", HERE/"RESULTS_air.json"
JOBS = ([[d, s, {}] for s in MAIN for d in DESIGNS] + [[d, s, v] for v in VARY for s in SENS for d in KEY3]
        + [[d, s, {"h": 0.02}] for s in (9100, 9101) for d in KEY3])


def job(a) -> dict:
    d, s, v = a
    return summary(run(Par(design=d, seed=s, **v)))


def table(res: dict, v: dict, seeds, designs) -> None:
    rng = np.random.default_rng(1)
    g = lambda d, k: np.array([res[json.dumps([d, s, v])][k] for s in seeds])
    print(f"\n=== {v or '本番'}（{len(seeds)}通り）=== ほかの人の息 ppm（外気との差）")
    for d in designs:
        x, b = g(d, "others"), g("NOW", "others")
        boot = np.mean(rng.choice(x-b, (10000, len(x))), 1)/b.mean()*100
        lo, hi = np.percentile(boot, [2.5, 97.5])
        print(f"{d:9s} {x.mean():6.0f}  今との差 {100*(x.mean()/b.mean()-1):+6.1f}%（{lo:+.1f}〜{hi:+.1f}）  低かった回 {int((x<b).sum())}/{len(x)}"
              f"  真ん中の人 {g(d,'mid').mean():6.0f}（{100*(g(d,'mid').mean()/g('NOW','mid').mean()-1):+.0f}%） 一番悪い人 {g(d,'worst').mean():6.0f}"
              f"  座る人 {g(d,'sit_others').mean():6.0f}  顔の気温 {g(d,'temp').mean():.2f}  風 {g(d,'speed').mean():.3f}  収支 {g(d,'bal').mean():.3f}")


def main() -> None:
    if "judge" not in sys.argv:
        out = resume_pool.run(job, JOBS, str(PART))
        if out is None:
            return
        OUT.write_text(json.dumps([[a, o] for a, o in zip(JOBS, out)], ensure_ascii=False), encoding="utf-8")
    res = {json.dumps(a): o for a, o in json.loads(OUT.read_text(encoding="utf-8"))}
    table(res, {}, MAIN, DESIGNS)
    for v in VARY:
        table(res, v, SENS, KEY3)
    table(res, {"h": 0.02}, (9100, 9101), KEY3)


if __name__ == "__main__":
    main()
