"""探索：筒を均等に並べず、つかまれない人が一番減る場所から順に置く（1本3人まで）。置き方は4つのドアと左右で同じにする。
選ぶ種 76000〜（267人）と、確かめる種 77000〜 を分ける。つかまれない人の割合だけで、揺れは計算していない。"""
import sys, statistics as S
from dataclasses import replace
import car_dyn as d, confirm_height as H, confirm_hang as G
import diag_tube_count as T
sys.setrecursionlimit(20000)
OFF = (0, .35, .7, 1.05, 1.4, 1.75, 2.1, 2.45); MEMO = {}
def spots(e):
    kind, dx = e; ys = (1.4,) if kind == "中" else (.75, 2.05)
    xs = sorted({round(c+s*dx, 2) for c in d.DOORS for s in (-1, 1)}); xs = [x for x in xs if .1 < x < d.CAR_L-.1]
    return [(x, y) for x in xs for y in ys]
def unheld(els, r, seeds):
    tubes = [replace(T.S0, a=p, cap=3) for e in els for p in spots(e)]
    H.LINE = tubes+T.POLE; H.NB = len(H.LINE); out = []          # 全部「縦長」の高さで持てる
    for s in seeds:
        if (r, s) not in MEMO: p = H.board(r, s); MEMO[r, s] = (p, H.people(len(p), s, .5))
        out.append(100*S.mean(k < 0 for k, _ in G.match(*MEMO[r, s], G.ANY, G.ANY)))
    return len(tubes), S.mean(out)
if __name__ == "__main__":
    tr, te = range(76000, 76008), range(77000, 77020)
    cand = [(k, o) for k in ("中", "横") for o in OFF]; els = []; cur = unheld([], 1.5, tr)[1]; print(f"筒なし（縦の棒と壁だけ） {cur:.1f}%")
    while cand:
        best = max(cand, key=lambda e: (cur-unheld(els+[e], 1.5, tr)[1])/len(spots(e))); n, v = unheld(els+[best], 1.5, tr)
        gain = (cur-v)/len(spots(best)); els.append(best); cand.remove(best); cur = v
        t = [unheld(els, r, te)[1] for r in (1.25, 1.5, 1.75)]
        print(f"{n:3d}本 ＋{best[0]} ドアの中心から{best[1]*100:.0f}cm（1本で −{gain:.2f}） 確かめの種：222人 {t[0]:.1f}% 267人 {t[1]:.1f}% 312人 {t[2]:.1f}%", flush=True)
        if n > 130: break
    for a in ((.70, 3, .70, 3), (.90, 3, .90, 3), (1.05, 3, 1.05, 3)): print("均等", a, [tuple(round(x, 1) for x in T.rate(*a, r, te)) for r in (1.25, 1.5, 1.75)])
