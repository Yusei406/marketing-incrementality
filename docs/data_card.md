# Hillstromデータカード

## 出典と取得

- 公開者：Kevin Hillstrom / MineThatData。[2008-03-20の原公開説明](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html)。
- 原ファイル：[Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv](http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv)。
- 取得：2026-12-03（日本時間）。UTC時刻・取得URL・リダイレクト先・失敗記録は[download_manifest.json](../outputs/tables/download_manifest.json)。HTTPSは503、原ドメインのHTTPで取得できた。以後SHA-256で変更を検出する。ハッシュ自体が権利や実験設計を保証するわけではない。
- 元ファイル3,964,977 bytes、64,000行、12列。CSV本文は改行CRLF。
- SHA-256：`0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`。
- [scikit-upliftの取得関数](https://www.uplift-modeling.com/en/latest/_modules/sklift/datasets/datasets.html#fetch_hillstrom)が参照する[ミラー](https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz)443,070 bytesとも、全値・型・行順が一致した。gzip SHA-256：`bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`。
- 代替経路：取得スクリプトは原URLが両方失敗した場合にミラーを使用し、数値の小数表記・CRLFを戻すことで**原ファイルとバイト単位で同じSHA-256**を復元する。元・ミラーいずれも変更があれば停止する。別の配布ファイルを無検証に混用しない。

## 対象・介入・分析単位

直近12か月に購入した顧客64,000人。原説明によれば各1/3をMens商品メール、Womens商品メール、非配信に無作為割り当て。追跡は2週間。分析単位は顧客を表す元の1行。個人を識別するIDや開封・クリック・費用はない。店舗名や実験実施日の詳細、割り当てコードやログはこのファイルから確認できない。

| 群 | 人数 | 開発用 | 最終評価用 |
| --- | ---: | ---: | ---: |
| Mens E-Mail | 21,307 | 14,914 | 6,393 |
| Womens E-Mail | 21,387 | 14,970 | 6,417 |
| No E-Mail | 21,306 | 14,914 | 6,392 |

各2群に限定した効果推定の設計確率は1/2。実際の群人数比や元の1/3ではない。効果は配信対象への割り当てITTであり、閲覧・開封の効果ではない。

## 変数

| 列 | 読込型 | 原定義・時点 | モデルでの扱い |
| --- | --- | --- | --- |
| recency | int64 | 最終購入からの月数、1〜12、施策前 | 標準化 |
| history_segment | object | 過去1年間購入額の7区分、施策前 | historyと重複するため除外 |
| history | float64 | 過去1年間購入額USD、29.99〜3,345.93 | log1p後に標準化 |
| mens | int64 | 過去1年のMens商品購入有無 | 二値。性別ではない |
| womens | int64 | 過去1年のWomens商品購入有無 | 二値。性別ではない |
| zip_code | object | Urban / Suburban / Rural | one-hot |
| newbie | int64 | 過去12か月に新規顧客となったか | 二値。「施策後初回購入」ではない |
| channel | object | 過去1年の購入チャネル、Phone / Web / Multichannel | one-hot |
| segment | object | メールの割り当て群 | 処置列。説明変数に入れない |
| visit | int64 | 施策後2週間の訪問有無 | 補足アウトカム |
| conversion | int64 | 施策後2週間の購入有無 | 主アウトカム |
| spend | float64 | 施策後2週間の購入金額USD、0〜499 | 副アウトカム、非購入者の0を含む |

## 監査と処理

欠損0、conversionとspend>0の不一致0、購入あり・訪問なし0。完全一致の重複行6,562、採用7特徴量が同じ追加行7,791。独立した顧客の可能性があるため機械的に削除しない。ファイルのSHA-256＋元の1始まり行番号で内部IDを作り、群別分割を管理する。内部IDをモデルに入力しない。

[全列の型・カテゴリ・範囲・監査JSON](../outputs/tables/data_audit.json)／[分割の集計とハッシュ](../outputs/tables/split_summary.json)。監査では全データの欠損・範囲・論理整合性を確認し、方策比較の最終アウトカムは開発・選択に使用しない。

## 利用・再配布条件

原記事はデータの分析と結果の共有を呼びかける公開課題。ただし、取得CSV・原記事・参照したライブラリ説明で、行別データの再配布を認める明示的なデータライセンスは確認できなかった。公開取得できることを、あらゆる目的・再配布への包括的許諾とは解釈しない。

本プロジェクトは分析用にローカル取得し、出典を示した自作の集計結果・図・取得コードを公開対象とする。生データ、処理済み顧客行、ID付き分割、顧客別予測、学習済みモデルはGit・配布ZIPに含めない。コードのMITライセンスは第三者データに適用しない。利用条件について新情報が判明した場合は条件に合わせて更新する。
