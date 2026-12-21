"""気象庁「過去の気象データ」東京(47662)の1時間ごとの値HTMLから、平日の時刻別平均の気温・湿度をCSVにする。
使い方: python -X utf8 -I jma_hourly_to_csv.py <HTMLのフォルダ> <年> <月> <出力CSV>
HTMLは https://www.data.jma.go.jp/stats/etrn/view/hourly_s1.php?prec_no=44&block_no=47662&year=Y&month=M&day=D
"""
import csv
import datetime as dt
import re
import sys
from pathlib import Path


def parse_day(path: Path) -> dict[int, tuple[float, float]]:
    s = path.read_text(encoding="utf-8")
    rows = re.findall(r'<tr class="mtx"[^>]*>(.*?)</tr>', s, re.S)
    out = {}
    for r in rows:
        cells = [re.sub("<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if not cells or not cells[0].isdigit():
            continue
        try:
            hour, temp, rh = int(cells[0]), float(cells[4].rstrip(")]")), float(cells[7].rstrip(")]"))
        except (ValueError, IndexError):
            continue  # 欠測は捨てる
        out[hour] = (temp, rh)
    return out


def main(folder: str, year: int, month: int, out_csv: str) -> None:
    sums: dict[int, list[float]] = {h: [0.0, 0.0, 0] for h in range(1, 25)}
    days_used = []
    for p in sorted(Path(folder).glob("d*.html")):
        day = int(p.stem[1:])
        if dt.date(year, month, day).weekday() >= 5:
            continue  # 土日は除外
        data = parse_day(p)
        if len(data) < 24:
            print(f"{day}日: 欠測あり（{len(data)}時間分）", file=sys.stderr)
        for h, (t, rh) in data.items():
            sums[h][0] += t
            sums[h][1] += rh
            sums[h][2] += 1
        days_used.append(day)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hour", "temp_c", "rh_pct", "n_days"])
        for h in range(1, 25):
            t, rh, n = sums[h]
            w.writerow([h, round(t / n, 2), round(rh / n, 1), n])
    print(f"平日 {len(days_used)} 日を使用: {days_used}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
