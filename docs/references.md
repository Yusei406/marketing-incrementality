# 参照資料と今回の実装の位置づけ

確認日：2026-12-03（日本時間）。参照したページ本文・図・コードは成果物に転載していない。

| 資料 | 今回の用途 |
| --- | --- |
| Blake, Nosko, Tadelis (2015), *Consumer Heterogeneity and Paid Search Effectiveness: A Large-Scale Field Experiment*, Econometrica 83(1), 155–174. [刊行版 DOI](https://doi.org/10.3982/ECTA12423)／[NBER作業論文](https://www.nber.org/papers/w20171) | 広告と購入の相関だけでは追加効果を説明できないという問題意識。実験・データ・推定結果は再現しない。 |
| Kevin Hillstrom (2008), [原公開記事](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) | データの対象・割り当て・変数・2週間の定義。原公開の分析募集を確認。 |
| Hillstrom (2008), [入賞分析の紹介](https://blog.minethatdata.com/2008/05/best-answer-e-mail-analytics-challenge.html) | Nicolas/Nicholas Radcliffeの分析が原主催者の入賞作であることの確認。 |
| Nicholas Radcliffe / Stochastic Solutions (2008), [Hillstrom's MineThatData Email Analytics Challenge: An Approach Using Uplift Modelling](https://www.stochasticsolutions.com/pdf/HillstromChallenge.pdf) | Table 1–2の群人数・丸めた集計の照合、購入の少なさ・金額の不確かさを考慮。 |
| [scikit-uplift fetch_hillstrom](https://www.uplift-modeling.com/en/latest/api/datasets/fetch_hillstrom.html)／[取得実装](https://www.uplift-modeling.com/en/latest/_modules/sklift/datasets/datasets.html#fetch_hillstrom) | 変数定義の補助、公式ライブラリが参照するS3ミラーと元CSVの照合。 |
| scikit-learn, [Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) | 分割後の前処理学習、Pipelineによる漏洩防止。実行版はrequirements.txtに固定。 |
| GRF, [Policy learning](https://grf-labs.github.io/grf/articles/policy_learning.html) | 学習と方策価値評価の標本を分ける考え方。GRFの木・因果フォレスト・DR推定は実装しない。 |

既存入賞作はアップリフトモデルとキャンペーン比較を扱う。当初の発展編で追加したのは、購入確率順位と増分順位を同じモデル対・同じ配信容量で比べる主比較、固定した70/30分割・seed・30%シナリオ、候補全体を分母とする方策価値、直接paired差の区間、コードと文書の再現確認である。入賞作の「再現完了」や新しい推定手法の発明とは主張しない。

照合上の留意点：原データの購入率・訪問率・群人数は入賞作Table 1–2と丸めの範囲で一致した。一方、購入金額平均は今回Mens 1.422617 USD、Womens 1.077202 USD、対照0.652789 USDであり、PDF Table 2の1.41 / 1.07 / 0.65とは最初の2群で通常の小数2桁丸めが一致しない。約0.01 USDの表示差の理由は確認できないため、完全一致とは主張しない。原配布CSVと公式ライブラリミラーは全値・行順が一致するため、今回の数値は取得ファイルからの計算を優先する。

生データの再配布ライセンスと各ソフトウェアのライセンスは別物。ライブラリのMIT/BSD等の表示をデータの再配布許諾に読み替えない。

現行版は平均効果と過去購入額別の追加効果を中心に再構成した。層間差に対する4比較のHolm補正とBonferroni同時区間、購入金額の補足確認を加えた。結果確認後の焦点選択であり、既存入賞分析にも履歴別の検討があるため、新規の学術的発見とは主張しない。

多重比較の方法：[R公式stats::p.adjust文書](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html)。Holm法の家族内誤差制御を参照し、Pythonでstep-down調整を実装した。信頼区間は別途Bonferroni法で計算する。
