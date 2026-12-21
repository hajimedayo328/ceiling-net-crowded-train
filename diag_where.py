"""探索：押される力がどこに集まるか（今の車両、発車→カーブ→ブレーキの1駅分）。"""
import json, random, statistics as S, sys
from multiprocessing import Pool
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
import confirm_lock  # 1駅分の揺れを sd.simulate に付ける
from confirm_fatigue3 import GAPS


def job(a):
    r, s = a
    sys.setrecursionlimit(20000)
    rng = random.Random(s); pos = d.board(round(r*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0)
    p0 = [tuple(p[:2]) for p in pos]
    facs = list(tf.B0.facs); hold = d.match(pos, facs)
    out = sd.simulate(pos, hold, d.Layout("B0", facs, tf.B0.panels), random.Random(s+500000), near_gaps=GAPS)
    return r, [(x, y, f, h >= 0) for (x, y), f, h in zip(p0, out["pp"]["press"], hold)]


def zone(x, y):
    door = min(abs(x-q) for q in d.DOORS)
    if x < .6: return "1 車両の端の壁ぎわ（後ろ側 x=0）"
    if x > d.CAR_L-.6: return "2 車両の端の壁ぎわ（前側 x=19.5）"
    side = min(y, d.CAR_W-y)
    if door < .65: return "3 ドアの前・ドアにくっつく（35cm以内）" if side < .35 else ("4 ドアの前・まん中（通路の線±35cm）" if abs(y-1.4) < .35 else "5 ドアの前・その間")
    return "6 座席の間・通路のまん中（±35cm）" if abs(y-1.4) < .35 else "7 座席の間・座席の前"


if __name__ == "__main__":
    with Pool(2) as pool:
        out = pool.map(job, [(r, s) for r in (1.25, 1.5, 1.75) for s in range(66000, 66008)], chunksize=1)
    json.dump(out, open("EXPLORE_where.json", "w"))
    for r in (1.25, 1.5, 1.75):
        P = [p for q in out if q[0] == r for p in q[1]]; tot = sum(p[2] for p in P)
        print(f"{round(r*d.CAP)}人/両  平均 {tot/len(P):.1f} N、一番押された人の平均 {S.mean(max(p[2] for p in q[1]) for q in out if q[0]==r):.0f} N、上位1割の人が力の {sum(sorted((p[2] for p in P), reverse=True)[:len(P)//10])/tot*100:.0f}%")
        for z in sorted({zone(p[0], p[1]) for p in P}):
            v = [p[2] for p in P if zone(p[0], p[1]) == z]
            print(f"   平均 {S.mean(v):6.1f} N  人の {len(v)/len(P)*100:4.1f}%  力の {sum(v)/tot*100:4.1f}%  {z}")
        for b, n in ((True, "つかまる人"), (False, "つかまれない人")):
            v = [p[2] for p in P if p[3] == b]; print(f"   平均 {S.mean(v):6.1f} N  {n}")
        print("   車両の長さ方向（2m ごとの平均N）", [round(S.mean([p[2] for p in P if a <= p[0] < a+1.95] or [0]), 1) for a in [1.95*i for i in range(10)]])
