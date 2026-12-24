"""探索（事前登録なし）：真ん中の棒を足した車内で、つかまる所の硬さをそろえる・そろえない。1駅分。"""
import random, statistics as S, sys
from multiprocessing import Pool
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
from diag_pattern import chunks, hl, M
from confirm_fatigue3 import GAPS
import confirm_stiff as cs

BASE = list(tf.B0.facs); LINE = BASE + chunks([hl(M)]); NB = len(BASE)
# 名前: (棒を足すか, いつものつり革・ポールの硬さ, 真ん中の硬さ)。つかまれない人は1.0
CASES = {
    "今の車両（つり革1.4）": (False, 1.4, None),
    "今の車両（つり革がよく揺れる1.1）": (False, 1.1, None),
    "そろえる：全部 1.4": (True, 1.4, 1.4),
    "そろえる：全部よく揺れる 1.1": (True, 1.1, 1.1),
    "そろえない：つり革は揺れる1.1＋真ん中は固定の棒1.4": (True, 1.1, 1.4),
    "そろえる：全部とても硬い 2.0": (True, 2.0, 2.0),
}


def job(a):
    r, s, k = a
    sys.setrecursionlimit(20000)
    line, s0, s1 = CASES[k]
    n = round(r*d.CAP) - d.N_SEATS
    rng = random.Random(s); pos = d.board(n, rng, tf.B0); d.relax(pos, tf.B0)
    facs = LINE if line else BASE
    hold = d.match(pos, facs)
    mult = [None if h < 0 else (s0 if h < NB else s1) for h in hold]
    out = sd.simulate(pos, hold, d.Layout(k, facs, tf.B0.panels), random.Random(s+500000), near_gaps=GAPS, stiff_mult=mult)
    return r, s, k, S.mean(out["pp"]["press"]), sum(h < 0 for h in hold)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(job((1.5, 65000, "そろえる：全部 1.4"))); sys.exit()
    with Pool(2) as pool:
        out = pool.map(job, [(r, s, k) for r in (1.25, 1.5, 1.75) for s in range(65000, 65008) for k in CASES], chunksize=1)
    for r in (1.25, 1.5, 1.75):
        print(f"{round(r*d.CAP)}人/両")
        for k in CASES:
            q = [o for o in out if o[0] == r and o[2] == k]
            v = [o[3] for o in q]
            print(f"   押される力 {S.mean(v):6.1f} N（ばらつき {S.stdev(v):5.1f}）  つかまれない {S.mean(o[4] for o in q):5.1f}人  {k}")
