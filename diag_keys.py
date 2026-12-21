"""探索（事前登録なし）：指標を減らすと一番の案が変わるか。保存済みの結果だけを使う。"""
import json
import confirm_start as cs
import confirm_station as st
from confirm_fatigue3 import person_means, win_share, GAP_MAIN

raw = [q for f in (st.OUT, cs.OUT) for q in json.load(open(f, encoding="utf-8"))]
pm = {(q[0], q[1], q[2]): person_means(q[3], GAP_MAIN) for q in raw}
for r in (1.25, 1.5, 1.75, 1.875, 2.0):
    seeds = sorted(s for c, q, s in pm if c == "B0" and q == r)
    rt = cs.shares(pm, r, seeds)[0]
    print(f"\n{r*100:.1f}% 種{len(seeds)}本  押される力（B0比） " + "  ".join(f"{c} {rt[c]['press']:.3f}" for c in st.DESIGNS))
    for nm, keys in (("3つ", st.KEYS), ("押される力＋身構え", ("press", "brace")), ("押される力だけ", ("press",))):
        ws = win_share(rt, keys) if len(keys) > 1 else {c: float(rt[c]["press"] == min(rt[k]["press"] for k in rt)) for c in rt}
        print(f"  {nm}: " + "  ".join(f"{c} {v:.1%}" for c, v in ws.items() if v > 0))
