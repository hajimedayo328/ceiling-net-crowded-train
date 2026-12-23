"""探索：満員1両の「車内全体のCO2」と「暑さ」を、外気の量・熱交換で桁計算する（2026-12-21）。
外気 26 m3/分（E235系、文58）、息のCO2 0.25 L/分/人（cabin.py と同じ）、定員160・冷房48kW・1人120W・熱交換の効率は仮定。
定常の箱モデル。ドアの開け閉めの換気は入れない。"""
import math
PEOPLE = round(160*1.5); CO2_OUT = 420; GEN = PEOPLE*0.25*60/1000      # m3/h
FRESH_NOW = 26*60; AC_KW = 48.0; BODY_KW = PEOPLE*0.120; RHO = 1.15
def h(t, rh, p=101.325):
    pv = rh/100*0.61078*math.exp(17.27*t/(t+237.3)); w = .622*pv/(p-pv); return 1.006*t + w*(2501+1.86*t)
DH = h(30.1, 69) - h(26, 55)                          # 8月朝の外気（気象庁の平均、前の計算）→ 車内
def load(q, eff=0.0): return q/3600*RHO*DH*(1-eff)
def co2(q): return CO2_OUT + GEN/q*1e6
print(f"{PEOPLE}人  息 {GEN:.1f} m3/h  体の熱 {BODY_KW:.1f} kW  外気1m3/hあたり {load(1)*1000:.1f} W")
print(f"今：外気 {FRESH_NOW} m3/h → CO2 {co2(FRESH_NOW):,.0f} ppm、冷房 外気 {load(FRESH_NOW):.1f}+体 {BODY_KW:.1f} = {load(FRESH_NOW)+BODY_KW:.1f} kW / {AC_KW}")
q1000 = GEN/((1000-CO2_OUT)/1e6)
print(f"1,000ppm に要る外気 {q1000:,.0f} m3/h（今の {q1000/FRESH_NOW:.1f} 倍）→ 冷房 {load(q1000)+BODY_KW:.1f} kW")
for eff in (0.5, 0.6, 0.7):
    q = FRESH_NOW/(1-eff)                               # 外気の冷房負荷を今と同じにしたまま増やせる量
    print(f"熱交換 効率{eff:.0%}：外気 {q:,.0f} m3/h（{q/FRESH_NOW:.1f}倍）→ CO2 {co2(q):,.0f} ppm、1,000ppmなら冷房 {load(q1000,eff)+BODY_KW:.1f} kW")
