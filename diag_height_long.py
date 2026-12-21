"""探索（事前登録なし）：1本で上下どこでも持てる縦長のつり革（145〜185cm）。揺れは計算しない。実行: python -X utf8 diag_height_long.py"""
import statistics as S, sys
from multiprocessing import Pool
import car_dyn as d, confirm_height as H, diag_height_split as D

ANY = None                             # hold() では高さ None＝誰でも持てる
CASES = {"今の車両 横163": ((163,), ()), "横だけ縦長": ((ANY,), ()), "横163＋中180": ((163,), (180,)), "横縦長＋中180": ((ANY,), (180,)),
         "横縦長＋中175": ((ANY,), (175,)), "横163＋中縦長": ((163,), (ANY,)), "横縦長＋中縦長": ((ANY,), (ANY,))}
D.CASES = CASES


def job(a: tuple) -> dict:
    D.CASES = CASES; return D.job(a)


if __name__ == "__main__":
    keys = [(r, s) for r in D.RATES for s in D.SEEDS]
    with Pool(4) as p: R = dict(zip(keys, p.map(job, keys)))
    for r in D.RATES:
        print(f"\n{round(r*d.CAP)}人/両 つかまれない人（%）：全体／155cm未満／155〜175／175以上")
        for n in CASES: print(f"   {n}：" + "／".join(f"{S.mean(R[r, s][n][i] for s in D.SEEDS):5.1f}" for i in range(4)))
