# 公開内容と再現方法

公開対象は分析コード・集計結果・図・方法の説明。生データ・顧客別ファイル・学習済みモデルは同梱しない。

READMEに従って元データを取得し、`python scripts/stage_one/build.py` で集計・図表・文章を再生成する。整合性は `python scripts/stage_one/verify.py` で確認する。

元の分析計画、設定、評価ロック、方策比較の集計結果は保持し、`provenance/baseline_checksums.json` のSHA-256と照合する。元のGit履歴を取り込む必要はない。この照合はファイルの不変性を確認するもので、事前登録や第三者による事前公開の証明ではない。

旧版の文章生成は `scripts/run_analysis.py report`、現行版は `scripts/stage_one/build.py`。旧版を実行した場合は最後に現行版を再生成する。
