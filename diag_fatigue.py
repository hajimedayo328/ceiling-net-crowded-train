"""探索：一番きつい骨（天井近くの上の骨）が、毎日のくり返しの力で何年もつか。
骨の応力は diag_pierce.py（今の形）：いつも（1か所に3人×64N）134MPa、急ブレーキ（3人×112N）234MPa。力は大きさに比例するとして、人数や揺れの大きさで割り引く。
疲労の式（Mandell らのガラス繊維の式）：応力÷強さ = 1 − b×log10(回数)。b = 0.10（よい材料）・0.14（悪い材料）。マイナー則で足し合わせ、合計1で折れるとする。
強さ：新しい骨 700MPa（未確認）、傷のある骨 350MPa（半分、仮定）。
力の回数（すべて仮定）：混む時間は朝夕2時間ずつ、平日245日。駅の間2分。1駅で止まる・走り出すの2回。揺れは混む時間に2秒に1回。"""
import math
SN, SB = 134., 234.                                       # いつも・急ブレーキの応力 MPa（全か所に3人）
DAY = 245
LOADS = [                                                 # (名前, 応力 MPa, 1年の回数)
    ("混む時間に止まる・走り出す（3人）", SN, 4*30*2*DAY),
    ("空いた時間に止まる・走り出す（1人）", SN/3, 14*30*2*365),
    ("混む時間の揺れ（いつもの3割）", .3*SN, 4*3600/2*DAY),
    ("急ブレーキ（1日2回）", SB, 2*DAY),
]
def years(S, b, loads):
    d = sum(n/10**((1-s/S)/b) if s < S else math.inf for _, s, n in loads); return 1/d if d > 0 else math.inf
print("1年の回数：" + "、".join(f"{nm} {n:,.0f}回（{s:.0f}MPa）" for nm, s, n in LOADS))
print("\n強さ ／ b ／ 何年で折れるか（マイナー則）／ 一番効いている力")
for S in (700., 350.):
    for b in (.10, .14):
        y = years(S, b, LOADS); part = max(LOADS, key=lambda L: L[2]/10**((1-L[1]/S)/b))
        print(f"{S:.0f}MPa ／ {b:.2f} ／ {y:,.1f}年 ／ {part[0]}", flush=True)
print("\n急ブレーキを1日10回にした場合")
L2 = LOADS[:3]+[("急ブレーキ（1日10回）", SB, 10*DAY)]
for S in (700., 350.):
    for b in (.10, .14): print(f"{S:.0f}MPa ／ {b:.2f} ／ {years(S, b, L2):,.1f}年")
print(f"\n参考：1000万回で強さの25%（引抜き成形の板、引っぱり）→ 700MPaなら175MPa、350MPaなら88MPa。いつもの{SN:.0f}MPaはそれぞれ下・上")
if __name__ == "__main__":
    print("\nb = 0.107（1000万回で25%から逆算）")
    for S in (700., 350.): print(f"{S:.0f}MPa ／ 0.107 ／ {years(S, .107, LOADS):,.1f}年")
    print("\n20年もたせるには、応力を今の何倍以下にすればよいか（傷のある骨 350MPa）")
    for b in (.10, .107, .14):
        lo, hi = 0., 1.
        for _ in range(60):
            k = (lo+hi)/2; lo, hi = (k, hi) if years(350., b, [(n, s*k, c) for n, s, c in LOADS]) >= 20 else (lo, k)
        print(f"b {b:.3f} → {lo:.2f}倍（いつも {SN*lo:.0f}MPa・急ブレーキ {SB*lo:.0f}MPa）")
