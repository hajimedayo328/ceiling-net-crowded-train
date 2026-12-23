"""ホームページの「天井の網」の紹介用の絵（青）。車内から見た絵と、1か所を近くで見た絵。形と位置は fig_net.py と同じで、色だけ変える。
実行: python -X utf8 fig_site_net.py 出力フォルダ"""
import sys
from pathlib import Path
import fig_net as N
N.DEEP, N.PALE, N.TWOC, N.WRAPC, N.SOFT = (27, 75, 196), (137, 172, 230), (104, 146, 220), [(20, 58, 160), (44, 98, 214)], "#0ea5e9"
if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    N.car(1600, 1067).save(out/"net-inside.webp", quality=86, method=6)
    N.close(1000, 760).save(out/"net-close.webp", quality=86, method=6)
