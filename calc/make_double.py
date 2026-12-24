"""2本束ねる骨の種類（diag_double2.py の 0.6以下）を net_double.json に書く。先から見た両端の位置（前後・左右は絶対値、高さ）。"""
import json, diag_double2 as Q
g = Q.setup(); num = {}
for _ in range(12):
    r = Q.solve(g, num)[1]; w = [s for s, (q, _) in r.items() if q/4 > .6 and num.get(s, 1) < 3]
    if not w: break
    num = {**num, **{s: num.get(s, 1)+1 for s in w}}
print(num); mv, rat, L, Ln = Q.solve(g, num); print(f"動き {mv:.2f} 力÷限界 {max(q for q, _ in rat.values())/4:.2f} 骨 {L:.2f}m 2本の所 {Ln:.2f}m 傘 {L*110/4.8:.0f}"); json.dump([list(map(list, s)) for s in num], open("net_double.json", "w"))
