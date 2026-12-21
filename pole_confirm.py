"""
PREREGISTER_pole_confirm.md の判定スクリプト。pole_pilot.py のモデルをそのまま使う。
実行: python -X utf8 -I pole_confirm.py main   （主な仮説 H1・H2）
      python -X utf8 -I pole_confirm.py sens   （仮定を変えた補助）
"""
import statistics
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pole_pilot as p  # noqa: E402

HYP = {  # ID: (人/m2, 比べる配置, 予測の向き "less"=配置の方が小さい)
    "H1": (7, "D 中央線に3本", "less"),
    "H2": (5, "B 中央に1本", "greater"),
}


def sign_p(k: int, n: int) -> float:
    """片側の符号検定：予測どおりの並びが k 個以上になる確率。"""
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def compare(dens: int, layout: str, direction: str, seeds) -> tuple[int, int, float, float]:
    n = round(dens * p.L * p.W)
    base = [p.run(n, [], s)[0] for s in seeds]
    alt = [p.run(n, p.LAYOUTS[layout], s)[0] for s in seeds]
    diffs = [a - b for a, b in zip(alt, base)]
    hits = sum((d < 0) if direction == "less" else (d > 0) for d in diffs)
    return hits, len(diffs), statistics.median(diffs), statistics.median(base)


def main() -> None:
    seeds = range(1000, 1200)
    for hid, (dens, layout, direction) in HYP.items():
        hits, n, med, base = compare(dens, layout, direction, seeds)
        pv = sign_p(hits, n)
        verdict = "当たり" if pv < 0.025 else "外れ"
        print(f"{hid}: {dens}人/m2 {layout} vs A  予測どおり {hits}/{n}  片側p={pv:.4f}  "
              f"差の中央値 {med:+.0f}N（Aの中央値 {base:.0f}N の {med / base:+.0%}） → {verdict}")


def sens() -> None:
    seeds = range(2000, 2040)
    base_vals = {"F_FEET": p.F_FEET, "F_HOLD": p.F_HOLD, "A_BRAKE": p.A_BRAKE}
    for name, vals in (("F_FEET", (30.0, 80.0)), ("F_HOLD", (100.0, 250.0)), ("A_BRAKE", (0.7, 1.3))):
        for v in vals:
            setattr(p, name, v)
            out = []
            for hid, (dens, layout, direction) in HYP.items():
                hits, n, med, base = compare(dens, layout, direction, seeds)
                out.append(f"{hid} 予測どおり {hits}/{n} 差の中央値 {med:+.0f}N")
            print(f"{name}={v:g}: " + " / ".join(out))
            setattr(p, name, base_vals[name])


if __name__ == "__main__":
    {"main": main, "sens": sens}[sys.argv[1]]()
