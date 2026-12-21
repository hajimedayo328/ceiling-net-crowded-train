"""探索：座席に近い列を壁から90cmにした網（NET_ROWS=90、列の間 0.65→0.5m）の強さを、今の形と同じ手順で確かめ直す。
1) 束ね方：diag_upper.py と同じ目標（急ブレーキで応力 ≤ 350MPa、力÷限界 ≤ 0.6、最大3本）。新しい形では骨の位置が変わり今の束ね方が当てはまらないので、1本から始めて超える骨だけ束ねる。
   比べるため、今の形も1本から始めて同じ手順で束ね直す（今の形の実際の束ね方は net_double.json から始めたもの＝EXPLORE_final.txt）。
2) 最終形と同じ確かめ（final_check.py）：ぶら下がり（芯あり）、穴、巻く布、傘の本数。"""
import os, sys, json, subprocess, math
from pathlib import Path
PY = sys.executable; HERE = Path(__file__).parent
CODE = r'''
import json, math, sys, numpy as np, net_shape as S, diag_upper as U, diag_double2 as Q, diag_hang as H, diag_wrap as W
out = sys.argv[1]; num = {}
for it in range(20):
    sb, bb = U.solve(num); w = [s for s in sb if (sb[s] > U.SIG_MAX or bb[s] > U.BUCK_MAX) and num.get(s, 1) < 3]
    if not w: break
    num = {**num, **{s: num.get(s, 1)+1 for s in w}}
over = [s for s in sb if sb[s] > U.SIG_MAX or bb[s] > U.BUCK_MAX]
print(f"列 {S.ROWS}（列の間 {S.DY}m）"); U.report(f"  1本から束ねる（{len(num)}種類を束ねる、{it}回）", num); print(f"  3本でも目標を超える骨 {len(over)}種類", [f"{s[0][2]}〜{s[1][2]}m {sb[s]:.0f}MPa {bb[s]:.2f}" for s in over][:6])
print("  束ねる骨の高さ", sorted({round(max(s[0][2], s[1][2]), 2) for s in num}))
json.dump([[list(map(list, s)), v] for s, v in num.items()], open(out, "w"))
g = U.g; W.seg = [(a, b) for a, b, _ in S.CELL]; W.z, W.r = zip(*S.LO); W.rd = lambda q: np.interp(q, W.z, W.r); print("  穴（10mmに巻いた後、下の段から）", " ".join(f"{x:.1f}" for x in W.holes(S.WRAP)), "cm")
H.g = g; tips, X = g[0], g[1]; RG = [[i for i in range(len(X)) if abs(X[i][2]-S.LO[0][0]) < 1e-4 and np.linalg.norm(X[i][:2]-t) < S.LO[0][1]+.02] for t in tips]; mid = [k for k, t in enumerate(tips) if abs(t[0]-9.75) < .6]
dirs = [(math.cos(a), math.sin(a)) for a in np.arange(0, 2*math.pi, math.pi/4)]; wire = (200e9*math.pi*.002**2/4, 200e9*math.pi*.002**4/64*1e-3)
for name, down in (("静かにぶら下がる", H.W), ("急にぶら下がる", 2*H.W)):
    r = H.go(num, [[(RG[k], (0, 0, -down)), (RG[k], (128*cx, 128*cy, 0))] for k in mid for cx, cy in dirs], 1., wire)
    print(f"  芯あり・{name}：力÷限界 {max(x['comp'] for x in r)/4:.2f} 応力 {max(x['sig'] for x in r):.0f}MPa 芯 {max(x['core'] for x in r):.0f}N")
L = sum(np.linalg.norm(b-a) for a, b in W.seg if S.low(a, b)); add = math.pi/4*(.010**2-.003**2); print(f"  巻く布：1両 傘{add/.15e-3*L*110/1.018:.0f}本分、重さ +{add*L*1400*110:.0f}kg", flush=True)
'''
if __name__ == "__main__":
    for rows, out in (("", "EXPLORE_row90_now.json"), ("90", "net_double_brake_r90.json")):
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1"}; env.pop("NET_ROWS", None)
        if rows: env["NET_ROWS"] = rows
        subprocess.run([PY, "-X", "utf8", "-c", CODE, out], cwd=HERE, env=env, check=True)
