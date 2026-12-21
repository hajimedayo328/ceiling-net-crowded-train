"""
満員電車1両の「冷房の結露水（乗客の汗と呼気の水分）」で室外機（凝縮器）を冷やしたら、の桁計算。
対象：首都圏・平日 朝8〜9時 / 夕18〜19時、夏（冷房期）。
co2_scrub_estimate.py と同じ前提を使う。出典で確認していない値は UNVERIFIED と書いた。
実行: python -X utf8 -I condensate_estimate.py
"""
import math

CAPACITY = 160                 # 定員（UNVERIFIED）
AC_CAPACITY_KW = 48.0          # 1両の冷房能力（UNVERIFIED）
AC_COP = 3.0                   # 冷房の成績係数（UNVERIFIED：2.5〜3.5程度を想定）
OA_M3H = 1250                  # 外気導入（車内125m3を6分で入替）
AIR_DENSITY = 1.15
CP_AIR = 1.006                 # kJ/kgK
H_FG = 2440                    # 水の蒸発潜熱 kJ/kg（常温付近）
COND_DT = 10.0                 # 凝縮器を通る空気の温度上昇 K（UNVERIFIED）
LATENT_W = (40, 60)            # 1人の潜熱 W。上限はASHRAE「立位・軽作業」200Btu/h≈58.6W
INDOOR_T, INDOOR_RH = 26.0, 55

# 文献の効果（結露水で凝縮器の空気を予冷。小型機の実験）
POWER_CUT = (0.053, 0.066)     # 消費電力 -5.3%（ベイルート）〜 -6.57%（2.6kW機）

SCENARIOS = [("朝 8〜9時", 2.00, 28.0, 75), ("夕 18〜19時", 1.50, 30.0, 70)]


def w_ratio(t_c: float, rh: float, p_kpa: float = 101.325) -> float:
    p_sat = 0.61078 * math.exp(17.27 * t_c / (t_c + 237.3))
    p_v = rh / 100 * p_sat
    return 0.622 * p_v / (p_kpa - p_v)


def wet_bulb(t_c: float, rh: float) -> float:
    """Stull (2011) の近似式。"""
    return (t_c * math.atan(0.151977 * math.sqrt(rh + 8.313659))
            + math.atan(t_c + rh) - math.atan(rh - 1.676331)
            + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh) - 4.686035)


def run(name: str, crowd: float, t_out: float, rh_out: float) -> None:
    people = round(CAPACITY * crowd)
    oa_kg_s = OA_M3H / 3600 * AIR_DENSITY
    oa_water = oa_kg_s * (w_ratio(t_out, rh_out) - w_ratio(INDOOR_T, INDOOR_RH)) * 3600
    body = [people * w / H_FG * 3.6 for w in LATENT_W]          # kg/h
    total = [b + oa_water for b in body]

    comp_kw = AC_CAPACITY_KW / AC_COP
    reject_kw = AC_CAPACITY_KW + comp_kw
    cond_air_kg_s = reject_kw / (CP_AIR * COND_DT)
    twb = wet_bulb(t_out, rh_out)
    # 結露水を全部蒸発させたときに凝縮器の入口空気を何度下げられるか（湿球温度が下限）
    dt_water = [t / 3600 * H_FG / (cond_air_kg_s * CP_AIR) for t in total]
    saved = [comp_kw * c for c in POWER_CUT]

    print(f"\n=== {name}  {people}人  外気{t_out}℃/{rh_out}% ===")
    print(f"結露水: 人 {body[0]:.1f}〜{body[1]:.1f} + 外気 {oa_water:.1f} = {total[0]:.1f}〜{total[1]:.1f} L/h/両")
    print(f"湿球温度 {twb:.1f}℃ → 蒸発で下げられる上限 {t_out - twb:.1f} K")
    print(f"凝縮器の空気 {cond_air_kg_s / AIR_DENSITY * 3600:,.0f} m3/h（放熱 {reject_kw:.0f} kW）")
    print(f"結露水を全部蒸発させたときの入口温度低下 {dt_water[0]:.1f}〜{dt_water[1]:.1f} K"
          f"（湿球の上限 {t_out - twb:.1f} K と比べて水量は{'足りる' if dt_water[0] >= t_out - twb else ('ほぼ同じ' if dt_water[1] >= t_out - twb else '不足')}）")
    print(f"文献の電力削減率を当てはめると 圧縮機 {comp_kw:.0f} kW のうち {saved[0]:.1f}〜{saved[1]:.1f} kW"
          f"（電力。冷房の効き＝能力が増える量ではない）")


if __name__ == "__main__":
    for s in SCENARIOS:
        run(*s)
