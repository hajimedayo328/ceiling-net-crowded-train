"""
満員電車1両の冷房結露水が、1日（平日・8月）の中でどれだけ変わるかの桁計算。
condensate_estimate.py と同じ前提を使う。出典で確認していない値は UNVERIFIED と書いた。

入力
- 外気: tokyo_2025aug_weekday_hourly.csv（気象庁 東京 2025年8月の平日21日の時刻別平均。jma_hourly_to_csv.py で作成）
- 乗客数の時間変化: 国交省 第12回大都市交通センサス（H27）分析 第8章 図8-3-3
  「首都圏 鉄道利用中人数」（万人、6:00〜23:30の30分ごと）https://www.mlit.go.jp/common/001259113.pdf p.231
  → 朝8〜9時の平均を「混雑率200%＝320人/両」にそろえて、各時間の1両の人数にする

注意
- センサスは「首都圏全体で鉄道を利用中の人数」。1両の人数とは同じではない（日中は本数が減るので、
  1両あたりは人数の比より混む）。その効果を FREQ_OFFPEAK で感度として見る（UNVERIFIED）
- 0〜6時は運行が少ないので計算しない
実行: python -X utf8 -I condensate_daily.py
"""
import csv
import math
from pathlib import Path

CAPACITY = 160                 # 定員（UNVERIFIED）
AC_CAPACITY_KW = 48.0          # 1両の冷房能力（UNVERIFIED）
AC_COP = 3.0                   # UNVERIFIED
OA_M3H = 1250                  # 外気導入（一定と仮定。実際は乗車率で増減する空調もある）
AIR_DENSITY = 1.15
CP_AIR = 1.006
H_FG = 2440
COND_DT = 10.0                 # 凝縮器を通る空気の温度上昇 K（UNVERIFIED）
LATENT_W = (40, 60)            # 1人の潜熱 W
INDOOR_T, INDOOR_RH = 26.0, 55
PEAK_CROWD = 2.00              # 朝8〜9時の混雑率（班の前提）

# 図8-3-3 首都圏 鉄道利用中人数（万人）6:00, 6:30, ..., 23:30
CENSUS = [42, 58, 138, 186, 240, 211, 127, 108, 68, 67, 53, 55, 54, 55, 49, 52, 51, 54,
          65, 67, 66, 73, 97, 105, 133, 135, 121, 119, 95, 94, 79, 78, 65, 64, 46, 45]
FIRST_HOUR = 6

# 感度：ラッシュ以外は本数が減る → 1両あたりは人数の比より混む（UNVERIFIED）
RUSH_HOURS = {7, 8, 9, 17, 18, 19}
FREQ_OFFPEAK = {"A 本数一定": 1.0, "B 日中は本数6割": 0.6}

HERE = Path(__file__).parent
WEATHER_CSV = HERE / "tokyo_2025aug_weekday_hourly.csv"


def w_ratio(t_c: float, rh: float, p_kpa: float = 101.325) -> float:
    p_v = rh / 100 * 0.61078 * math.exp(17.27 * t_c / (t_c + 237.3))
    return 0.622 * p_v / (p_kpa - p_v)


def wet_bulb(t_c: float, rh: float) -> float:
    """Stull (2011) の近似式。"""
    return (t_c * math.atan(0.151977 * math.sqrt(rh + 8.313659))
            + math.atan(t_c + rh) - math.atan(rh - 1.676331)
            + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh) - 4.686035)


def load_weather() -> dict[int, tuple[float, float]]:
    """気象庁の値は毎正時。h時台（h:00〜h+1:00）は h と h+1 の平均にする。"""
    raw = {}
    with open(WEATHER_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw[int(r["hour"]) % 24] = (float(r["temp_c"]), float(r["rh_pct"]))
    return {h: tuple((raw[h][i] + raw[(h + 1) % 24][i]) / 2 for i in range(2)) for h in range(24)}


def hourly_people(freq_offpeak: float) -> dict[int, float]:
    users = {FIRST_HOUR + i: (CENSUS[2 * i] + CENSUS[2 * i + 1]) / 2 for i in range(len(CENSUS) // 2)}
    per_train = {h: u / (1.0 if h in RUSH_HOURS else freq_offpeak) for h, u in users.items()}
    scale = CAPACITY * PEAK_CROWD / per_train[8]
    return {h: v * scale for h, v in per_train.items()}


def condenser_air_kg_s() -> float:
    return (AC_CAPACITY_KW * (1 + 1 / AC_COP)) / (CP_AIR * COND_DT)


def run(label: str, freq_offpeak: float, weather: dict) -> None:
    people = hourly_people(freq_offpeak)
    oa_kg_h = OA_M3H * AIR_DENSITY
    w_in = w_ratio(INDOOR_T, INDOOR_RH)
    air = condenser_air_kg_s()
    rows = []
    for h, n in people.items():
        t, rh = weather[h]
        oa = oa_kg_h * (w_ratio(t, rh) - w_in)
        body = [n * w / H_FG * 3.6 for w in LATENT_W]
        depression = t - wet_bulb(t, rh)
        need = air * CP_AIR * depression / H_FG * 3600        # 湿球まで冷やすのに要る水 kg/h
        rows.append((h, n, t, rh, body[0] + oa, body[1] + oa, oa, depression, need))

    print(f"\n===== ケース {label} =====")
    print("時台   人/両 混雑率  外気       結露水L/h(外気分)  湿球差K  要る水L/h  足りる割合")
    for h, n, t, rh, lo, hi, oa, dep, need in rows:
        mid = (lo + hi) / 2
        print(f"{h:2d}時  {n:5.0f}  {n / CAPACITY:4.0%}  {t:4.1f}℃/{rh:3.0f}%  "
              f"{lo:4.1f}〜{hi:4.1f} ({oa:4.1f})   {dep:4.1f}    {need:5.0f}     {mid / need:4.0%}")

    for k, name in ((4, "下限"), (5, "上限")):
        vals = [r[k] for r in rows]
        total = sum(vals)
        rush = sum(r[k] for r in rows if r[0] in RUSH_HOURS)
        print(f"[{name}] 1日(6〜24時) {total:5.0f} L/両  ラッシュ6時間の割合 {rush / total:.0%}"
              f"  最大 {max(vals):.1f} / 最小 {min(vals):.1f} L/h（{max(vals) / min(vals):.1f}倍）")

    mids = [(r[4] + r[5]) / 2 for r in rows]
    avg = sum(mids) / len(mids)
    cum, lo_c, hi_c = 0.0, 0.0, 0.0
    for m in mids:
        cum += m - avg
        lo_c, hi_c = min(lo_c, cum), max(hi_c, cum)
    noon = [r for r in rows if r[0] in (12, 13, 14)]
    print(f"一定量（{avg:.1f} L/h）で撒き続けるのに要るタンク ≈ {hi_c - lo_c:.0f} L/両（中央値で計算）")
    print(f"一番暑い12〜15時：結露水 {sum((r[4] + r[5]) / 2 for r in noon) / 3:.1f} L/h、"
          f"湿球まで冷やすのに要る水 {sum(r[8] for r in noon) / 3:.0f} L/h")


if __name__ == "__main__":
    wx = load_weather()
    print(f"凝縮器の空気 {condenser_air_kg_s() / AIR_DENSITY * 3600:,.0f} m3/h（冷房はフル運転の仮定）")
    for lab, f in FREQ_OFFPEAK.items():
        run(lab, f, wx)
