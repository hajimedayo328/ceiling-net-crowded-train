"""探索（2026-12-22）：背の低い国で、つかむ所が高すぎる（身長の105%［文60］を超える）女性の割合。
身長は25〜49歳の女性の実測（平均・標準偏差）［文114、表1］。正規分布と置く。163cm は日本のつり革（E233系の一般席）の高さで、現地の電車の高さではない。
計算したのは高さが合うかだけ。先を150cmにした網の強さ・頭の当たり方・押される力は計算していない。実行：python -X utf8 diag_world.py"""
from statistics import NormalDist
PEOPLE = (("バングラデシュ", 150.6, 5.5), ("ネパール", 150.8, 5.5))
if __name__ == "__main__":
    print("つかむ所が高すぎる女性の割合（％）")
    for name, m, sd in PEOPLE:
        for shoe in (0., 2.5):
            print(f"{name} {m}±{sd}cm・靴{shoe:.1f}cm ／ "+" ／ ".join(f"{z}cm：{100*NormalDist(m, sd).cdf((z-shoe)/1.05):.0f}%" for z in (163, 158, 155, 150)))
