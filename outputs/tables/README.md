# 集計表の案内

CSVの推定値は丸める前の計算結果を12有効桁で保存。顧客別の表は含めない。

| ファイル | 内容・単位 |
| --- | --- |
| data_audit.json / download_manifest.json | 元データ監査・取得来歴・チェックサム |
| split_summary.json | 3群の開発／最終人数と分割のハッシュ |
| development_metrics.csv / cv_candidates.csv | 開発CV・C・確率予測診断。C選択と同じfold |
| development_manifest.json / evaluation_lock.json | 開発記録・評価前の仕様とモデルのハッシュ |
| stability.csv / power_diagnostics.csv | 開発再学習の選定安定性・仮定を置いたMDE |
| group_summary.csv | 全標本、群別人数・購入者数・購入率・金額・訪問率 |
| average_effects.csv | 全標本の平均差。conversion/visitは0〜1単位、spendはUSD／候補者 |
| balance.csv / assignment_diagnostic.json | 事前属性SMD・群人数比。無作為化の証明ではない |
| spending_concentration.csv | 全標本、群別の高額購入寄与 |
| subgroups.csv / subgroup_interactions.csv | 事前定義層の効果と層間差。購入率は0〜1単位 |
| policy_values.csv | 最終標本の方策価値。購入は候補1,000人あたり、金額は候補1人あたりUSD |
| policy_contrasts.csv | 同じ標本・抽出での方策差。primary=Trueが唯一の主比較 |
| ranking_overlap.csv / ranking_bins.csv | 最終特徴量のみでの順位の重なり・十分位の集計 |
| final_prediction_metrics.csv | 最終割り当て群内での確率予測診断。主評価は方策価値 |
| full_policy_checks.csv | 最終標本の全員IPW・直接IPW・群平均差・非配信0の照合 |
| evaluation_manifest.json | 初回最終評価の実行環境・時間・ロック |

`ci_low/ci_high`：平均差はWelch、方策値・方策差は割り当て群内paired bootstrapのpercentile区間。サブグループ間差は独立セル分散和による正規近似。いずれも95%、副比較の多重性未調整。
