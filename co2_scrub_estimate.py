"""
満員電車1両で「換気の代わりにCO2を吸着する」と冷房にどれだけ余力が出るかの桁計算。
対象：首都圏・平日 朝8〜9時 / 夕18〜19時、夏（冷房期）。

すべての値は「仮定」。出典で確認していないものは UNVERIFIED と書いた。
数字を変えて再実行すれば感度が分かる（python -X utf8 -I co2_scrub_estimate.py）。
"""
import math

# ---- 車両（20m・4ドアの通勤形中間車を想定） -------------------------------
CAR_VOLUME_M3 = 125          # 車内容積 19.5m x 2.8m x 2.3m 程度（UNVERIFIED）
CAPACITY = 160               # 定員（UNVERIFIED：車種で140〜160程度）
AC_CAPACITY_KW = 48.0        # 1両の冷房能力（UNVERIFIED：42,000kcal/h級を想定）
AIR_CHANGE_MIN = 6.0         # 外気で車内が入れ替わる時間。京王の公表「5〜7分」の中間

# ---- 人 -------------------------------------------------------------------
CO2_L_PER_MIN = 0.30         # 立位・軽作業の1人あたりCO2排出（UNVERIFIED：0.25〜0.35）
HEAT_W_PER_PERSON = 120      # 1人の発熱（顕熱＋潜熱、立位）（UNVERIFIED）
OUTDOOR_CO2_PPM = 420

# ---- 時間帯（混雑率と外気条件）。外気は8月の東京を想定した仮定（気象庁で要確認）
SCENARIOS = [
    # 名前,           混雑率, 外気温[℃], 外気湿度[%]
    ("朝 8〜9時",      2.00,   28.0,      75),
    ("夕 18〜19時",    1.50,   30.0,      70),
]
INDOOR_T, INDOOR_RH = 26.0, 55   # 車内の目標（UNVERIFIED）

# ---- 吸着材 -----------------------------------------------------------------
SORBENT_MMOL_PER_G = (1.0, 3.0)       # 吸着量の幅（UNVERIFIED）
REGEN_GJ_PER_T = (2.0, 4.0)           # 再生に要する熱（UNVERIFIED）
CUT_FRACTIONS = (0.25, 0.50)          # 外気を何割減らすか

AIR_DENSITY = 1.15                    # kg/m3（30℃付近）
CO2_DENSITY = 1.96                    # kg/m3（標準状態の概数）


def enthalpy_kj_per_kg(t_c: float, rh_pct: float, p_kpa: float = 101.325) -> float:
    """湿り空気の比エンタルピー（乾き空気1kgあたり）。"""
    p_sat = 0.61078 * math.exp(17.27 * t_c / (t_c + 237.3))
    p_v = rh_pct / 100 * p_sat
    w = 0.622 * p_v / (p_kpa - p_v)
    return 1.006 * t_c + w * (2501 + 1.86 * t_c)


def run(name: str, crowd: float, t_out: float, rh_out: float) -> None:
    people = round(CAPACITY * crowd)
    q_m3h = CAR_VOLUME_M3 / AIR_CHANGE_MIN * 60
    gen_m3h = people * CO2_L_PER_MIN * 60 / 1000
    co2_ppm = OUTDOOR_CO2_PPM + gen_m3h / q_m3h * 1e6

    dh = enthalpy_kj_per_kg(t_out, rh_out) - enthalpy_kj_per_kg(INDOOR_T, INDOOR_RH)
    oa_kw = q_m3h / 3600 * AIR_DENSITY * dh
    body_kw = people * HEAT_W_PER_PERSON / 1000

    print(f"\n=== {name}  混雑率{crowd:.0%}  {people}人  外気{t_out}℃/{rh_out}% ===")
    print(f"外気導入 {q_m3h:,.0f} m3/h（1人 {q_m3h/people:.1f} m3/h）")
    print(f"定常CO2（ドア開閉の換気を無視）≈ {co2_ppm:,.0f} ppm")
    print(f"冷房負荷: 外気 {oa_kw:.1f} kW / 人の発熱 {body_kw:.1f} kW / 合計 {oa_kw+body_kw:.1f} kW"
          f"（冷房能力 {AC_CAPACITY_KW:.0f} kW に対し {(oa_kw+body_kw)/AC_CAPACITY_KW:.0%}）")

    for f in CUT_FRACTIONS:
        remove_kg_h = gen_m3h * f * CO2_DENSITY       # CO2濃度を同じに保つために吸う量
        freed_kw = oa_kw * f
        sorb = [remove_kg_h / (c * 44 / 1000) for c in SORBENT_MMOL_PER_G]
        regen = [remove_kg_h / 1000 * g * 1e6 / 3600 for g in REGEN_GJ_PER_T]  # kW
        print(f"  外気を{f:.0%}減らす: 浮く冷房 {freed_kw:.1f} kW（人の発熱の {freed_kw/body_kw:.0%}）"
              f" / 吸うCO2 {remove_kg_h:.1f} kg/h"
              f" / 吸着材 {sorb[1]:.0f}〜{sorb[0]:.0f} kg/h"
              f" / 再生の熱 {regen[0]:.1f}〜{regen[1]:.1f} kW")


if __name__ == "__main__":
    for s in SCENARIOS:
        run(*s)
