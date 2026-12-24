# 満員でも快適な電車へ

**荷棚と床下からの空気と、天井の網**（Team D）

**ホームページ：** https://hajimedayo328.github.io/ceiling-net-crowded-train/

![題](docs/img/og.png)

大学の PBL 授業（テーマ：首都圏の満員電車）で、チーム D が行った計算の一式です。
満員電車の精神疲労を、次の4つの指標に分けて見ています。
- 押される力
- 押される力が1割の人に集まること
- つかまれない人
- 揺れの読めなさ

これに、こもった空気（周りの人の吐いた息を吸う量）を加えて、2つの提案を計算で比べました。

1. **顔に届く空気**：荷棚の下からゆっくり空気を出し、床下（座席の下）からも出す。天井で吸う。
2. **天井の網**：つり革の代わりに、天井から手の高さまで下りてくる網を付ける。深海の海綿（カイロウドウケツ）の網目をもとに、並べ替えた模様。

![荷棚の下から出す空気](figures/poster_air_rack.png)

![天井の網の完成図](figures/fig_net.png)

> すべて計算（シミュレーション）の値です。実物では測っていません。

## 計算に使った車両

**山手線（JR東日本 E235系）のような、片側4ドアの通勤電車**を思い浮かべて、1両を作りました。特定の1両の図面どおりではなく、下の値を置いたものです。

| 項目 | 計算で置いた値 | 元にしたもの |
|---|---|---|
| 車内の長さ | 19.5m | E235系の中間車の車体の長さ 19.5m（[Wikipedia](https://ja.wikipedia.org/wiki/JR東日本E235系電車)） |
| 車内の幅 | 2.8m | E235系の車体の幅 2.95m（外側）から、壁の厚みを引いた仮の値 |
| 天井の高さ | 2.28m | 仮の値 |
| ドア | 片側4か所、幅1.3m | 数は E235系と同じ。幅は仮の値 |
| 座席 | 54席（ドアの間は7人掛け、車両の端は3人掛け） | 4ドアの通勤電車の並び |
| 定員（混雑率100%） | 178人 | 床の広さからの計算 |

- 定員は、鉄道会社や国の数え方より多めです（たとえば中央線快速は、国の資料の輸送力から計算すると1両148人）。そのため、ここでの「150%＝267人」は、国の混雑率の150%より混んだ状態です。
- 値は `tokyo_car.py`・`car_dyn.py`・`net_shape.py` の先頭にあります。

## 主な結果

### 提案1：空気（今の「天井から出す冷房」との比べ）

どれも `air/cabin.py`（車内を輪切りにした断面、夏の26℃だけ）の計算で、値は「周りの人の吐いた息を吸う量」の差です。

| 形 | 立つ人の平均 | 真ん中の人 | ファイル | 種類 |
|---|---|---|---|---|
| **荷棚の下5割＋床下2割＋天井3割（今の案）** | −18% | −13% | [RESULTS_rackfl.md](air/RESULTS_rackfl.md) | 事前登録（2勝1敗） |
| 荷棚の下から外気だけ | −20% | −7% | [RESULTS_rack.md](air/RESULTS_rack.md) | 事前登録（4勝0敗） |
| 網の先と同じような筒から外気を出す | −11% | −12% | [RESULTS_tube.md](air/RESULTS_tube.md) | 事前登録（2勝1敗） |
| 吸う場所を天井から座席の下へ変える | +2% | ― | [RESULTS_ret.md](air/RESULTS_ret.md) | 事前登録（0勝3敗） |

口の並べ方は、別の簡単な計算（[air/EXPLORE_spacing.txt](air/EXPLORE_spacing.txt)、探索）で決めた目安です。

- 1席46cmごとに口を分けると、30cm先の顔では、口と口の間に新しい空気がほとんど届きません。細長い口を続けて、途中の骨は幅2cmまでにします。
- 荷棚は車両の長さの64%にしかありません。天井の3割を車両全体に出すと、ドアの前の人に届く風は1人あたり平均の0.31倍です。荷棚の下4.5割・座席の下2割・ドアの前の天井3.5割にすると、1人あたりの風がそろいます。
- 人の体、温度、前後の空気の混ざりは入れていません。風の広がり方の係数は仮定です。上の表の「−18%」は、天井の3割を車両全体に出す形の値で、この割合では計算し直していません。

- 弱点は、通路の真ん中に届きにくいことです。網の先からも風を出す案を考えていますが、荷棚・床下と組み合わせた計算はまだしていません。
- 顔に当たる風を弱めるため、荷棚の下の口は高さ16cmにします。8cmと比べて、息の減り方は同じで（どちらも−18%）、顔に当たる一番強い風が秒速0.27mから0.19mに下がりました（[air/EXPLORE_slot.txt](air/EXPLORE_slot.txt)、探索、6通り）。

### 提案2：天井の網（今のつり革との比べ）

| 見たもの | 結果 | ファイル | 種類 |
|---|---|---|---|
| 押される力（150%＝1両267人） | 平均 −32%、上位1割 −23% | [RESULTS_doortip.md](RESULTS_doortip.md) | 事前登録して確認 |
| 押される力（175%＝312人） | 平均 −30%、上位1割 −20% | 同上 | 事前登録して確認 |
| 上と同じ比べを、今のつり革を本物に近づけて（1両150個・高さ158〜180cm） | 267人：平均 −30%、上位1割 −20%。312人：−29%、−19% | [EXPLORE_realnow.txt](EXPLORE_realnow.txt) | 探索 |
| 身長155cm未満でつかまれない人（267人） | 62% → 8%（つり革は上の150個） | 同上 | 探索 |
| つかまれない人 | 2.5%（267人）・3.6%（312人） | 同上 | 事前登録して確認 |
| 急ブレーキでよろける人 | 23〜24% → 7%前後 | [EXPLORE_brake.txt](EXPLORE_brake.txt) | 探索 |
| 周りの人の吐いた息を吸う量（網を付けただけの時。空気の出し方は今のまま） | −3% | [air/EXPLORE_airobst.txt](air/EXPLORE_airobst.txt) | 探索 |
| 乗れる人数・隣の人との距離 | 混雑率200%まで変わらない | [EXPLORE_space118.txt](EXPLORE_space118.txt) | 探索 |
| 乗り降りの時間 | 1駅 +4秒前後。駅で先端だけを18cm引っ込めると今と同じくらい（118か所全部の時。ドアの近くだけでは足りない）。網全体を18cm持ち上げても今と同じくらい（どちらも、ドアが開く時に上がり終わっている前提） | [EXPLORE_tiplift.txt](EXPLORE_tiplift.txt)・[EXPLORE_doorlift.txt](EXPLORE_doorlift.txt)・[EXPLORE_commute.txt](EXPLORE_commute.txt) | 探索 |
| 先端だけ引っ込む形の強さ | 上の網にはめるだけだと倒れる。先端の四隅を留め具で固定すると、急ブレーキで3人がつかまった時の動きは4.9mm（引っ込まない網は4.3mm）、留め具1個の力は約460N。引き上げる棒はアルミ40×30×3mmを1mごとに天井へ留めれば持つ（2mごとではたわみすぎる）。骨や金属の固さ、体重80kgなどは仮定 | [EXPLORE_liftlatch.txt](EXPLORE_liftlatch.txt)・[EXPLORE_liftstrength.txt](EXPLORE_liftstrength.txt) | 探索 |
| 網の揺れにくさ（同じ骨の量、穴5cm以上） | 四角だけの網は、天井の網の5.7倍揺れる。四角の中にひし形を入れた網とは、ほぼ同じ | [EXPLORE_diamond.txt](EXPLORE_diamond.txt) | 探索 |
| 背の低い国で、つかむ所が高すぎる女性（バングラデシュ） | つり革163cm 80% → 網の先を150cmにすると 8%（高さだけの計算） | [EXPLORE_world.txt](EXPLORE_world.txt) | 探索 |

- **事前登録して確認：** 予想と判定の決め方を先に `PREREGISTER_*.md` に書き、新しい乱数の種で `confirm_*.py` を回して、`RESULTS_*.md` に当たり・外れを書いたもの。
- **探索：** `diag_*.py` を回して `EXPLORE_*.txt` に出したもの。何通りも試した中の値なので、事前登録の結果より甘く出ることがある。

ポスターとホームページの「5倍以上」は、上の5.7倍です。
「人の息 約2割減」は、提案1の −18% です。
「3割減」「2割減」「6割 → 1割未満」は、つり革を150個にした方の値です。事前登録した方は、つり革110個・全部163cmと置いています。

駅での上げ方（ポスターとホームページは右の「先端だけ」。棒と留め具の強さは上の表。棒の厚み3cmの分は、天井をくぼませないと15cmしか上がりません。留め具のがたつき・すり減りと、はさみ込みは未計算です）：

![駅での上げ方](figures/fig_tiplift.png)

上から見た網の先の並び（1両に118か所）：

![上から](figures/fig_top.png)

## ファイルの見方

| ファイル | 中身 |
|---|---|
| `car_dyn.py`・`sim_dir.py` | 1両の中の人（円）と押し合い（ばね）、揺れ（加速・ブレーキ）の計算 |
| `net_shape.py`・`diag_lattice.py` | 天井の網の形（コードの中の「海綿」は天井の網の模様。下の「訂正」を参照）と、骨組みとしての固さ |
| `confirm_tip.py`・`confirm_doortip.py` | 網の先をつかんだときの押される力（今の主案：118か所） |
| `diag_door.py` | ドア1か所の乗り降り（降りる人が出て、乗る人が入るまでの時間） |
| `air/cabin.py` | 車内の断面の空気の流れと、吐いた息の広がり |
| `air/confirm_rack.py`・`air/confirm_rackfl.py`・`air/confirm_ret.py` | 荷棚の下から出す・床下を足す・吸う場所を下にする計算 |
| `fig_site_hero.py` | ホームページの先頭の絵（網と空気の流れ。矢印は向きだけで、速さや量は表さない） |
| `air/diag_spacing.py`・`air/diag_slot.py`・`fig_site_air.py` | 吹き出し口の間隔・高さと風の割りふり、その図 |
| `PREREGISTER_*.md` → `confirm_*.py` → `RESULTS_*.md` | 事前登録した確認の実験（H1〜H65） |
| `diag_*.py` → `EXPLORE_*.txt` | 探索の計算 |
| `fig_*.py` → `figures/` | 絵 |
| `poster_draw.py`・`poster_figs.py` → `figures/poster_*.png` | ポスターの網の図 |
| `poster_air.py` → `figures/poster_*air*.png` ほか | ポスターの空気の図と、まとめの図 |
| [docs/REFERENCES.md](docs/REFERENCES.md) | 文献の一覧。コードと結果の中の [文N] はこの番号 |

途中で捨てた案（たこの足のような持ち手、固くなるつり革など）の計算も、そのまま残しています。

## 動かし方

```
pip install -r requirements.txt
python -X utf8 confirm_doortip.py
```

- Python 3.12 で動かしました。
- 多くの計算は `multiprocessing.Pool(4)` を使い、1本に数十分〜数時間かかります。
- 5MB を超える生データ（14個）は入れていません。同じスクリプトを回し直すと、同じ乱数の種から作り直せます。

## ホームページの写真

ウィキメディア・コモンズの写真を、縮小・切り抜きして使っています。権利は撮影者にあり、下の条件で使えます。

| ファイル | 撮影者と元のページ | ライセンス |
|---|---|---|
| `docs/img/photo-crowd.webp` | [Tim Adams](https://commons.wikimedia.org/wiki/File:Tokyo_metro_at_rush_hour.png) | CC BY 3.0 |
| `docs/img/photo-strap.webp` | [MaedaAkihiko](https://commons.wikimedia.org/wiki/File:JRE_Saha-E235-4627_Inside.jpg) | CC0 |
| `docs/img/photo-umbrella.webp` | [Daniel Rubio](https://commons.wikimedia.org/wiki/File:%E5%96%84%E6%84%8F%E3%81%AE%E5%82%98_%282103710189%29.jpg) | CC BY-SA 2.0 |
| `docs/img/photo-keihan.webp` | [さりと](https://commons.wikimedia.org/wiki/File:Keihan_5000_series_interior_%E5%BA%A7%E5%B8%AD%E6%98%87%E9%99%8D%E3%82%B7%E3%83%BC%E3%83%B3.jpg) | CC BY-SA 4.0 |
| `docs/img/photo-mumbai.webp` | [Everhard van Eimeren](https://commons.wikimedia.org/wiki/File:Mumbai_Suburban_Railway_passengers_hanging_off_doors_Mumbai_India_17Aug2006.jpg) | CC BY-SA 4.0 |
| `docs/img/photo-bus.webp` | [bangdoll](https://commons.wikimedia.org/wiki/File:%E8%B7%AF%E7%B7%9A%E3%83%90%E3%82%B9%E8%BB%8A%E5%86%85_2017_%2833108377202%29.jpg) | CC BY-SA 2.0 |
| `docs/img/photo-airport.webp` | [David McKelvey](https://commons.wikimedia.org/wiki/File:Cobus_Airport_Apron_Bus,_Suvarnabhumi_Airport,_Bangkok_-_Flickr_-_David_McKelvey.jpg) | CC BY 2.0 |
| `docs/img/photo-tram.webp` | [Pacopac](https://commons.wikimedia.org/wiki/File:File-Interior_of_Porto_tram_in_2019.jpg) | CC BY-SA 4.0 |

## 訂正（2026-12-22）

天井の網の模様を、ずっと「海綿の模様」と呼んでいましたが、**本物の海綿の模様とは違っていました**。論文［文83］の形をコードに写すときの間違いです。

- **本物の海綿**：斜めの骨が交わるマスと、空いたマスが市松に並ぶ。
- **天井の網**：全部のマスに、少し傾いたひし形のような形が入る。

両方を同じ骨の量で比べ直しました（[diag_diamond.py](diag_diamond.py) → [EXPLORE_diamond.txt](EXPLORE_diamond.txt)）。

| 模様 | 押して折れ曲がる力（大きいほど強い、平らな格子） | 横に引いた時の動き（小さいほど良い、穴5cm以上） |
|---|---|---|
| 本物の海綿 | 1.0 | 1.6〜2.6mm |
| 四角の中にひし形 | 0.9 | 1.1mm |
| 天井の網 | 0.7 | 1.1mm |
| 四角だけ | 0.7 | 6.4mm |

- 押しつぶしに強いのは本物の海綿、横に引かれても揺れにくいのは天井の網とひし形でした。持ち手は横に引かれるので、天井の網はこの模様のままにしました。
- 押される力などの結果は、もともと天井の網の固さで計算しているので変わりません。
- 本物の海綿に幅があるのは、斜めの骨の離れ方を論文の本文だけでは1つに決められず、2通り計算したためです。
- 自作の折れ曲がりの計算は、「斜めの骨がある格子の中では海綿が一番強い」という論文の結果と合いました。論文の最適な形（海綿より9.55%強い）は再現できていません。
- ファイル名やコード、過去の結果の中の「海綿」は、天井の網の模様のことです。

## 限界
- 人は円、押し合いはばね、腕もばねとして計算しています。数字は、置いた仮定（腕の固さ・身長の分布・混み方など）で変わります。仮定は各ファイルの先頭に書いています。
- 網の強さは骨組みの計算だけで、作って確かめてはいません。
- 空気は断面だけの計算で、冬・荷物・車両の長さ方向の流れは入れていません。案の順番を見るためのもので、値そのものは大きめに出ている可能性があります。
- 「混雑率」は、東京の通勤車両1両を仮定した、立つ人の数に直した値です。
