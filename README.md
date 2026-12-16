# DayFolio from JAPAN（自作サイト版）

Google サイトから移した、DayFolio の全データと、サイトを作るプログラム一式です。

## フォルダの中身

| 場所 | 中身 | 触る？ |
|---|---|---|
| `data/site.json` | サイト名、フォームのURL、地域と都市の一覧、地図のタイル配置 | 都市を増やすとき |
| `data/cities/〇〇.json` | 各都市ページの本文・ルート地図・写真（61都市） | 文章を直すとき |
| `data/pages.json` | ホームの紹介文、自己紹介、お問い合わせの文章 | 文章を直すとき |
| `templates/base.html` | 全ページ共通の枠（ヘッダー・フッター） | デザインを変えるとき |
| `static/css/style.css` | 色・文字の大きさなどの見た目 | デザインを変えるとき |
| `static/js/japan-map.js` | ホームと地域ページの日本地図 | ほぼ不要 |
| `static/js/route-map.js` | 都市ページのルート地図 | ほぼ不要 |
| `build.py` | 上のデータからHTMLを作る Python プログラム | ほぼ不要 |
| `.github/workflows/deploy.yml` | GitHub にアップすると自動で公開する設定 | 不要 |
| `tools/convert_export.py` | Google サイトから移すときに使った変換プログラム（記録用） | 不要 |

## 手元でサイトを作って確認する（任意）

```
python build.py
python -m http.server 8000 --directory _site
```

ブラウザで http://localhost:8000 を開くと確認できます。止めるときは Ctrl + C。

## 文章の書き方（data/cities/〇〇.json の body_html）

- `<h2>…</h2>` … TRIP 1 などの大見出し
- `<h3>…</h3>` … NOTES などの小見出し
- `<p>…</p>` … 段落。`<br>` で改行、`<b>…</b>` で太字
- `<a href="URL">…</a>` … リンク

`"` を文章の中で使うときは `\"` と書きます（JSON のきまり）。
