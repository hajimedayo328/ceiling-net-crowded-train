"""探索：天井の網に植物・水を足したら、CO2と暑さにどれだけ効くかの桁計算（2026-12-21）。
人数・息は diag_airbudget.py と同じ。葉の吸うCO2の速さ、床面積は仮定。"""
import math
PEOPLE = 240; GEN_LH = PEOPLE*0.25*60                     # L/h
mol_s = GEN_LH/24.5/3600                                  # 25℃
FLOOR = 19.5*2.8
for a in (1, 5, 10):                                      # 葉1m2が吸うCO2 µmol/m2/s（車内の明るさ〜明るい室内、仮定）
    print(f"葉が {a} µmol/m²/s 吸うなら、息を全部吸うのに葉 {mol_s/(a*1e-6):,.0f} m²（床 {FLOOR:.0f} m² の {mol_s/(a*1e-6)/FLOOR:,.0f} 倍）")
for kw in (2, 5):
    print(f"水の蒸発で {kw} kW 冷やすと、水 {kw*1000/2.45e6*3600:.1f} L/h が湿気になり、冷房は同じ {kw} kW を除湿でかぶる")
def dew(t, rh):
    g = math.log(rh/100) + 17.27*t/(t+237.3); return 237.3*g/(17.27-g)
for t, rh in ((26, 55), (26, 70), (28, 70)):
    print(f"車内 {t}℃/{rh}% の露点 {dew(t, rh):.1f}℃（これより冷たい面は水滴がつく）")
