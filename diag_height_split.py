"""探索（事前登録なし）：低いつり革を座席側、高いつり革を真ん中に分ける。揺れは計算しない。実行: python -X utf8 diag_height_split.py"""
import statistics as S, sys
from multiprocessing import Pool
import car_dyn as d, confirm_height as H

# 名前: (横の列の高さの並び, 真ん中の高さの並び（() は無し）)。並びは1本ずつくり返す
CASES = {"今の車両 横163": ((163,), ()), "横だけ155": ((155,), ()), "横だけ150/165": ((150, 165), ()),
         "横163＋中165": ((163,), (165,)), "横163＋中150〜180": ((163,), (150, 160, 170, 180)), "横163＋中180": ((163,), (180,)),
         "横155＋中180": ((155,), (180,)), "横155＋中175": ((155,), (175,)), "横155＋中170/180": ((155,), (170, 180)),
         "横150/160＋中170/180": ((150, 160), (170, 180)), "横150/160＋中175": ((150, 160), (175,)), "横150/160/170＋中175": ((150, 160, 170), (175,))}
RATES = (1.25, 1.5, 1.75); SEEDS = range(72000, 72040)


def hold(pos: list, tall: list, side: tuple, mid: tuple) -> list:
    facs = H.LINE if mid else H.BASE
    rank = {}                                      # 横の列：列（y）ごとに並び順をふる
    for k, f in enumerate(H.BASE):
        if f.kind != "pole":
            key = round(f.a[1], 2); rank[k] = sum(1 for j in rank if round(H.BASE[j].a[1], 2) == key)
    ht = [None if k < H.NB and f.kind == "pole" else side[rank[k] % len(side)] if k < H.NB else mid[(k-H.NB) % len(mid)] for k, f in enumerate(facs)]
    slots = [k for k, f in enumerate(facs) for _ in range(f.cap)]
    adj = [[s for s, k in enumerate(slots) if facs[k].near(x, y) and (ht[k] is None or .9*h <= ht[k] <= 1.05*h)] for (x, y), h in zip(pos, tall)]
    own = [-1]*len(slots)
    def aug(i: int, seen: set) -> bool:
        for s in adj[i]:
            if s not in seen:
                seen.add(s)
                if own[s] < 0 or aug(own[s], seen):
                    own[s] = i; return True
        return False
    for i in range(len(pos)): aug(i, set())
    ok = {i for i in own if i >= 0}
    return [i in ok for i in range(len(pos))]


def job(a: tuple) -> dict:
    r, seed = a; sys.setrecursionlimit(20000)
    pos = H.board(r, seed); tall = H.people(len(pos), seed, .5); out = {}
    for n, (side, mid) in CASES.items():
        ok = hold(pos, tall, side, mid); g = lambda f: 100*S.mean(not o for o, h in zip(ok, tall) if f(h))
        out[n] = (g(lambda h: True), g(lambda h: h < 155), g(lambda h: 155 <= h < 175), g(lambda h: h >= 175))
    return out


if __name__ == "__main__":
    keys = [(r, s) for r in RATES for s in SEEDS]
    with Pool(4) as p: R = dict(zip(keys, p.map(job, keys)))
    crowd = [h for s in range(200) for h in H.people(200, s, .5)]
    print("身長の割合（%） 155cm未満", round(100*S.mean(h < 155 for h in crowd), 1), " 175cm以上", round(100*S.mean(h >= 175 for h in crowd), 1))
    for r in RATES:
        print(f"\n{round(r*d.CAP)}人/両 つかまれない人（%）：全体／155cm未満／155〜175／175以上 ｜ 通路で頭が当たる人（真ん中の一番低い物）")
        for n, (_, mid) in CASES.items():
            v = [S.mean(R[r, s][n][i] for s in SEEDS) for i in range(4)]
            hit = 100*S.mean(h+H.SHOES > min(mid)-H.HALFBAR for h in crowd) if mid else 0
            print(f"   {n}：{v[0]:5.1f}／{v[1]:5.1f}／{v[2]:5.1f}／{v[3]:5.1f} ｜ {hit:.0f}%")
