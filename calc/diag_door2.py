"""探索：EXPLORE_door.json（ドア1か所×20回）から、10両×片側4ドア＝40ドアの電車1本の停車時間（一番遅いドアで決まる）を見積もる。
40ドアの時間を20回の中から無作為に選ぶ（ドアごとの混み方の違いは無視、150秒で打ち切った回は150秒のまま＝短めに出る）。"""
import json, numpy as np
M = json.load(open("EXPLORE_door.json")); rng = np.random.default_rng(0); DOORS = 40
print("混雑率・降りる割合 ／ 電車1本の乗り降り時間（一番遅いドア、真ん中の値 秒）：網なし・網あり頭ずらし0・6cm・10cm ／ 40ドアのどれかが150秒で終わらない確率")
for r in (1.5, 1.75, 2.0):
    for f in (.2, .4):
        out, stk = [], []
        for c, l in ((0, 0.), (1, 0.), (1, .06), (1, .1)):
            v = np.array([x["tot"] for x in M[f"{c}_{l}_{r}_{f}"]]); s = np.array([x["stuck"] for x in M[f"{c}_{l}_{r}_{f}"]])
            k = rng.integers(0, len(v), (20000, DOORS)); out.append(np.median(v[k].max(1))); stk.append(100*(1-(1-s.mean())**DOORS))
        print(f"{r*100:.0f}%・{f*100:.0f}% ／ " + "・".join(f"{x:.0f}" for x in out) + " ／ " + "・".join(f"{x:.0f}%" for x in stk))
