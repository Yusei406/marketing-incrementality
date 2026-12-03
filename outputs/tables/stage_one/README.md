# 第一版の集計表

`python scripts/stage_one/build.py` で元CSVから再生成する。全標本の結果であり、未使用標本による配信方策評価とは区別する。

| ファイル | 内容 |
| --- | --- |
| average_effects.csv | 両メールの購入・購入金額・訪問の平均差と通常95%CI |
| subgroup_effects.csv | history高低の購入・金額、newbie 0/1の購入。各セルの人数・合計・平均・効果 |
| interaction_family.csv | 当初の購入率4交互作用を全て開示。通常95%CI、Holm p値、Bonferroni族全体95%CI |
| revenue_interactions.csv | history高低の金額効果差。補足診断、通常95%CI、多重性未調整 |
| manifest.json | データ・旧ロック・追加コードのハッシュ、閾値、補正方法 |

conversionとvisitのCSVは0〜1の率単位。図・文章では1,000倍する。spendはUSD／顧客1人。層間差は各層内の効果の差であり、層人数で再加重した全体への寄与ではない。

post_campaign_total_over_incrementは「配信後の観測平均を全て効果とみなした場合／実験の平均差」という説明用の点推定。実際の広告クリック帰属の誤差でも、個人別の因果分類でもない。
