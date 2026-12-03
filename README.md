# 販促後の購入は、販促の成果なのか

**メールで本当に増えた購入を測り、過去購入額が高い顧客にも追加効果があるかを確かめる。**

Hillstromの公開実験データ（64,000人・3群・2週間）を使った再分析です。中心はMens商品メールと非配信の比較。複雑なモデルを使わず、無作為に割り当てた2群の差から効果を測ります。

## 1. メールには効果があった。ただし、配信後の購入すべてが成果ではない

| 比較 | 購入者数／各群の顧客1,000人 |
| --- | --- |
| メールなし | 5.73人 |
| メールあり | 12.53人 |
| 差＝メールによる純増 | **6.81人**（95%CI 5.00〜8.61人） |

![観測された購入とメールによる純増](outputs/figures/stage_one/01_observed_and_incremental.png)

メールを送らなかった群にも購入が生じています。この水準を差し引くと、メールによる追加購入は1,000人あたり約6.81人です。配信後の購入を全てメールの効果と数えると、この増分の約1.84倍になります。これは説明用の比較で、実際の広告管理画面の誤差を測った数字ではありません。

## 2. もともと買いやすい顧客にも、追加効果があった

過去購入額の高低に分け、**それぞれの層の中で**配信群と非配信群を比較しました。

| 過去1年の購入額 | メールなし | メールあり | メールによる純増 |
| --- | --- | --- | --- |
| 低い層 | 4.22 | 8.54 | **4.32** |
| 高い層 | 7.24 | 16.52 | **9.28** |

単位は各層・各群の顧客1,000人あたり。高い層は過去1年の購入額が157.22 USDを超える顧客。境界は当初の開発データで固定した中央値です。

**高購入額層は、非配信でも買いやすく、メールによる純増も大きい結果でした。** 純増の層間差は4.96人／1,000人。当初の4つの層別比較を考慮した区間は0.36〜9.55人です。

![購買履歴別の自然な購入と追加効果](outputs/figures/stage_one/02_history_and_increment.png)

「過去購入額が高い顧客だから販促は無駄」と決めつけず、**何もしなくても生じる購入と、施策で増える購入を分けて判断する**ことが、この分析の要点です。

## どこまで言えるか

- この掘り下げは既存結果を見て選んだ探索的分析です。4比較の補正は、主題を選んだことによる影響まで解消するものではありません。
- 購入金額の層間差とWomensメールでは、同じ傾向を明確には確認できませんでした。結論は今回のMensメールの購入有無に限ります。
- 高購入額そのものが効果を大きくした原因だとは言えません。個人ごとの「広告がなくても買った人」も特定できません。
- 広告クリック・開封・費用・長期効果は測っていません。eBay検索広告研究に着想を得ていますが、その再現でも新手法の提案でもありません。

## 詳細と再現

[分析レポート](docs/report_ja.md) · [面接説明メモ](docs/interview_notes_ja.md) · [データと利用条件](docs/data_card.md) · [今回の方針と探索性](docs/stage_one_plan.md) · [検証記録](docs/stage_one_validation.md)

```bash
git bundle unbundle provenance/analysis-history.bundle
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_data.py --verify-mirror
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m unittest discover -s tests/stage_one -v
python scripts/stage_one/build.py
python scripts/stage_one/verify.py
```

Python 3.12・CPU。図の日本語表示にはNoto Sans CJK JP等が必要です。Ubuntuでは`fonts-noto-cjk`、Macではヒラギノ角ゴシックも利用できます。Linuxで再現確認済み。図表と文章は元CSVから計算した集計値から生成します。データの明示的な再配布許諾は確認できないため、生データ・顧客別予測は同梱しません。[コードのライセンス](LICENSE)は第三者データには適用しません。

## 発展編と制作過程

当初の配信先モデル比較では、増分効果順が購入確率順を上回る明確な証拠は得られなかった。30%配信時の差は-2.03［-4.22, 0.16］件／候補1,000人。結果は[発展編](docs/appendix/policy_report_ja.md)に保存している。

当初の主比較を変更して成功したことにはせず、分析の経緯・元の計画・Gitタグを保持しています。独自性は既知のデータを使った問いの整理、因果効果の説明、層間差と不確かさの検証にあります。AI補助を用いて制作しており、本人が全工程を単独実装したという主張はしません。

## English overview

This reanalysis of the Hillstrom randomized email experiment separates observed purchases from incremental purchases. The Mens campaign increased purchases by **6.81 per 1,000 customers** (95% CI 5.00–8.61). A retrospective subgroup analysis found a larger purchase-rate effect among customers with higher historical spending: difference **4.96 per 1,000**, with a Bonferroni family-wise 95% interval of 0.36–9.55 across four originally specified interactions. This does not establish profit, individual causal effects, or universally superior targeting. The earlier, inconclusive model-based policy comparison remains available.
