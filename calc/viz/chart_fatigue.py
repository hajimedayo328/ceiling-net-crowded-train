"""ポスター用：どの形が一番疲れにくいか（1000通りの重みのうち一番になった割合）。H33 のデータ（RESULTS_tako_grid.json）から。
実行（計算フォルダで）: <numpy 入りの python> viz/chart_fatigue.py viz/chart_fatigue.png"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import confirm_tako_grid as tg
from confirm_fatigue3 import win_share

plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "MS Gothic", "sans-serif"]
BLUE, ORANGE = "#257de0", "#f47230"          # 分類色の1番目・2番目（検証済み）
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SHOW = (("HAND", "降りてくるつり革（手の高さの腕）", BLUE), ("MIXEDLg", "タコの足（寄りかかれる。場所が無ければ腕）", ORANGE))
PANELS = (("near", "press", "brace"), ("near", "press", "brace", "stand"))
TITLES = ("疲れの元3つ（近さ・押される力・身構え）", "＋座れるか（4つ）")


def shares() -> dict:
    res = json.load(open(HERE.parent / tg.OUT, encoding="utf-8"))
    out = {}
    for r in tg.RATES:
        rt = tg.ratios(res, r, ("B0", "HAND", "MIXEDLg"))
        out[r] = [win_share(rt, keys) for keys in PANELS]
    return out


def main(path: str) -> None:
    sh = shares()
    rates = list(tg.RATES)[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for p, ax in enumerate(axes):
        for row, r in enumerate(rates):
            left = 0.0
            for key, _, col in SHOW:
                v = sh[r][p][key]
                ax.barh(row, v, left=left, height=0.62, color=col, edgecolor="white", linewidth=2)
                if v >= 0.08:
                    ax.text(left + v / 2, row, f"{v:.0%}", ha="center", va="center", color="white", fontsize=12, fontweight="bold")
                left += v
        ax.set_title(TITLES[p], fontsize=13, color=TEXT, loc="left")
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"], color=TEXT2)
        ax.set_yticks(range(len(rates)), [f"混雑率 {r*100:.0f}%" for r in rates], fontsize=12, color=TEXT)
        ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)
    fig.suptitle("どの形が一番疲れにくいか ― 疲れの感じ方を1000通り変えて、一番になった割合", x=0.02, ha="left", fontsize=15, color=TEXT)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in SHOW]
    fig.legend(handles, [lab for _, lab, _ in SHOW], loc="upper left", bbox_to_anchor=(0.02, 0.91), ncol=2, frameon=False, fontsize=11)
    fig.text(0.02, 0.02, "今の車両はどの混雑率でも 0%。ブレーキ1回（1.3 m/s²）のシミュレーションの値で、人で測った値ではない（各20回の平均）。"
             "タコの足は天井の25cmおきの点から降りる。", fontsize=9.5, color=TEXT2)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.78, bottom=0.14, wspace=0.08)
    fig.savefig(path, dpi=200)
    print("saved", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(HERE / "chart_fatigue.png"))
