"""Figures and prose rendered from saved aggregate results, never manual numbers."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COLORS = {'random':'#8b95a5','history':'#d49a37','purchase':'#246aa5','uplift':'#09867f'}
LABELS = {'random':'Random (expected)','history':'Past-spend rank','purchase':'Purchase-probability rank','uplift':'Incremental-effect rank'}
JA = {'random':'無作為（期待値）','history':'過去購入額順','purchase':'購入確率順','uplift':'増分効果順'}


def md_table(headers, rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)


def ci(row, scale=1, digits=2):
    return f"{row['estimate']*scale:.{digits}f}［{row['ci_low']*scale:.{digits}f}, {row['ci_high']*scale:.{digits}f}］"


def statement(row):
    if row['ci_low']>0:
        return '増分効果順の方が購入確率順より追加購入を増やす結果だった'
    if row['ci_high']<0:
        return '購入確率順の方が増分効果順より追加購入を増やす結果だった'
    return '増分効果順が購入確率順を上回る明確な証拠は得られなかった'


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
        'axes.labelsize':10,'figure.facecolor':'#ffffff','axes.facecolor':'#ffffff',
        'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
        'axes.edgecolor':'#b8c0ca','grid.color':'#e4e8ed','grid.linewidth':.7,
        'savefig.dpi':180,'figure.dpi':120,'svg.hashsalt':'marketing-incrementality'})


def forest(ax, frame, labels, scale=1, colors=None):
    for j,(_,row) in enumerate(frame.iterrows()):
        point,lo,hi = [float(row[k])*scale for k in ['estimate','ci_low','ci_high']]
        color = colors[j] if colors else '#09867f'
        ax.errorbar(point,j,xerr=[[point-lo],[hi-point]],fmt='o',color=color,capsize=4,ms=6,lw=2)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.axvline(0,c='#6e7785',lw=1)
    ax.grid(axis='x')
    ax.set_axisbelow(True)
    ax.margins(y=.3)


def figures(root,t):
    style()
    out=root/'outputs/figures'
    out.mkdir(exist_ok=True,parents=True)
    def save(fig,name):
        fig.savefig(out/f'{name}.png',bbox_inches='tight',facecolor='white')
        fig.savefig(out/f'{name}.svg',bbox_inches='tight',metadata={'Date':None})
        plt.close(fig)
    eff=t['average_effects']
    fig,axes=plt.subplots(1,2,figsize=(11,3.8),layout='constrained')
    for ax,y,scale,label in [(axes[0],'conversion',1000,'Additional purchases / 1,000 candidates'),
                             (axes[1],'spend',1,'Additional spend / candidate (USD)')]:
        f=eff[eff.outcome==y]
        forest(ax,f,['Mens vs no email','Womens vs no email'],scale)
        ax.set_xlabel(label)
    fig.suptitle('Average assignment effect | Full experimental sample',fontweight='bold')
    fig.supxlabel('95% Welch intervals; all customers, including non-purchasers. Two-week outcomes.',fontsize=9)
    save(fig,'01_average_effects')

    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for ax,campaign in zip(axes,['Mens E-Mail','Womens E-Mail']):
        f=t['ranking_bins'].query('campaign == @campaign').pivot(index='uplift_decile',columns='purchase_decile',values='n')
        im=ax.imshow(f.values,origin='lower',cmap='Blues',extent=[.5,10.5,.5,10.5],aspect='equal')
        overlap=t['ranking_overlap'].query('campaign == @campaign').iloc[0]
        ax.set_title(f"{campaign} | Top-30% overlap {overlap.overlap_fraction:.1%}")
        ax.set_xlabel('Purchase-probability rank decile (10 = highest)')
        ax.set_ylabel('Incremental-effect rank decile')
        ax.set_xticks([1,3,5,7,10]);ax.set_yticks([1,3,5,7,10])
        fig.colorbar(im,ax=ax,shrink=.75,label='Number of candidates')
    fig.suptitle('Do the two rankings select the same customers?',fontweight='bold')
    fig.supxlabel('Final-set features and fixed model scores; no outcome-based selection. Aggregated counts only.',fontsize=9)
    save(fig,'02_rankings')

    val=t['policy_values'];con=t['policy_contrasts']
    fig,axes=plt.subplots(1,2,figsize=(11,4.6),layout='constrained',sharey=True)
    for ax,campaign in zip(axes,['Mens E-Mail','Womens E-Mail']):
        for policy in COLORS:
            f=val.query('campaign == @campaign and outcome == "conversion" and policy == @policy').sort_values('q')
            x=f.q_effective.to_numpy()*100
            ax.plot(x,f.estimate,marker='o',ms=4,lw=2,color=COLORS[policy],label=LABELS[policy])
            ax.fill_between(x,f.ci_low,f.ci_high,color=COLORS[policy],alpha=.10)
        ax.axvline(30,color='#6e7785',ls='--',lw=1)
        ax.axhline(0,color='#6e7785',lw=1)
        ax.set_title(campaign);ax.set_xlabel('Share of candidates selected (%)');ax.grid(axis='y')
    axes[0].set_ylabel('Additional purchases / 1,000 candidates')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='outside lower center',ncol=2,frameon=False,fontsize=9)
    fig.suptitle('Delivery capacity and incremental purchases | Final evaluation',fontweight='bold')
    # Keep the interval note above the panels so it does not collide with the legend.
    fig.suptitle('Delivery capacity and incremental purchases | Final evaluation\n'
                 'Pointwise 95% paired bootstrap bands; not simultaneous intervals.',fontweight='bold')
    save(fig,'03_policy_curve')

    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained',gridspec_kw={'width_ratios':[1.25,1]})
    f=val.query('campaign == "Mens E-Mail" and outcome == "conversion" and q == 0.3').set_index('policy').loc[list(COLORS)].reset_index()
    forest(axes[0],f,[LABELS[p] for p in COLORS],colors=list(COLORS.values()))
    axes[0].set_title(f"Mens | {int(f.iloc[0].selected_n):,} / {int(f.iloc[0].n_candidates):,} selected")
    axes[0].set_xlabel('Additional purchases / 1,000 candidates')
    d=con[con.primary==True]
    forest(axes[1],d,['Uplift minus\npurchase rank'],colors=['#283b53'])
    axes[1].set_xlabel('Difference / 1,000 candidates')
    axes[1].set_title('Primary contrast | Direct paired interval')
    fig.suptitle('Same delivery capacity: the primary 30% comparison',fontweight='bold')
    fig.supxlabel('Final sample only. 95% percentile intervals; 2,000 paired bootstrap draws. Candidate denominator.',fontsize=9)
    save(fig,'04_primary_comparison')

    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained',sharex=True)
    for ax,campaign in zip(axes,['Mens E-Mail','Womens E-Mail']):
        f=val.query('campaign == @campaign and outcome == "spend" and q == 0.3').set_index('policy').loc[list(COLORS)].reset_index()
        forest(ax,f,[LABELS[p] for p in COLORS],colors=list(COLORS.values()))
        ax.set_title(campaign);ax.set_xlabel('Additional spend / candidate (USD)')
    fig.suptitle('Revenue is a separate outcome | Policies trained on purchase probability',fontweight='bold')
    fig.supxlabel('Final sample, 30% capacity; 95% paired bootstrap intervals. Costs and margins are not observed.',fontsize=9)
    save(fig,'05_revenue')


def render(root,cfg):
    root=Path(root)
    t={p.stem:pd.read_csv(p) for p in (root/'outputs/tables').glob('*.csv')}
    figures(root,t)
    primary=t['policy_contrasts'].loc[t['policy_contrasts'].primary==True].iloc[0]
    verdict=statement(primary)
    mens=t['average_effects'].query('campaign == "Mens E-Mail" and outcome == "conversion"').iloc[0]
    women=t['average_effects'].query('campaign == "Womens E-Mail" and outcome == "conversion"').iloc[0]
    policies=t['policy_values'].query('campaign == "Mens E-Mail" and outcome == "conversion" and q == 0.3')
    ptable=md_table(['配信方策','増分購入／候補1,000人［95%CI］'],
                     [(JA[r.policy],ci(r)) for _,r in policies.iterrows()])
    gs=t['group_summary']
    gtable=md_table(['割り当て','人数','購入者数','購入率','平均購入金額（USD）','訪問率'],
        [(r.arm,f'{r.n:,}',r.purchase_events,f'{r.purchase_rate:.3%}',f'{r.mean_spend_usd:.3f}',f'{r.visit_rate:.2%}') for _,r in gs.iterrows()])
    overlap=t['ranking_overlap'].query('campaign == "Mens E-Mail"').iloc[0]
    state=json.loads((root/'outputs/tables/development_manifest.json').read_text())
    ev=json.loads((root/'outputs/tables/evaluation_manifest.json').read_text())
    count=int(policies.iloc[0].n_candidates);selected=int(policies.iloc[0].selected_n)
    readme=f'''# 買いそうな顧客への販促は、追加購入を生むのか

**同じ人数にメールを送るなら、購入確率順と増分効果順のどちらがよいか。**

Hillstromの公開メール実験（64,000人・3群・2週間）を用い、予測と因果効果を分けて検証した分析プロジェクトです。eBay検索広告研究の問題意識に着想を得た独立した再分析であり、同論文の再現ではありません。

**主結果：{verdict}。** 配信率30%での「増分効果順−購入確率順」は、候補1,000人あたり **{ci(primary)}件**（95%信頼区間）。全体平均ではMensメールの購入率差は **{mens.estimate*100:.3f}ポイント**ですが、それだけで配信先選択の優劣は決まりません。

![主比較：同じ人数への配信](outputs/figures/04_primary_comparison.png)

{ptable}
主比較はMens vs No E-Mail。最終評価用の{count:,}人から各{selected:,}人を選ぶ設定です。無作為は同人数を選ぶ場合の期待値。分母は**配信候補全体**であり、配信人数ではありません。区間は学習モデルと選定を固定した2,000回のpaired bootstrapです。

## 何を示すプロジェクトか

- 原公開元と公式ライブラリのデータを照合し、元の行・重複を保持。
- 開発70%／最終30%を先に固定し、前処理とCVを開発内に限定。
- 同じ正則化ロジスティックT-learnerから購入確率mu1と増分tauを算出。
- モデルの予測値の合計ではなく、無作為割り当てと観測結果によるIPWで配信方策を評価。
- 配信率30%の差を主比較に固定し、不確かさ・売上・副比較も報告。

これは新しい推定手法の提案ではありません。既存手法を事業上の問いに合わせ、同条件の比較・検証・説明として実装したものです。

## 読む順番

1. [分析レポート](docs/report_ja.md)：方法・全結果・解釈・限界
2. [データ説明と利用条件](docs/data_card.md)／[評価前の分析計画](docs/analysis_plan.md)
3. [面接説明メモ](docs/interview_notes_ja.md)／[再現・検証記録](docs/validation.md)
4. [集計表一覧](outputs/tables/README.md)／[参照資料](docs/references.md)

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

配布ZIPからの場合は、[公開準備・復元手順](docs/publication.md)のGit bundle復元を先に行います。保存済みのロックを上書きする`freeze`は再現時には実行しません。環境差でモデルのバイト列が変わった場合は停止し、元のロックを保持したうえで原因を確認します。

参照環境での開発処理は約{state['development_seconds']:.1f}秒、最終集計・2,000回bootstrapは約{ev['evaluation_seconds']:.1f}秒。インストール・取得・描画時間を除きます。

## 限界と公開範囲

購入は稀で、配信方策の差の精度は限られます。区間が0を含む場合は同等性の証明ではありません。信頼区間は学習標本・再学習・新しい候補集合での閾値選択の不確かさを全面的には含みません。既存顧客・2週間の特定メールの結果であり、現在の広告市場や長期利益への一般化はしません。

データの明示的な再配布ライセンスは確認できないため、取得コードと集計結果のみを公開対象とします。自作コードはMIT（[LICENSE](LICENSE)）。第三者データ・文献・図表の権利は対象外です。AI補助を使って制作しており、本人がすべてを単独実装したという主張はしません。

## English overview

An independent reanalysis of the Hillstrom randomized email experiment compares purchase-probability and incremental-effect targeting at the same 30% capacity. Regularized logistic T-learners are trained on a 70% development split and evaluated on untouched 30% outcomes using design-probability IPW. The primary difference is **{primary.estimate:.2f} additional purchases per 1,000 candidates (95% CI {primary.ci_low:.2f}, {primary.ci_high:.2f})**. This is not an eBay replication, a novel uplift algorithm, or evidence of realized profit. Raw data and individual predictions are excluded.
'''
    (root/'README.md').write_text(readme,encoding='utf-8')
    atable=md_table(['比較','指標','差［95%CI］','単位'],
        [(r.campaign,r.outcome,ci(r,100 if r.outcome in ['conversion','visit'] else 1,3),
          'パーセントポイント' if r.outcome in ['conversion','visit'] else 'USD／対象者') for _,r in t['average_effects'].iterrows()])
    power=t['power_diagnostics']
    power_table=md_table(['比較','開発購入者（配信／対照）','平均差MDE／1,000人','方策差MDE仮定例／1,000人'],
        [(r.campaign,f'{r.development_events_treated}／{r.development_events_control}',f'{r.ate_mde_per_1000:.2f}',
          f'{r.policy_difference_mde_homogeneous_scenario_per_1000:.2f}') for _,r in power.iterrows()])
    model_table=md_table(['群','選択C','開発OOF log loss','一定予測 log loss','OOF Brier'],
        [(r.arm,r.C,f'{r.oof_log_loss:.5f}',f'{r.baseline_log_loss:.5f}',f'{r.oof_brier:.5f}') for _,r in t['development_metrics'].iterrows()])
    full30=t['policy_contrasts'].query('q == 0.3 and contrast == "uplift_minus_purchase"')
    contrast_table=md_table(['比較','指標','増分効果順−購入確率順［95%CI］','単位'],
        [(r.campaign,r.outcome,ci(r),r.unit) for _,r in full30.iterrows()])
    int_table=md_table(['比較','層（1−0）','購入率の効果差［95%CI］（ポイント）'],
        [(r.campaign,r.group,ci(r,100,3)) for _,r in t['subgroup_interactions'].iterrows()])
    conc_table=md_table(['群','最大購入金額（USD）','購入金額の上位5件寄与','上位10件寄与'],
        [(r.arm,f'{r.maximum_spend_usd:.2f}',f'{r.top_5_share:.1%}',f'{r.top_10_share:.1%}') for _,r in t['spending_concentration'].iterrows()])
    stab_table=md_table(['比較','方策','再学習時の上位30%重なり（3回の最小–最大）'],
        [(a,JA[p],f'{f.selected_overlap_fraction.min():.1%}–{f.selected_overlap_fraction.max():.1%}')
         for (a,p),f in t['stability'].groupby(['campaign','policy'])])
    report=f'''# 販促の増分効果と配信先選択 — 分析レポート

## 結論と意思決定

主比較では、{verdict}。30%の同人数配信での差は**{ci(primary)}件／候補1,000人**。これは採用したモデルと今回の評価標本での証拠であり、すべてのアップリフト手法の優劣を示さない。次の事業判断には、この差の区間と実際の配信費用・粗利率を合わせ、独立した追加実験で検証する必要がある。

平均効果と配信先選択は別の問いである。全標本のMens購入率差は{ci(mens,100,3)}ポイント、Womensは{ci(women,100,3)}ポイント。一方、方策の主評価はモデル学習に未使用の{count:,}人を用い、{selected:,}人の配信枠を比較する。

## データと監査

Hillstromが公表した直近12か月の購入者64,000人。Mensメール・Womensメール・非配信への無作為割り当て後、2週間の訪問・購入・購入金額を追跡。来歴と変数表は[データカード](data_card.md)、機械可読な監査は[JSON](../outputs/tables/data_audit.json)。欠損・購入と金額の不一致・購入と訪問の不一致は0。内容が同じ6,562行も別顧客であり得るため保持。

{gtable}
原ファイルの群人数は既存入賞分析のTable 1と一致。入賞分析のTable 2の丸めた購入率・訪問率・金額とも概ね一致する。論文の図・文章・コードは流用していない。

## 設計と識別

配信対象への割り当てに基づくITT。無作為化・干渉のないこと等を前提に効果を解釈する。公開説明の無作為化を独立に再監査できる割り当てログはない。群人数の比率・事前属性SMDは[診断表](../outputs/tables/balance.csv)で確認するが、均衡は無作為化の証明ではない。

3群内で70%／30%に固定分割。最終結果は前処理・CV・C選択・配信率設定に使用しない。特徴量は7事前属性、history_segmentはhistoryとの重複を避けて除外。データ監査と既存論文の集計は先に見ているため、事前登録・完全に未知のベンチマークとは呼ばない。

## 開発段階の確認

各群の正則化ロジスティック回帰を5-fold CVのlog lossで調整。対照モデルを共有し、同じモデル対からmu0・mu1・tau=mu1−mu0を算出する。mu0は非配信時購入確率、mu1は配信時購入確率、tauは特徴量で条件づけた平均効果の推定。個人の真の因果効果を観測したものではない。

{model_table}
OOF診断はCの選択と同じfoldを使うので独立性能ではない。開発標本だけから見積もった、両側5%・検出力80%の近似MDEは次の通り。

{power_table}
平均差MDEは群別率と予定最終人数による正規近似。方策差の列は、開発時の選定不一致率と顧客層によらない群別購入率を仮定した例であり、保証された検出力ではない。標本不足を理由に購入から訪問へ主指標を変更していない。

{stab_table}
選択C固定で開発各群の80%を3回再学習し、開発顧客上の選定の重なりを調べた診断。外部予測性能や因果効果の検証ではない。

## 平均効果（全標本）

{atable}
群平均差、Welchの95%信頼区間。金額は非購入者のゼロを含む。群別イベント数と標本数は上表・[平均効果CSV](../outputs/tables/average_effects.csv)参照。

![平均効果](../outputs/figures/01_average_effects.png)

## 同じ配信人数での方策評価（最終標本）

各候補iに対してZ_i=T_i Y_i/0.5−(1−T_i)Y_i/0.5とし、Δ(pi)=Σpi(X_i)Z_i/nを計算。nは各2群の最終候補全体。購入なら1,000倍、金額ならUSD／候補者で報告する。比較は候補の特徴量だけからfloor(nq)人を選択し、同点は内部IDで解決。無作為は同人数配信の期待値q_eff×mean(Z)。

{ptable}
主差は{ci(primary)}。各方策の別々の区間の重なりから判断するのでなく、同じ再標本化における差の95%区間を直接計算している。割り当て群内2,000回のpaired percentile bootstrap。モデル・対象者選定・閾値は固定し、学習標本選択や別の候補集合での閾値の不確かさを全面的に含めない。

![主比較](../outputs/figures/04_primary_comparison.png)

購入確率順と増分効果順の上位30%対象者の重なりは{overlap.overlap_fraction:.1%}（{int(overlap.overlap_n):,}／{int(overlap.selected_n):,}人）。順位の違い自体は因果効果の優位性の証拠ではない。

![順位比較](../outputs/figures/02_rankings.png)

![配信率と効果](../outputs/figures/03_policy_curve.png)
10/20/50/70/100%は補助。最も良いqを選び直していない。帯は点ごとの区間で、全曲線の同時信頼帯ではない。全員配信と非配信は異なる費用条件。全員IPWと同じ最終標本の直接IPWは一致し、非配信の増分は0。[検証表](../outputs/tables/full_policy_checks.csv)。全標本の平均差とは標本・推定式が異なる。

## 購入金額とWomens副比較

{contrast_table}
購入有無で学習した方策をそのまま金額で評価。金額最大化のモデルではない。Womensは主仕様を変更せず副分析として計算し、主結果に差し替えない。

![金額の副分析](../outputs/figures/05_revenue.png)

{conc_table}
外れ値は除外していない。高額購入の寄与と少ない購入事例により金額の区間は不安定になり得る。実際の粗利率m・メール1通費用cが別途分かる場合の期待利益差はm×Δ_spend−q_eff×cだが、このデータでは実測利益・ROIを報告しない。

## 事前定義した顧客層（副分析）

historyの高低は開発中央値、newbieは原定義の過去12か月の新規顧客。historyのlevel 1は中央値を厳密に超える層。各層の効果・人数・イベント数は[層別表](../outputs/tables/subgroups.csv)。

{int_table}
上表は層間の効果差そのものを計算。片方のみ有意であることを効果差の根拠にはしない。少数の副比較だが多重性未調整で、確証的なセグメント発見とは呼ばない。

## 解釈の範囲

既存顧客への特定のメール・2週間の結果に限る。実際の開封・クリック、現在の検索広告、他社・長期売上、個人の反実仮想には一般化しない。方策差はeBay論文の観察推定による過大評価を測ったものではない。モデル誤指定、稀な購入、分割・再学習不確かさ、未調整の副比較を残る課題として扱う。

研究上の貢献は既知の平均効果の新発見ではなく、問いを固定し、同じモデル対・同じ容量で選定を比較し、実験結果で検証し、判断できない範囲も示す実装である。[参考文献と既存研究との差分](references.md)、[検証記録](validation.md)、[変更履歴](change_log.md)参照。
'''
    (root/'docs/report_ja.md').write_text(report,encoding='utf-8')
    interview=f'''# 面接で説明するためのメモ

以下は説明の下書き。内容を理解・確認したうえで、自分が実際に担当した範囲に合わせて話す。

## 30秒

「買いそうな人にメールを送ることと、メールで追加購入を増やすことは同じなのかを調べました。公開された無作為化実験データで、購入確率順と増分効果順を同じ人数への配信条件で比較しました。学習に使っていない顧客で評価した主な差は、候補1,000人あたり{primary.estimate:.2f}件、95%区間は{primary.ci_low:.2f}〜{primary.ci_high:.2f}件です。{verdict}。予測精度と事業上の追加効果を分けて考えることを重視しました。」

## 2分の説明順

1. 動機：広告経由で買う人が多くても、広告なしで買う人もいる。限られた配信枠をどう使うかが問い。
2. データ：64,000人、3群無作為割り当て、2週間。Mens対非配信を主比較、Womensを副比較。
3. 方法：群別ロジスティック回帰から配信時購入確率と非配信時購入確率を推定。その差を増分効果のスコアにする。
4. 公平な比較：同じモデル対・同じ配信率30%・同じ未使用標本。最終結果を使って学習や配信先を決めない。
5. 評価：実験の観測結果と処置確率1/2を使ったIPW。方策差のpaired bootstrap区間を直接計算。
6. 結果：主差{ci(primary)}件／候補1,000人。全体にメールが効くことと、複雑な配信先選択が有利なことを分ける。
7. 限界：購入が少ない。学習や新規顧客集合の不確かさは区間に全面的には含まない。利益や長期効果は分からない。

## 想定質問

**なぜeBayの再現ではないのか。** データも介入も違うため。問題意識を参照した独立したメール施策の再分析。

**なぜ購入確率だけでは不足するのか。** 配信時に買いそうな人でも、非配信で同程度に買うなら追加効果は小さい。mu1とmu1−mu0は目的が異なる。ただし、この理屈だけで増分モデルの実証的優位を主張しない。

**本当の個人効果が分かるのか。** 同一人物の2つの反実仮想は同時に観測できない。スコアは特徴量で条件づけた平均効果の推定で、個人を確定分類するものではない。

**なぜe=1/2か。** 元は3群各1/3だが、指定メールと非配信の2群に限定すると条件付き確率は1/2。標本内の実際の割合に勝手に置き換えない。

**1,000人の分母は何か。** メールを送る人だけでなく、配信候補全体。30%なら約300通。比較対象も同じ配信人数。

**CIが0を含む場合は何が言えるか。** 優越性が明確でない。同等性の証明でも、すべての増分モデルに価値がないという意味でもない。

**なぜ単純なモデルか。** 稀な購入で複雑性を上げる前に、説明可能な基準を完成させるため。最終評価で負けてからモデルを変更すると公平な検証にならない。

**売上や利益は増えたか。** 購入金額は別の副指標として評価。費用・粗利率は観測されないので実測利益は言えない。

**AIをどう使ったか。** テーマの問題意識・求める分析方針を提示し、ChatGPTの補助で取得・実装・検証・文書草案を作成した。自分がコードの全行を独力で書いたとは説明しない。本人による理解確認・結果の解釈・レビューの範囲は実際の作業に合わせて話す。

## 自分で確認する4項目

- 紙で4人のIPWを計算し、分母とeを説明できる。
- `data.py` → `model.py` → `workflow.py` のデータの流れを追える。
- 主図の点・区間・単位・全標本との違いを説明できる。
- 主結果から導ける判断と、追加実験が必要な判断を言い分けられる。
'''
    (root/'docs/interview_notes_ja.md').write_text(interview,encoding='utf-8')
