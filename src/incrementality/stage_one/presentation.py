"""Japanese explanations and figures, sourced only from calculated aggregate tables."""
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def ci(row,scale=1,digits=2,sim=False):
    a,b=('simultaneous_ci_low','simultaneous_ci_high') if sim else ('ci_low','ci_high')
    return f"{row['estimate']*scale:.{digits}f}［{row[a]*scale:.{digits}f}, {row[b]*scale:.{digits}f}］"


def tab(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)


def style():
    for name in ['Noto Sans CJK JP','Hiragino Sans','Yu Gothic']:
        try:
            font_manager.findfont(name,fallback_to_default=False)
            break
        except ValueError:
            continue
    else:
        raise RuntimeError('Install a Japanese font: Noto Sans CJK JP (fonts-noto-cjk on Ubuntu).')
    plt.rcParams.update({'font.family':name,'font.size':11,'axes.titlesize':13,
        'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,
        'axes.spines.left':False,'axes.edgecolor':'#c2c9d0','grid.color':'#e1e7ec',
        'figure.facecolor':'white','axes.facecolor':'white','savefig.dpi':170,
        'svg.hashsalt':'marketing-stage-one','svg.fonttype':'path'})


def figures(root,averages,subgroups,family,revenue):
    style();out=root/'outputs/figures/stage_one';out.mkdir(exist_ok=True,parents=True)
    def save(fig,name):
        fig.savefig(out/f'{name}.png',bbox_inches='tight')
        fig.savefig(out/f'{name}.svg',bbox_inches='tight',metadata={'Date':None})
        plt.close(fig)
    m=averages.query('campaign == "Mens E-Mail" and outcome == "conversion"').iloc[0]
    fig,ax=plt.subplots(figsize=(10,4.7),layout='constrained')
    vals=[m.mean_control*1000,m.mean_treated*1000,m.estimate*1000]
    labels=['メールなし\n観測された購入','メールあり\n観測された購入','差＝メールによる純増\n推定値と95%信頼区間']
    colors=['#8895a4','#2577a4','#09867f']
    bars=ax.barh(range(3),vals,height=.54,color=colors)
    ax.errorbar(vals[2],2,xerr=[[(m.estimate-m.ci_low)*1000],[(m.ci_high-m.estimate)*1000]],fmt='none',color='#203f45',lw=2,capsize=5)
    for i,v in enumerate(vals):
        ax.text((m.ci_high*1000 if i==2 else v)+.3,i,f'{v:.2f}人',va='center',fontweight='bold',color=colors[i])
    ax.set_yticks(range(3),labels);ax.invert_yaxis();ax.set_xlim(0,15)
    ax.set_xlabel('各群の顧客1,000人あたりの購入者数（2週間）')
    ax.grid(axis='x');ax.set_axisbelow(True)
    ax.set_title('メール後の購入すべてが、メールによる増分ではない',loc='left',fontweight='bold',pad=18)
    fig.supxlabel(f'Mensメール {int(m.n_treated):,}人／非配信 {int(m.n_control):,}人。差は無作為割り当てに基づく推定。',fontsize=10)
    save(fig,'01_observed_and_incremental')

    s=subgroups.query('campaign == "Mens E-Mail" and group == "history" and outcome == "conversion"').sort_values('level')
    g=family.query('campaign == "Mens E-Mail" and group == "history"').iloc[0]
    fig,axes=plt.subplots(1,2,figsize=(12,5.1),layout='constrained',gridspec_kw={'width_ratios':[1.15,1]})
    labels=['過去購入額：低い層','過去購入額：高い層'];x=np.arange(2)
    for offset,col,color,label in [(-.18,'mean_control','#8895a4','メールなし'),(.18,'mean_treated','#2577a4','メールあり')]:
        v=s[col].to_numpy()*1000
        axes[0].bar(x+offset,v,width=.34,color=color,label=label)
        for i,y in enumerate(v):axes[0].text(x[i]+offset,y+.35,f'{y:.2f}',ha='center',fontsize=10)
    axes[0].set_xticks(x,labels);axes[0].set_ylim(0,20);axes[0].set_ylabel('各層・各群の顧客1,000人あたりの購入者数')
    axes[0].set_title('① 非配信でも、高購入額層のほうが買いやすい',fontsize=12)
    axes[0].legend(frameon=False,loc='upper left');axes[0].grid(axis='y');axes[0].set_axisbelow(True)
    for j,(_,r) in enumerate(s.iterrows()):
        axes[1].errorbar(r.estimate*1000,j,xerr=[[(r.estimate-r.ci_low)*1000],[(r.ci_high-r.estimate)*1000]],fmt='o',color='#09867f',capsize=4,ms=7)
    axes[1].errorbar(g.estimate*1000,2,xerr=[[(g.estimate-g.simultaneous_ci_low)*1000],[(g.simultaneous_ci_high-g.estimate)*1000]],fmt='D',color='#b77927',capsize=5,ms=7)
    axes[1].set_yticks([0,1,2],['低い層の純増\n通常95%CI','高い層の純増\n通常95%CI','純増の差（高−低）\n4比較の補正済み区間'])
    axes[1].invert_yaxis();axes[1].margins(y=.3);axes[1].axvline(0,color='#687482',lw=1)
    axes[1].set_xlabel('各層の顧客1,000人あたりの純増／その層間差')
    axes[1].set_title('② メールで増えた購入も、高購入額層のほうが多い',fontsize=12)
    axes[1].grid(axis='x');axes[1].set_axisbelow(True)
    fig.suptitle('「もともと買いやすい」と「販促でさらに増える」は両立する',fontweight='bold',fontsize=15)
    fig.supxlabel('Mensメール・全標本。高い層は過去1年購入額 > $157.22。層間差はBonferroni族全体95%区間。探索的分析。',fontsize=9)
    save(fig,'02_history_and_increment')

    fig,axes=plt.subplots(1,2,figsize=(10.5,3.8),layout='constrained')
    for ax,frame,title,scale,xlabel in [
        (axes[0],family[family.group=='history'],'購入者数の純増：高い層 − 低い層',1000,'購入者数の差／各層の顧客1,000人'),
        (axes[1],revenue,'購入金額の純増：高い層 − 低い層',1,'金額の差（USD）／各層の顧客1人')]:
        for j,(_,r) in enumerate(frame.iterrows()):
            low,high=(r.simultaneous_ci_low,r.simultaneous_ci_high) if scale==1000 else (r.ci_low,r.ci_high)
            ax.errorbar(r.estimate*scale,j,xerr=[[(r.estimate-low)*scale],[(high-r.estimate)*scale]],fmt='o',color=['#09867f','#757e90'][j],capsize=4)
        ax.set_yticks([0,1],['Mensメール','Womensメール']);ax.invert_yaxis();ax.margins(y=.6)
        ax.axvline(0,color='#687482',lw=1);ax.grid(axis='x');ax.set_title(title,fontsize=11);ax.set_xlabel(xlabel)
    fig.suptitle('結論を広げすぎない：別のメール・購入金額で確認',fontweight='bold')
    fig.supxlabel('左：当初4比較のBonferroni族全体95%区間。右：補足診断の通常95%区間（多重性未調整）。',fontsize=9)
    save(fig,'03_scope_of_conclusion')


def render(root,averages,subgroups,family,revenue):
    root=Path(root);figures(root,averages,subgroups,family,revenue)
    m=averages.query('campaign == "Mens E-Mail" and outcome == "conversion"').iloc[0]
    ms=averages.query('campaign == "Mens E-Mail" and outcome == "spend"').iloc[0]
    w=averages.query('campaign == "Womens E-Mail" and outcome == "conversion"').iloc[0]
    h=subgroups.query('campaign == "Mens E-Mail" and group == "history" and outcome == "conversion"').sort_values('level')
    g=family.query('campaign == "Mens E-Mail" and group == "history"').iloc[0]
    wg=family.query('campaign == "Womens E-Mail" and group == "history"').iloc[0]
    rg=revenue.query('campaign == "Mens E-Mail"').iloc[0]
    old=pd.read_csv(root/'outputs/tables/policy_contrasts.csv').query('primary == True').iloc[0]
    threshold=h.iloc[0].history_cutoff
    overview=tab(['比較','購入者数／各群の顧客1,000人'],[
        ['メールなし',f'{m.mean_control*1000:.2f}人'],['メールあり',f'{m.mean_treated*1000:.2f}人'],
        ['差＝メールによる純増',f'**{m.estimate*1000:.2f}人**（95%CI {m.ci_low*1000:.2f}〜{m.ci_high*1000:.2f}人）']])
    history=tab(['過去1年の購入額','メールなし','メールあり','メールによる純増'],[
        ['低い層' if r.level==0 else '高い層',f'{r.mean_control*1000:.2f}',f'{r.mean_treated*1000:.2f}',f'**{r.estimate*1000:.2f}**'] for _,r in h.iterrows()])
    advanced=f'当初の配信先モデル比較では、増分効果順が購入確率順を上回る明確な証拠は得られなかった。30%配信時の差は{ci(old)}件／候補1,000人。結果は[発展編](docs/appendix/policy_report_ja.md)に保存している。'
    readme=f'''# 販促後の購入は、販促の成果なのか

**メールで本当に増えた購入を測り、過去購入額が高い顧客にも追加効果があるかを確かめる。**

Hillstromの公開実験データ（64,000人・3群・2週間）を使った再分析です。中心はMens商品メールと非配信の比較。複雑なモデルを使わず、無作為に割り当てた2群の差から効果を測ります。

## 1. メールには効果があった。ただし、配信後の購入すべてが成果ではない

{overview}
![観測された購入とメールによる純増](outputs/figures/stage_one/01_observed_and_incremental.png)

メールを送らなかった群にも購入が生じています。この水準を差し引くと、メールによる追加購入は1,000人あたり約{m.estimate*1000:.2f}人です。配信後の購入を全てメールの効果と数えると、この増分の約{m.post_campaign_total_over_increment:.2f}倍になります。これは説明用の比較で、実際の広告管理画面の誤差を測った数字ではありません。

## 2. もともと買いやすい顧客にも、追加効果があった

過去購入額の高低に分け、**それぞれの層の中で**配信群と非配信群を比較しました。

{history}
単位は各層・各群の顧客1,000人あたり。高い層は過去1年の購入額が{threshold:.2f} USDを超える顧客。境界は当初の開発データで固定した中央値です。

**高購入額層は、非配信でも買いやすく、メールによる純増も大きい結果でした。** 純増の層間差は{g.estimate*1000:.2f}人／1,000人。当初の4つの層別比較を考慮した区間は{g.simultaneous_ci_low*1000:.2f}〜{g.simultaneous_ci_high*1000:.2f}人です。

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

{advanced}

当初の主比較を変更して成功したことにはせず、分析の経緯・元の計画・Gitタグを保持しています。独自性は既知のデータを使った問いの整理、因果効果の説明、層間差と不確かさの検証にあります。AI補助を用いて制作しており、本人が全工程を単独実装したという主張はしません。

## English overview

This reanalysis of the Hillstrom randomized email experiment separates observed purchases from incremental purchases. The Mens campaign increased purchases by **{m.estimate*1000:.2f} per 1,000 customers** (95% CI {m.ci_low*1000:.2f}–{m.ci_high*1000:.2f}). A retrospective subgroup analysis found a larger purchase-rate effect among customers with higher historical spending: difference **{g.estimate*1000:.2f} per 1,000**, with a Bonferroni family-wise 95% interval of {g.simultaneous_ci_low*1000:.2f}–{g.simultaneous_ci_high*1000:.2f} across four originally specified interactions. This does not establish profit, individual causal effects, or universally superior targeting. The earlier, inconclusive model-based policy comparison remains available.
'''
    (root/'README.md').write_text(readme)
    all_averages=tab(['メール','指標','配信群','非配信群','差［95%CI］','単位'],[
        [r.campaign,r.outcome,f'{r.mean_treated*(1000 if r.outcome!="spend" else 1):.3f}',
         f'{r.mean_control*(1000 if r.outcome!="spend" else 1):.3f}',ci(r,1000 if r.outcome!='spend' else 1,3),
         '人／顧客1,000人' if r.outcome!='spend' else 'USD／顧客1人'] for _,r in averages.iterrows()])
    family_table=tab(['メール','区分（高−低／1−0）','効果差／1,000人','通常95%CI','Bonferroni族全体95%CI','Holm p値'],[
        [r.campaign,r.group,f'{r.estimate*1000:.2f}',f'[{r.ci_low*1000:.2f}, {r.ci_high*1000:.2f}]',
         f'[{r.simultaneous_ci_low*1000:.2f}, {r.simultaneous_ci_high*1000:.2f}]',f'{r.p_holm:.4f}'] for _,r in family.iterrows()])
    hcounts=tab(['層','配信人数','配信群購入者','非配信人数','非配信群購入者','純増／1,000人［通常95%CI］'],[
        ['低い層' if r.level==0 else '高い層',int(r.n_treated),int(r.sum_treated),int(r.n_control),int(r.sum_control),ci(r,1000)] for _,r in h.iterrows()])
    rev_table=tab(['メール','購入金額の効果差：高−低［通常95%CI］','単位'],[
        [r.campaign,ci(r,1,3),'USD／各層の顧客1人'] for _,r in revenue.iterrows()])
    report=f'''# メールで本当に増えた購入を測る

## まず結論

Mens商品メールは購入を増やした。増分は顧客1,000人あたり{ci(m,1000)}人（通常95%信頼区間）。配信後の購入者{m.mean_treated*1000:.2f}人を全てメールの効果と数えると、非配信群にも見られる{m.mean_control*1000:.2f}人分の購入水準を含めてしまう。

もう一段見ると、過去購入額が高い顧客は非配信でも買いやすい一方、メールによる追加購入も大きかった。高−低の効果差は{ci(g,1000,sim=True)}人／1,000人（当初4比較のBonferroni族全体95%区間）。これは結果を見て選んだ探索的な掘り下げであり、独立した追試ではない。

## 1. 何を比較すれば、メールの効果が分かるか

メール後に買った人の中には、メールがなくても買った人がいる。しかし同じ個人について、送った場合と送らなかった場合の両方を観測することはできない。

そこで、この実験では顧客を無作為にメール配信／非配信へ割り当てていることを使う。非配信群の購入率を、配信群がメールを受けなかった場合の平均的な購入率の推定に用いる。

**配信群の購入率 − 非配信群の購入率 ＝ 配信対象にしたことによる購入率の増分（ITT）**

群人数は完全には等しくないので、購入者数をそのまま引かず、各群の人数で割った率を引く。最後に1,000倍し、同じ人数あたりで説明する。1人の複数回購入を数えるデータではないため、ここでは「追加購入者数」と表現する。

この解釈は、公開説明どおりの無作為割り当て、群をまたぐ干渉がないこと、結果の測定が比較可能であること等を前提とする。実際の開封・閲覧の効果とは異なる。割り当て実装のログは公開ファイルにない。

## 2. 使うデータと結果の抽出

Hillstromが2008年に公表した、直近12か月に購入した64,000人のメール実験。Mensメール21,307人、Womensメール21,387人、非配信21,306人。配信後2週間の結果を使う。Mens/Womensは商品カテゴリで、顧客の性別ではない。

| 元の列 | 今回使う意味 |
| --- | --- |
| segment | どのメールに割り当てられたか。非配信も含む |
| conversion | 2週間に購入したか。主指標 |
| spend | 2週間の購入金額。非購入者の0を含む副指標 |
| visit | 2週間に訪問したか。補足指標 |
| history | 施策前1年間の購入額。高低の区分に使用 |
| newbie | 過去12か月の新規顧客か。当初の補助比較の開示に使用 |

原CSVのハッシュを確認し、群別の人数、購入者数、平均購入金額を集計する。欠損・購入と金額の論理不一致は0。同一内容の行6,562件も別顧客の可能性があるため削除しない。[データカード](data_card.md)参照。

## 3. 第一段階：メールでどれだけ増えたか

{overview}
配信群は{int(m.sum_treated)}／{int(m.n_treated):,}人、非配信群は{int(m.sum_control)}／{int(m.n_control):,}人が購入。差は{m.estimate*100:.3f}パーセントポイント。通常95%CIはWelch法で計算する。

![観測された購入と純増](../outputs/figures/stage_one/01_observed_and_incremental.png)

説明用の倍率は、配信群の購入率÷購入率の差＝{m.post_campaign_total_over_increment:.2f}倍。この値により「配信後の購入を全部効果と数える」仮定の問題を示す。実際の広告接触・クリックに紐づいた成果計測はこのデータにないので、現実の広告管理画面がこの倍率だけ過大だとは言えない。

また、購入した特定の人を「自然購入」「メールによる購入」に分けたわけではない。比較しているのは集団の平均である。

全体の購入金額についてもMensメールの差は{ci(ms,1,3)} USD／顧客1人。購入者だけに限定せず、全顧客のゼロを含めて計算する。以下が全指標・両メールの集計である。

{all_averages}

## 4. 一つだけ深掘り：過去に多く買った人への販促は無駄か

historyを当初の開発標本中央値で分け、**各層内で同じ配信／非配信比較**を繰り返す。Mens比較の境界は{threshold:.2f} USDで、高い層はこれを厳密に超える顧客。今回の結果に合わせて境界を探していない。

{history}
単位：各層・各群の顧客1,000人あたり。

ここで読む順序は二つ。まず非配信群同士を見て、高購入額層は施策なしでも買いやすいことを確認する。次に各層内の「配信−非配信」を見て、高購入額層では追加効果も大きかったことを確認する。

層間差は **（高い層の配信−非配信）−（低い層の配信−非配信）**。単に配信群の購入率を高低で比較するだけでは、もともとの購入しやすさが混ざる。

{hcounts}

![顧客層別の比較](../outputs/figures/stage_one/02_history_and_increment.png)

高購入額という属性を無作為に割り当てたわけではない。この結果は「過去に多く買わせれば販促効果が増える」という因果関係や、なぜ効果が違うかという仕組みを示さない。高購入額は購買頻度や顧客の生涯価値とも同じではない。

## 5. 都合のよい層だけを取り出していないか

当初は2種類のメールについてhistory高低とnewbie 0/1の効果差を予定していた。その4比較を全て開示する。高購入額の比較を物語の中心に置く判断は結果確認後なので、探索的と明記する。

{family_table}

効果差の標準誤差は、排他的な2層の効果推定の分散和の平方根。正規近似の両側p値をHolm法で補正する。効果差の同時区間にはBonferroni法を使う。この二つは別の方法である。Holm補正後のMens/historyのp値は{g.p_holm:.4f}、補正済み区間も0を含まない。

ただし補正対象は当初の4つの購入率交互作用に限る。全ての過去の分析や結果を見た主題選択まで含めた確証性を保証しない。家族内誤差の調整を行った探索的結果であり、新しい独立データで確認した発見とは扱わない。通常の層別95%CIを比べるだけで、層間差の有無を判定していない。

## 6. 結論の範囲を確認する

Womensメールのhistory高−低の購入率効果差は{ci(wg,1000,sim=True)}人／1,000人で、Mensと同じ傾向は明確ではない。Womensの高低は当初固定の別の中央値159.72 USDで区分している。2つのメールで有意性が違うだけで、メール間の交互作用差が有意だとは主張しない。

購入金額の層間差も補足として確認した。

{rev_table}
通常95%CI・多重性未調整の補足診断。Mensでは高い層の金額増分が大きい点推定だが、差の区間は0を含む。購入者数で確認した傾向を、売上の層間差にそのまま広げない。高額購入は削除していない。

![別指標と別メールによる確認](../outputs/figures/stage_one/03_scope_of_conclusion.png)

配信費用、粗利率、長期売上は観測されない。利益改善や最適な予算配分は結論に含めない。

## 7. この作品の位置づけと発展編

第一段階の要点は、メール後の購入を全部成果と数えず、非配信でも発生する購入を差し引くこと。追加の要点は、もともと買いやすい顧客にも純増があり得ること。今回のMensメールでは、過去購入額が高い層で購入者数の増分が大きかった。

この分析は公開ベンチマークの再分析。eBay検索広告研究の問題意識を参考にしているが、データ・施策・成果計測が異なるため再現とは呼ばない。既存入賞分析にも履歴別の検討があり、世界初の発見や新しい因果推論手法を主張しない。[参考文献](references.md)。

{advanced.replace('(docs/appendix/','(appendix/')}

今回の構成変更は、その不確かな主比較を成功に置き換えたものではない。当初の[分析計画](analysis_plan.md)・評価前のGitタグ・元の表・[旧レポート](appendix/policy_report_ja.md)を保持し、今回の[追加方針](stage_one_plan.md)を別に記録している。

集計と文章は`python scripts/stage_one/build.py`で元データから再生成できる。[再現・検証記録](stage_one_validation.md)、[公開準備](publication.md)、[面接説明](interview_notes_ja.md)参照。
'''
    (root/'docs/report_ja.md').write_text(report)
    interview=f'''# 面接で説明するためのメモ

## 30秒の説明

「メールを送った後に買った人を、全部メールの成果と数えてよいのかを調べました。公開された無作為化実験で、メールなしでも発生する購入を差し引くと、追加購入者は1,000人あたり約{m.estimate*1000:.2f}人でした。さらに過去購入額で分けると、もともと買いやすい高購入額層でも追加効果が大きい結果でした。自然に発生する購入と施策による増分を分けて、判断することを重視しました。」

## 2分で話す順番

1. **問い**：配信後の購入は、そのまま施策の成果なのか。
2. **比較**：無作為に分けたMensメール群21,307人と非配信群21,306人を比べた。
3. **平均効果**：顧客1,000人あたり、配信群{m.mean_treated*1000:.2f}人、非配信群{m.mean_control*1000:.2f}人、差{m.estimate*1000:.2f}人。
4. **深掘り**：過去購入額の高低ごとに同じ比較を行い、自然購入と追加購入を分けた。
5. **結果**：高購入額層は非配信でも買いやすく、追加購入も大きい。層間の純増の差は{g.estimate*1000:.2f}人／1,000人。4比較を調整した区間は{g.simultaneous_ci_low*1000:.2f}〜{g.simultaneous_ci_high*1000:.2f}人。
6. **限界**：結果を見て焦点を絞った探索的な分析。購入金額や別メールでは同じ傾向が明確ではなく、利益や個人効果は分からない。

## 質問への答え方

**なぜ単純な平均差で効果が分かるのか。** 無作為割り当てにより、施策がなければ平均的には比較できる2群と考えるから。単純な計算でも、比較を支える実験設計が重要。

**なぜ人数をそのまま引かないのか。** 群人数が異なるので、各群の人数で割った購入率を引く。その差を1,000人あたりで表現する。

**買った人のうち、誰がメールで買ったのか分かるか。** 分からない。同じ人の両方の状況は観測できない。推定しているのは集団の平均的な増分。

**なぜ高購入額層を見たのか。** 当初の補助計画で履歴高低と新規顧客区分を調べていた。その結果を見て、第一段階の問いに自然につながる履歴比較を説明の中心にした。後から選んだことと4比較の全結果を開示している。

**多重比較の調整とは。** 何通りも調べると偶然の差を拾いやすい。当初の4つの層間比較をまとめ、Holm法でp値、Bonferroni法で区間を調整した。ただし全ての探索や主題選択の影響を消せるわけではない。

**高購入額層だけに送ればよいのか。** 今回は施策効果の説明が中心。費用・配信容量・将来の顧客構成を含めた最適方策や利益改善までは示していない。

**なぜ購入金額では言い切らないのか。** 高購入額層の効果が大きい点推定でも、層間差の区間に0が入った。購入者数の結果を売上や利益に広げない。

**最初の機械学習分析はどうなったか。** 30%配信時の増分効果順位は購入確率順位を明確に上回らなかった。その結果も発展編に残し、計画変更を開示している。

**eBay研究の再現か。** いいえ。自然に起きる購入と広告による増分を分ける問題意識を参考にした。検索広告でなくメールの実験で、クリック帰属の過大評価を直接測ってもいない。

**独自性は何か。** 新手法ではなく、二段階の問い、比較の組み立て、全比較の開示、再現性、分かりやすい事業上の説明。先行分析があることも引用している。

**AIをどう使ったか。** ユーザーが問い・完成方針を決め、ChatGPTが実装・計算・検証・文書作成を補助した。自分がすべてを単独で実装したとは言わない。自分で確認した範囲は、実際に理解・レビューした内容に合わせて説明する。

## 話す前に自分で確認すること

- 購入率を計算し、「メールあり−なし」を紙で再現する。
- 図2の左（観測率）、右の上2行（層内効果）、右の下（効果の層間差）を区別する。
- 通常95%区間と4比較を調整した区間の違いを説明する。
- どこまでが実データの結果で、どこからが解釈・限界かを言い分ける。
'''
    (root/'docs/interview_notes_ja.md').write_text(interview)
