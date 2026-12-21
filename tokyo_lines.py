"""
PREREGISTER_tokyo_lines.md の判定スクリプト。国交省の東京圏31区間の混雑率を、東京の通勤車両モデルに当てはめる。
実行: python -X utf8 -I tokyo_lines.py
"""
import csv
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import car_holding as c  # noqa: E402
import car_arrival as a  # noqa: E402
import tokyo_car as t  # noqa: E402


def main() -> None:
    rows = list(csv.DictReader(open(HERE / "mlit_tokyo31_2025.csv", encoding="utf-8")))
    cap = t.setup(0.35)
    fac, geo = c.facilities(), a.facilities_geo()
    cache: dict[int, float] = {}
    for r in sorted({int(x["rate_pct"]) for x in rows}):
        n = round(r / 100 * cap) - t.N_SEATS
        cache[r] = statistics.mean(t.one(n, s, fac, geo)[0] for s in range(15000, 15020))
    out = sorted(((int(x["rate_pct"]), cache[int(x["rate_pct"])], int(x["riders"]), x["line_name_confirmed"] or f"区間{x['no']}")
                  for x in rows), reverse=True)
    for r, u, _, name in out:
        print(f"{r:>4}%  つかまれない {u:5.1%}  {name}")
    w = sum(u * p for _, u, p, _ in out) / sum(p for *_, p, _ in out)
    n20 = sum(1 for _, u, _, _ in out if u >= 0.20)
    h10a = all(u >= 0.20 for r, u, _, _ in out if r >= 150)
    h10b = all(u <= 0.05 for r, u, _, _ in out if r < 100)
    print(f"20%以上の区間 {n20}/31  乗客で重みづけた平均 {w:.1%}")
    print(f"H10a {'当たり' if h10a else '外れ'} ／ H10b {'当たり' if h10b else '外れ'}")


if __name__ == "__main__":
    main()
