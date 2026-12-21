"""長い計算を1回ごとに保存し、止まっても続きから回す。
run(job, jobs, part, limit) は jobs の順に並んだ結果を返す。途中経過は part（1行1結果の JSONL）に残る。"""
import json
from multiprocessing import Pool
from pathlib import Path


def _call(a: tuple) -> tuple:
    f, k, args = a
    return k, f(args)


def load(part: Path) -> dict:
    """書きかけで切れた最後の行は捨てる。"""
    done = {}
    if part.exists():
        for line in part.read_text(encoding="utf-8").splitlines():
            try:
                k, res = json.loads(line)
            except ValueError:
                continue
            done[k] = res
    return done


def run(job, jobs: list, part: str, procs: int = 4, limit: int | None = None) -> list | None:
    path = Path(part)
    done = load(path)
    todo = [(job, json.dumps(a), a) for a in jobs if json.dumps(a) not in done]
    print(f"全 {len(jobs)} 回、保存済み {len(jobs) - len(todo)} 回、残り {len(todo)} 回", flush=True)
    with open(path, "a", encoding="utf-8", newline="\n") as w, Pool(procs) as pool:
        w.write("\n")                                   # 前回の書きかけの行と混ざらないようにする
        for n, (k, res) in enumerate(pool.imap_unordered(_call, todo[:limit]), 1):
            w.write(json.dumps([k, res], ensure_ascii=False) + "\n")
            w.flush()
            if n % 60 == 0:
                print(f"  {len(jobs) - len(todo) + n}/{len(jobs)}", flush=True)
    done = load(path)
    keys = [json.dumps(a) for a in jobs]
    return [done[k] for k in keys] if all(k in done for k in keys) else None
