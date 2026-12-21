"""sim_dir の改造の確認：(1) 使わない時は前と同じ (2) 固さ0なら何も変わらない (3) 遅れ0・すぐ全部固まるなら、初めから硬いのに近い (4) 部品の足し算が合う。"""
import importlib.util, random, sys
import car_dyn as d, sim_dir as sd
import confirm_tako_feet as tf
spec = importlib.util.spec_from_file_location("old_sd", sys.argv[1]); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
import confirm_station as st
facs = list(tf.B0.facs); lay = d.Layout("B0", facs, tf.B0.panels)
rng = random.Random(1); pos = d.board(round(1.5*d.CAP)-d.N_SEATS, rng, tf.B0); d.relax(pos, tf.B0); hold = d.match(pos, facs); n = len(pos)
go = lambda f, **k: f(pos, hold, lay, random.Random(5), near_gaps=(0.15,), profile=st.PROFILE, **k)
new_f = getattr(sd, "_simulate_one", sd.simulate)
a, b = go(old.simulate), go(new_f)
print("1 前と同じ:", all(a[k] == b[k] for k in a if k != "pp") and a["pp"]["press"] == b["pp"]["press"] and a["pp"]["ev"] == b["pp"]["ev"])
G = lambda k, a1=.49, a2=.98, dl=.1: [dict(a1=a1, a2=a2, delay=dl, k=[k if h >= 0 else 0 for h in hold])]
c = go(new_f, grip=G(0.0)); print("2 固さ0:", c["pp"]["press"] == b["pp"]["press"])
m = lambda o: sum(o["pp"]["press"])/n
h = go(new_f, stiff_mult=[2.0 if q >= 0 else None for q in hold]); e = go(new_f, grip=G(.6*d.K_A, 1e-9, 2e-9, 0.0)); f = go(new_f, grip=G(.6*d.K_A))
print("3 押される力 今/初めから2.0/すぐ固まる/0.05gから:", [round(m(o), 2) for o in (b, h, e, f)])
print("4 壁の分は全体以下:", all(x <= y+1e-9 for x, y in zip(b["pp"]["struct_at"], b["pp"]["press"])), " 壁・座席の分の割合", round(sum(b["pp"]["struct_at"])/sum(b["pp"]["press"]), 2))
