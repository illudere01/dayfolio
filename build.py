"""DayFolio from JAPAN のサイトを作るスクリプト。

data/ フォルダの内容（文章・地図・写真のデータ）と templates/ のひな形から、
公開用のHTMLを _site/ フォルダに書き出します。

  使い方:  python build.py
  確認:    python -m http.server 8000 --directory _site  → ブラウザで http://localhost:8000

Python 3.9 以上の標準機能だけで動きます（追加のインストールは不要）。
"""
import json
import os
import shutil
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "_site"

site = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
texts = json.loads((DATA / "pages.json").read_text(encoding="utf-8"))
# GitHub Actions が公開先のパス（例 /dayfolio/）を BASE_PATH に入れてくれる。手元では "/"
BASE_PATH = os.environ.get("BASE_PATH", "/").rstrip("/") + "/"
BASE = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")

REGIONS = site["regions"]
REGION = {r["id"]: r for r in REGIONS}
CITY = {c["slug"]: c for c in site["cities"]}
CITY_DATA = {
    slug: json.loads((DATA / "cities" / f"{slug}.json").read_text(encoding="utf-8"))
    for slug in CITY
}


def esc(s):
    return html.escape(str(s), quote=True)


def city_url(slug, root):
    c = CITY[slug]
    return f"{root}{c['region']}/{slug}/"


def region_url(rid, root):
    return f"{root}{rid}/"


def first_photo(slug):
    for block in CITY_DATA[slug]["side"]:
        for p in block["photos"]:
            return p
    return None


def thumb(src, width=500):
    """Wikimedia の縮小画像URLの幅を変える（一覧では小さい画像で十分）"""
    import re
    return re.sub(r"/(\d+)px-", f"/{width}px-", src)


def render(path, title, content, root, description="", head_extra="", scripts=""):
    nav = "".join(f'<a href="{region_url(r["id"], root)}">{esc(r["name"])}</a>' for r in REGIONS)
    page = (BASE.replace("{{page_title}}", esc(title))
                .replace("{{description}}", esc(description or "日本の日帰り・週末旅行のモデルコースをまとめた旅の記録帳"))
                .replace("{{nav_regions}}", nav)
                .replace("{{head_extra}}", head_extra)
                .replace("{{scripts}}", scripts)
                .replace("{{content}}", content)
                .replace("{{root}}", root))
    out = OUT / path / "index.html" if path else OUT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")


# ------------------------------------------------------------------ 日本地図（ホーム・地域ページ）
def map_block(root, start=None):
    pref_cities = {}
    for slug, c in CITY.items():
        for pref in c["prefectures"]:
            pref_cities.setdefault(pref, []).append([c["name"], city_url(slug, root)])
    # 地域ページの並び順に合わせる
    order = {s: i for r in REGIONS for i, s in enumerate(r["cities"])}
    name_to_slug = {c["name"]: s for s, c in CITY.items()}
    for pref in pref_cities:
        pref_cities[pref].sort(key=lambda x: order.get(name_to_slug[x[0]], 99))
    data = {
        "tiles": site["map_tiles"],
        "regions": [{"id": r["id"], "name": r["name"], "prefectures": r["prefectures"],
                     "url": region_url(r["id"], root),
                     "cities": [[CITY[s]["name"], city_url(s, root)] for s in r["cities"]]} for r in REGIONS],
        "prefCities": pref_cities,
        "start": start,
        "formUrl": site["form_url"],
    }
    title = "WHERE TO GO" if not start else esc(REGION[start]["name"])
    count = f'<small>{len(REGION[start]["cities"])} TRIPS</small>' if start else ""
    return f"""
<section class="where wrap">
  <div class="where-head">
    <h2 class="where-title">{title}{count}</h2>
    <a class="pill" href="{root}contact/">✎ おすすめ・リクエスト募集</a>
  </div>
  <div class="jmap" id="jmap">
    <div class="jmap-map"><svg id="jmap-svg" role="img" aria-label="日本地図"></svg></div>
    <div class="jmap-side" id="jmap-side"></div>
    <div class="jmap-mobile" id="jmap-mobile"></div>
  </div>
  <script type="application/json" id="jmap-data">{json.dumps(data, ensure_ascii=False)}</script>
</section>"""


def city_links(slugs, root):
    return "　｜　".join(f'<a href="{city_url(s, root)}">{esc(CITY[s]["name"])}</a>' for s in slugs)


# ------------------------------------------------------------------ ホーム
def build_home():
    root = "./"
    rows = "".join(
        f'<p><a href="{region_url(r["id"], root)}"><b>{esc(r["name"])}</b></a>：{city_links(r["cities"], root)}</p>'
        for r in REGIONS)
    content = f"""
<div class="hero"><img src="{root}static/img/header.jpg" alt="DayFolio. a little journal from JAPAN" width="2400" height="640"></div>
{map_block(root)}
<section class="wrap block">
  <h2 class="block-title">地域・都市から探す</h2>
  <div class="link-list">{rows}</div>
</section>
<section class="wrap block intro">
  {texts["home_intro_html"]}
  <p class="note">{texts["home_note_html"]}</p>
</section>"""
    render("", site["title"], content, root, scripts=f'<script src="{root}static/js/japan-map.js"></script>')


# ------------------------------------------------------------------ 地域ページ
def build_region(r):
    root = "../"
    cards = []
    for slug in r["cities"]:
        c = CITY[slug]
        p = first_photo(slug)
        img = (f'<img src="{esc(thumb(p["src"]))}" alt="{esc(p["caption"])}" loading="lazy">'
               if p else '<div class="noimg"></div>')
        cards.append(f'<a class="card" href="{city_url(slug, root)}">{img}'
                     f'<span class="card-name">{esc(c["name"])}</span>'
                     f'<span class="card-en">{esc(c["title"])}</span></a>')
    content = f"""
<div class="page-head wrap"><p class="crumb"><a href="{root}">home</a> › {esc(r["name"])}</p><h1>{esc(r["name"])}</h1></div>
{map_block(root, r["id"])}
<section class="wrap block">
  <h2 class="block-title">{esc(r["name"])}の旅行プラン</h2>
  <div class="cards">{"".join(cards)}</div>
</section>"""
    render(r["id"], f'{r["name"]} - {site["title"]}', content, root,
           description=f'{r["name"]}の日帰り・週末旅行のモデルコース',
           scripts=f'<script src="{root}static/js/japan-map.js"></script>')


# ------------------------------------------------------------------ 都市ページ
def side_html(blocks):
    out = []
    for i, b in enumerate(blocks):
        legend = ""
        if b["stops"]:
            legend = "".join(f"<span><i>{n}</i>{esc(s)}</span>" for n, s in enumerate(b["stops"], 1))
        elif b["days"]:
            legend = "".join(f'<span><b class="ln" style="background:{esc(d["color"])}"></b>{esc(d["label"])}</span>'
                             for d in b["days"])
        photos = "".join(
            f'<figure><a href="{esc(p["link"])}" target="_blank" rel="noopener">'
            f'<img src="{esc(p["src"])}" alt="{esc(p["caption"])}" loading="lazy"></a>'
            f'<figcaption><b>{esc(p["caption"])}</b><span>{esc(p["credit"])}</span></figcaption></figure>'
            for p in b["photos"])
        out.append(f"""
<div class="side-block">
  <div class="side-label" style="color:{esc(b["color"])}">ROUTE MAP<small>{esc(b["label"])}</small></div>
  <div class="route-map" data-routes='{esc(json.dumps(b["routes"]))}'></div>
  <div class="legend">{legend}</div>
  {photos}
</div>""")
    return "".join(out)


def build_city(slug):
    c = CITY[slug]
    d = CITY_DATA[slug]
    r = REGION[c["region"]]
    root = "../../"
    lst = r["cities"]
    i = lst.index(slug)
    prev_s, next_s = lst[i - 1] if i > 0 else None, lst[i + 1] if i + 1 < len(lst) else None
    pager = '<nav class="pager">'
    pager += f'<a href="{city_url(prev_s, root)}">← {esc(CITY[prev_s]["name"])}</a>' if prev_s else "<span></span>"
    pager += f'<a href="{region_url(r["id"], root)}">{esc(r["name"])}の一覧</a>'
    pager += f'<a href="{city_url(next_s, root)}">{esc(CITY[next_s]["name"])} →</a>' if next_s else "<span></span>"
    pager += "</nav>"
    content = f"""
<div class="page-head wrap">
  <p class="crumb"><a href="{root}">home</a> › <a href="{region_url(r["id"], root)}">{esc(r["name"])}</a> › {esc(c["name"])}</p>
  <h1>{esc(d["title"])}</h1>
  <p class="jp-name">{esc(c["name"])}</p>
</div>
<div class="wrap city">
  <article class="trip">{d["body_html"]}</article>
  <aside class="side">{side_html(d["side"])}</aside>
</div>
<div class="wrap">{pager}</div>"""
    head = '<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">'
    scripts = ('<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>'
               f'<script src="{root}static/js/route-map.js"></script>')
    render(f'{c["region"]}/{slug}', f'{c["name"]}（{d["title"]}） - {site["title"]}', content, root,
           description=f'{c["name"]}の旅行モデルコース・ルート地図', head_extra=head, scripts=scripts)


# ------------------------------------------------------------------ 固定ページ
def build_about():
    root = "../"
    content = f"""<div class="page-head wrap"><h1>自己紹介</h1></div>
<section class="wrap block prose">{texts["about_html"]}</section>"""
    render("about", f'自己紹介 - {site["title"]}', content, root)


def build_contact():
    root = "../"
    content = f"""<div class="page-head wrap"><h1>お問い合わせ</h1></div>
<section class="wrap block prose">
  {texts["contact_html"]}
  <div class="form-wrap"><iframe src="{esc(site["form_embed_url"])}" title="お問い合わせフォーム" loading="lazy">読み込んでいます…</iframe></div>
  <p class="note">フォームが表示されない場合は <a href="{esc(site["form_url"])}">こちら</a> から送れます。</p>
</section>"""
    render("contact", f'お問い合わせ - {site["title"]}', content, root)


def build_404():
    # GitHub Pages では 404.html はサイトの一番上に置く。リンクは絶対パスにできないのでホームへの案内だけ
    content = """<div class="page-head wrap"><h1>ページが見つかりません</h1></div>
<section class="wrap block prose"><p>URLが変わった可能性があります。<a href="{{root}}">ホーム</a>からお探しください。</p></section>"""
    page = (BASE.replace("{{page_title}}", "ページが見つかりません")
                .replace("{{description}}", "").replace("{{nav_regions}}", "")
                .replace("{{head_extra}}", "").replace("{{scripts}}", "")
                .replace("{{content}}", content).replace("{{root}}", BASE_PATH))
    (OUT / "404.html").write_text(page, encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    build_home()
    for r in REGIONS:
        build_region(r)
    for slug in CITY:
        build_city(slug)
    build_about()
    build_contact()
    build_404()
    n = len(list(OUT.rglob("*.html")))
    print(f"できました: _site/ に {n} ページを書き出しました")


if __name__ == "__main__":
    main()
