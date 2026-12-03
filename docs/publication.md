# GitHub公開記録

公開先：https://github.com/Yusei406/marketing-incrementality

2026-12-03、本人の公開指示に基づきPublicリポジトリを作成。GitHub連携からコード・図表・文書を登録する。通常のGit pushはCLI認証がないため使用していない。

## 分析履歴の保存

GitHub上の公開コミットと、ローカルで評価前から保存した分析コミットは別の履歴となる。元の分析履歴と全4タグは `provenance/analysis-history.bundle` に保存した。これは元の履歴の保全であり、GitHub上で事前公開していたことを意味しない。

READMEの再現手順の最初に次を実行し、照合に必要な元コミットを取り込む。

```bash
git bundle unbundle provenance/analysis-history.bundle
```

元のタグも付いた独立リポジトリとして確認する場合：

```bash
git clone provenance/analysis-history.bundle ../marketing-analysis-history
```

現行文書の再生成は `python scripts/stage_one/build.py` を使う。元の `run_analysis.py report` は当初版の文章を生成するため、最後に現行版の生成を行うこと。

公開対象に生データ・顧客別ファイル・モデル・認証情報を含めない。既存の卒論リポジトリは変更していない。
