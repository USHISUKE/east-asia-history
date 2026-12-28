# このリポジトリでのAI作業ルール
- 目的は168～280年の史料対照年表の保全・研究・閲覧。既存の五列、記事ID、紀年分類、漢文原文、日本語内容訳、書名・巻・紀伝・典拠URL、相互リンク、人物読み、索引を保つ。
- 作業は所有者が指定した作業ブランチ（または認証のないローカル作業コピー）に限定。mainへの直接書き込み、force push、rulesetや環境承認・通知設定の変更、merge、公開承認をAIが行わない。記事の削除を認める入力（Publish Pagesの「削除を認める記事ID」）も所有者だけが行う。公開URL・リポジトリの変更は所有者が確認する。
- 史料の年代を未確認のまま埋めない。外部研究の判断と原史料本文を区別。対象年外の参考史料を年次事件に混入しない。
- 出典と根拠を記録し、既存ID・原文変更/削除が必要なら理由と影響範囲をPRに明記。baselineは検証の基準で、検査を通すためだけに書き換えない。
- 現段階の正本はsource.html＋採録モジュール＋new_records.json＋人物データ＋geography/（地名）。新しい記事はnew_records.jsonに加える（README参照）。baseline/records-preview.jsonは検証用。構造化データ正本への移行は別途受入検証を通してから行う。distを手編集せず生成する。
- 地名の位置は区分A～Eで示し、座標を持つのはA・B・Dだけ。根拠なしに区分を上げない。地名の読みは所有者が確認するまで「索引用・暫定」とし、geography/reading_review.jsonへAIの判断で追加しない。地図・地名検索の入力語をURLや計測に渡さない。
- CSVはサイトのリンク・dist・公開リポジトリに一切含めない。所有者が個別依頼したときだけ公開作業フォルダ外へ出力し、個別に渡す。公開用ビルドはCSVへのリンク、配信CSVを拒否する。人物読みはperson_reading_review.jsonとの一致を確認し、未確認の新規・変更データを自動で確認済みにしない。共通ヘッダー・favicon・Apple touch iconは所有者指定の画像を維持する。
- tools/check_records.py、node --check（app.js、geography.js）、tools/build_pages.py、tools/check_geography.py、tools/check_map_logic.cjsの検証を行い、追加/修正/削除ID・史料根拠・テスト結果・未確認事項を報告する。
- APIキー、個人情報、未公開メモ、写真、権利未確認の転載物をcommitしない。外部に書き込みや公開をしない。
