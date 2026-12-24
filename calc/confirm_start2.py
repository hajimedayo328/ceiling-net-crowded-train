"""PREREGISTER_start2.md の H51（187.5% で HOLD_STIFF を変える）。
実行: python -X utf8 -u confirm_start2.py [smoke|judge]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import confirm_station as st
from confirm_holdk import job
from resume_pool import run
from confirm_start import ALL_SEEDS, R2, OUT as OUT_H50, boot, margin, shares
from confirm_fatigue3 import person_means, GAP_MAIN

HS = (1.2, 2.0, 3.0)
ALL = (1.2, 1.4, 2.0, 3.0)
OUT = "RESULTS_start2.json"


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    h50 = [q for q in json.load(open(OUT_H50, encoding="utf-8")) if q[1] == R2]
    if mode == "smoke":
        pm6 = lambda o: {k: round(v, 6) for k, v in person_means(o, GAP_MAIN).items()}
        stored = {(q[0], q[2]): q[3] for q in h50}
        for c in ("LAT", "FIRE2L"):
            print(f"H50 の保存値と 1.4（{c}・187.5%・種 46000）:", pm6(stored[(c, 46000)]), pm6(job((1.4, c, R2, 46000))[4]))
        for h in HS:                                    # 登録外の種 1
            print(h, {c: pm6(job((h, c, R2, 1))[4]) for c in ("B0", "LAT", "FIRE2L")})
        return
    if mode == "judge":
        new = json.load(open(OUT, encoding="utf-8"))
    else:
        limit = int(mode) if mode.isdigit() else None   # 数字を渡すと、その回数だけ回して止まる（再開の確認用）
        new = run(job, [(h, c, R2, s) for h in HS for c in st.DESIGNS for s in ALL_SEEDS], "RESULTS_start2_part.jsonl", limit=limit)
        if new is None:
            return
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    res = [[1.4] + list(q) for q in h50] + [list(q) for q in new]
    ss, df, lo, hi = list(ALL_SEEDS), {}, {}, {}
    for h in ALL:
        pm = {(q[1], q[2], q[3]): person_means(q[4], GAP_MAIN) for q in res if q[0] == h}
        rt, ws = shares(pm, R2, ss)
        df[h] = margin(pm, R2, ss)
        lo[h], hi[h], p = boot(pm, R2, ss)
        print(f"\n=== 187.5% HOLD_STIFF {h} ===（B0 = 1、1駅分、種 {len(ss)}本）")
        for c in st.DESIGNS:
            x = rt[c]
            print(f"   {c:6s} 近さ {x['near']:.3f}  押される力 {x['press']:.3f}  身構え {x['brace']:.3f}  勝ち割合 {ws[c]:5.1%}")
        print(f"   差(FIRE2L-LAT) {df[h]:+.3f}  95%区間 {lo[h]:+.3f}〜{hi[h]:+.3f}  FIRE2L が上の割合 {p:.1%}")
    hy = {"H51a": lo[1.2] > 0, "H51b": lo[2.0] > 0, "H51c": lo[3.0] > 0,
          "H51d": df[1.2] >= df[1.4] >= df[2.0] >= df[3.0]}
    print("\nLAT がはっきり勝つ値:", [h for h in ALL if hi[h] < 0] or "なし")
    for k, v in hy.items():
        print(k, "当たり" if v else "外れ")


if __name__ == "__main__":
    main()
