# 中国・朝鮮史料対照年表 後漢から西晋の統一まで（168～280年）
168～280年の中国・朝鮮史料を、高句麗を軸に五列で対照する年表サイトのソースです。GitHub Pagesで公開しています（https://ushisuke.github.io/east-asia-history/ ）。

2026-12-27時点の旧サイト（v12）を基準に移行しました。旧サイトの認証情報・Git履歴、参照した写真、要件定義書、移行手順書は含めていません。

## ローカルで確認する
Python 3.12（Windowsの py -3.12 でも可）とNode.js（JS構文検証用）を使用する。

~~~sh
python -m venv .venv
# Windows PowerShell: .venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/check_records.py
node --check assets/app.js
python tools/build_pages.py --site-url https://example.github.io/ --strict-baseline
node --check assets/geography.js
python tools/check_geography.py
node tools/check_map_logic.cjs
python -m http.server 8000 --directory dist
~~~

ブラウザで http://127.0.0.1:8000/ を開く（Windowsではlocalhost指定だと接続ごとに約2秒待つことがある）。検索はfile://直接開きではなくHTTPで確認する。プロジェクトパス型での実際の公開は https://OWNER.github.io/REPOSITORY/ を指定する。公開先URLは仮決めしない。

## ファイルの役割
- source.html：既存の正本（基礎資料）。加筆用Pythonモジュールと組み合わせて生成する。
- additions.py / photo_audit.py / biography_audit.py / shirai_audit.py / goguryeo_stele.py：追加採録・校合の履歴。
- new_records.json：移行後に追加する記事。new_records.pyが検査して所定の場所に載せる。
- chronology.py / indexes.py / people_full.py / people_poc.py：暦法・索引・人物の生成。
- person_catalog.tsv / person_reading_review.json：人物正本・読み確認（321人全員確認済み。索引用の読み）。
- assets/：既存CSS/JS・異体字辞書（GitHub Pages用のパス調整済み）と所有者指定のアイコン（favicon.ico、favicon-32.png、apple-touch-icon.png、icon-192.png）。
- assets/count.js：GoatCounter公式のアクセス計測プログラム（count.v5.js、ISC License、無改変）。サイトコードと公式ハッシュはtools/build_pages.pyで指定し、一致しなければ生成を止める。
- geography.py / geography/：地図・地名索引の生成と正本。catalog.tsv（地名・異表記・種別）、locations.tsv（位置の区分・座標・典拠・留意点）、readings.tsv（小国名などの索引用読み）、reading_review.json（所有者が確認した読み。一致しない読みは画面に「暫定」と出る）、review.tsv（記事ごとの抽出の補正）、poc-locations.json（先行して調査した地名）、map-page.html（地図ページの本文）。
- assets/geography.js / geography.css / vendor/leaflet/：地図の画面と、サイト内に置いた地図プログラム（Leaflet）。背景地図はOpenStreetMapから読み込み、通信を許可するのはmap.htmlだけ。
- tools/check_geography.py / check_map_logic.cjs：地名・リンク・座標・通信制限・画面処理の検査（buildの後に実行）。
- tools/build_pages.py：既存生成器を呼び出し、URL・CSP・canonical・サイトマップ・ハッシュを生成し検査。
- baseline/records.json：v12の405件の照合基準。勝手に上書きしない。
- baseline/records-preview.json：既存記事の検証用JSON。**移行第1段階では読み取り専用**。
- tools/verify_release.py：信頼できるローカルマニフェストに基づく公開ファイル照合。
- tools/backup.py：全履歴と公開中の版をGitHubの外に保存し、復元できるか確かめる。手順はdocs/バックアップと復元.md。
- .github/workflows/：PR検証・公開承認・公開後検査・定期検査の実行候補。
- dist/：生成される配信ファイル（Git管理対象外）。

## 記事の追加
new_records.jsonの一覧に1件ずつ加える。原文と出典は原典で確認したものだけを入れる。

| 欄 | 内容 |
| --- | --- |
| id | 掲載場所に合わせた未使用のID。中国の年表はC、周辺諸族の年表はP、三国の年表はK-GOG-200-01の形、年代不詳はU、三国史記の補遺はK-U、その他の朝鮮史料はS |
| place | annual（年表）／undated（年代不詳）／korean-supp（三国史記の補遺）／supp-other（その他の朝鮮史料） |
| region | china／gog／silla／baekje／peoples |
| year | 年表の記事だけに付ける。168～280の数値 |
| date | 年代の確度。A～E |
| span | 年代の説明。年表以外の記事では必須 |
| title、source、url、original、translation、type | 見出し、出典、原典URL（https）、漢文原文、内容訳、史料の種別 |
| note | 注記。任意 |

三国の本紀の年表記事は、在位期間で参照している王の人物ページにも自動で載る。他の人物との関連付けはperson_catalog.tsvで行う。更新履歴はbuild.pyに書く。

## 記事の削除・取り消し
移行した405件は削除できない。追加した記事を取り消すと、公開処理は一度停止する。意図した削除であれば、所有者がActionsの「Publish Pages」で「Run workflow」を開き、停止時に表示された記事IDを「削除を認める記事ID」に入力して実行し、その後に公開を承認する。入力したIDと削除された記事が完全に一致しなければ公開されない。

## 運用
人物読み確認用・記事一覧のCSVは公開用ビルドでは生成せず、公開リポジトリにも含めない。所有者の依頼時のみ、公開作業フォルダ外で個別に生成する。GitHub Pagesは閲覧用の静的サイトであり、公開された内容や公開リポジトリのソースの取得・再加工そのものを禁止する仕組みではない。

所有者以外にリポジトリの変更権限を付けない。AIには原則GitHub認証情報を渡さず、ローカル作業ブランチの差分生成までを担当させ、所有者がpush、PR確認、merge、公開承認を行う。公開が完了するまで旧サイトを残す。運用開始後はGitHubを正本とし、二重更新しない。

© USHISUKE（現Siteの表示を維持）。公開ソースの二次利用許諾・第三者データの利用条件は別途所有者が確認・決定する。
