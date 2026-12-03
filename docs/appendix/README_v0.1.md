# 買いそうな顧客への販促は、追加購入を生むのか

**同じ人数にメールを送るなら、購入確率順と増分効果順のどちらがよいか。**

Hillstromの公開メール実験（64,000人・3群・2週間）を用い、予測と因果効果を分けて検証した分析プロジェクトです。eBay検索広告研究の問題意識に着想を得た独立した再分析であり、同論文の再現ではありません。

**主結果：増分効果順が購入確率順を上回る明確な証拠は得られなかった。** 配信率30%での「増分効果順−購入確率順」は、候補1,000人あたり **-2.03［-4.22, 0.16］件**（95%信頼区間）。全体平均ではMensメールの購入率差は **0.681ポイント**ですが、それだけで配信先選択の優劣は決まりません。

![主比較：同じ人数への配信](../../outputs/figures/04_primary_comparison.png)

| 配信方策 | 増分購入／候補1,000人［95%CI］ |
| --- | --- |
| 無作為（期待値） | 2.06［1.13, 3.00］ |
| 過去購入額順 | 4.07［1.88, 5.95］ |
| 購入確率順 | 3.75［1.72, 5.94］ |
| 増分効果順 | 1.72［0.16, 3.29］ |

主比較はMens vs No E-Mail。最終評価用の12,785人から各3,835人を選ぶ設定です。無作為は同人数を選ぶ場合の期待値。分母は**配信候補全体**であり、配信人数ではありません。区間は学習モデルと選定を固定した2,000回のpaired bootstrapです。

## 何を示すプロジェクトか

- 原公開元と公式ライブラリのデータを照合し、元の行・重複を保持。
- 開発70%／最終30%を先に固定し、前処理とCVを開発内に限定。
- 同じ正則化ロジスティックT-learnerから購入確率mu1と増分tauを算出。
- モデルの予測値の合計ではなく、無作為割り当てと観測結果によるIPWで配信方策を評価。
- 配信率30%の差を主比較に固定し、不確かさ・売上・副比較も報告。

これは新しい推定手法の提案ではありません。既存手法を事業上の問いに合わせ、同条件の比較・検証・説明として実装したものです。

## 読む順番

1. [分析レポート](../report_ja.md)：方法・全結果・解釈・限界
2. [データ説明と利用条件](../data_card.md)／[評価前の分析計画](../analysis_plan.md)
3. [面接説明メモ](../interview_notes_ja.md)／[再現・検証記録](../validation.md)
4. [集計表一覧](../../outputs/tables/README.md)／[参照資料](../references.md)

## 再現する

Python 3.12、CPU。Git履歴・`evaluation-locked`タグを含むリポジトリで実行してください。生データ・モデル・顧客別予測は同梱しません。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_data.py --verify-mirror
python scripts/run_analysis.py audit
python scripts/run_analysis.py develop
PYTHONPATH=src python -m unittest discover -s tests -v
python scripts/run_analysis.py evaluate
python scripts/run_analysis.py report
python scripts/verify_results.py
```

配布ZIPからの場合は、[公開準備・復元手順](../publication.md)のGit bundle復元を先に行います。保存済みのロックを上書きする`freeze`は再現時には実行しません。環境差でモデルのバイト列が変わった場合は停止し、元のロックを保持したうえで原因を確認します。

参照環境での開発処理は約2.9秒、最終集計・2,000回bootstrapは約0.8秒。インストール・取得・描画時間を除きます。

## 限界と公開範囲

購入は稀で、配信方策の差の精度は限られます。区間が0を含む場合は同等性の証明ではありません。信頼区間は学習標本・再学習・新しい候補集合での閾値選択の不確かさを全面的には含みません。既存顧客・2週間の特定メールの結果であり、現在の広告市場や長期利益への一般化はしません。

データの明示的な再配布ライセンスは確認できないため、取得コードと集計結果のみを公開対象とします。自作コードはMIT（[LICENSE](../../LICENSE)）。第三者データ・文献・図表の権利は対象外です。AI補助を使って制作しており、本人がすべてを単独実装したという主張はしません。

## English overview

An independent reanalysis of the Hillstrom randomized email experiment compares purchase-probability and incremental-effect targeting at the same 30% capacity. Regularized logistic T-learners are trained on a 70% development split and evaluated on untouched 30% outcomes using design-probability IPW. The primary difference is **-2.03 additional purchases per 1,000 candidates (95% CI -4.22, 0.16)**. This is not an eBay replication, a novel uplift algorithm, or evidence of realized profit. Raw data and individual predictions are excluded.
