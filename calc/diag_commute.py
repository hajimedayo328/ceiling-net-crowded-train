"""探索：乗り降りの時間の増えと乗れる人数の減りを、通勤への影響（電車1本の停車時間・1時間に走れる本数・運べる人・遅れ）に直す。
入力：RESULTS_doortip.json（今のつり革 NONE・網110 NET・網118 D1W）、EXPLORE_doorlift.json（駅で網を18cm持ち上げる LIFT）、EXPLORE_space118.txt の乗れない人数。
電車1本の停車時間＝40か所のドア（10両×片側4）の一番遅いドア。ドアごとの混み方は「ばらばら（150・175・200%から1つずつ）」と「そろえる（全部175%）」の2通り。
150秒で終わらない回はモデルの詰まり（実際は頭を下げて抜ける）なので、一番遅いドアを決めるときは除き、別に数える。
仮定（未確認）：朝の一番混む区間は2分30秒おき（1時間24本）で、一番混む駅の停車時間で本数が決まる。停車時間が Δ秒のびると間隔も Δ秒のびる。1本は10両、1両200%で356人。乗っている間に混む駅を5つ通る。"""
import json, statistics as St, numpy as np
rng = np.random.default_rng(0); seeds = range(85000, 85020); rates, fracs = (1.5, 1.75, 2.0), (.2, .4)
Rd = json.load(open("RESULTS_doortip.json"))["door"]; LF = json.load(open("EXPLORE_doorlift.json"))
def pool(c, r, l):
    out = []
    for f in fracs:
        L = [LF[f"LIFT_{l}_{r}_{f}"][i] for i in range(20)] if c == "LIFT" else [Rd[f"{c}_{r}_{f}_{s}_{0.0 if c == 'NONE' else l}"] for s in seeds]
        out += L
    return np.array([x["tot"] for x in out if not x["stuck"]]), np.mean([x["stuck"] for x in out])
HW, CARS, PER, BUSY = 150., 10, 356, 5
# 2026-12-21 直し：最初は「40ドアの一番遅いドア」をサンプル40回分の中から選んでいたが、それではサンプルの一番遅い1回がそのまま出てしまい意味がない（scratchpad/EXPLORE_commute_maxbad.txt）。
# 停車時間は「一番混むドアの乗り降り時間（真ん中の値）」で決まるとする。案内なし＝一番混むドアが200%、混み方をそろえる案内あり＝一番混むドアが175%（案内でそろうかは未確認の仮定）。
med = lambda c, r: np.mean([np.median(pool(c, r, l)[0]) for l in (0., .06)])
stk = lambda c, r: 100*np.mean([pool(c, r, l)[1] for l in (0., .06)])
print("ドア1か所の時間の真ん中の値（秒）と、150秒で終わらない割合（モデルの詰まり）。頭ずらし0／6cm の平均")
for r in rates: print(f" {r*100:.0f}%：" + " ／ ".join(f"{c} {med(c, r):.1f}秒・{stk(c, r):.0f}%" for c in ("NONE", "NET", "D1W", "LIFT")))
print("\n通勤への影響（今のつり革・案内なしとの差）")
base = med("NONE", 2.0)
for guide, r in ((False, 2.0), (True, 1.75)):
    for c in ("NONE", "D1W", "LIFT"):
        dt = med(c, r)-base; tph = 3600/(HW+dt); lost = (tph-24)*CARS*PER
        print(f" {'混み方をそろえる案内あり' if guide else '案内なし'}・{c}：停車 {dt:+.1f}秒 → 1時間 {tph:.1f}本（{tph-24:+.2f}本）＝ 運べる人 {lost:+,.0f}人/時（{100*(tph-24)/24:+.1f}%）。乗っている人の時間（混む駅5つ）{BUSY*dt/60:+.2f}分 ／ モデルの詰まり {stk(c, r):.0f}%")
