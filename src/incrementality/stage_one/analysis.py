import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from ..data import load_data, sha256, write_json
from ..statistics import difference_in_means


def holm(p):
    p = np.asarray(p, float)
    if p.ndim != 1 or not len(p) or not np.isfinite(p).all() or ((p<0)|(p>1)).any():
        raise ValueError('A nonempty vector of finite p-values in [0,1] is required')
    order = np.argsort(p, kind='stable')
    adjusted = np.empty_like(p)
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    return adjusted


def interaction(low, high):
    estimate = high['estimate']-low['estimate']
    se = np.sqrt(high['standard_error']**2+low['standard_error']**2)
    return {'estimate':float(estimate), 'standard_error':float(se),
            'ci_low':float(estimate-norm.ppf(.975)*se),
            'ci_high':float(estimate+norm.ppf(.975)*se),
            'p_raw':float(2*norm.sf(abs(estimate/se))) if se else (1. if estimate==0 else 0.)}


def compute(root):
    root=Path(root)
    cfg=json.loads((root/'config/analysis.json').read_text())
    state=json.loads((root/'outputs/tables/development_manifest.json').read_text())
    df=load_data(root,cfg)
    averages,subgroups,gaps=[],[],[]
    for campaign in cfg['comparisons']:
        pair=df[df.segment.isin([campaign,cfg['control']])].copy()
        t=pair.segment.eq(campaign)
        for outcome in ['conversion','spend','visit']:
            e=difference_in_means(pair[outcome],t)
            averages.append({'campaign':campaign,'outcome':outcome,'sample':'full',**e,
                'post_campaign_total_over_increment':e['mean_treated']/e['estimate']})
        for group in ['history','newbie']:
            indicator=pair.history.gt(state['history_medians'][campaign]) if group=='history' else pair.newbie.eq(1)
            for outcome in (['conversion','spend'] if group=='history' else ['conversion']):
                cells=[]
                for level in [0,1]:
                    selected=pair[indicator==bool(level)]
                    e=difference_in_means(selected[outcome],selected.segment.eq(campaign))
                    cells.append(e)
                    subgroups.append({'campaign':campaign,'group':group,'outcome':outcome,'level':level,
                        'history_cutoff':state['history_medians'][campaign],'sample':'full',**e})
                gaps.append({'campaign':campaign,'group':group,'outcome':outcome,**interaction(*cells)})
    average=pd.DataFrame(averages);subgroup=pd.DataFrame(subgroups);gap=pd.DataFrame(gaps)
    family=gap[gap.outcome=='conversion'].copy()
    assert len(family)==4
    family['p_holm']=holm(family.p_raw)
    z=norm.ppf(1-.05/(2*len(family)))
    family['simultaneous_ci_low']=family.estimate-z*family.standard_error
    family['simultaneous_ci_high']=family.estimate+z*family.standard_error
    family['family_size']=len(family)
    family['interval_method']='Bonferroni normal; family-wise 95%; exploratory'
    # Cross-check the preserved first-run results; no rewriting or hand transcription.
    previous=pd.read_csv(root/'outputs/tables/average_effects.csv')
    merged=average.merge(previous,on=['campaign','outcome'],suffixes=('','_original'))
    for c in ['estimate','ci_low','ci_high','mean_treated','mean_control']:
        np.testing.assert_allclose(merged[c],merged[c+'_original'],atol=1e-10,rtol=1e-9)
    previous=pd.read_csv(root/'outputs/tables/subgroup_interactions.csv')
    merged=family.merge(previous,on=['campaign','group'],suffixes=('','_original'))
    for c in ['estimate','standard_error']:
        np.testing.assert_allclose(merged[c],merged[c+'_original'],atol=1e-10,rtol=1e-9)
    out=root/'outputs/tables/stage_one';out.mkdir(parents=True,exist_ok=True)
    for name,frame in [('average_effects',average),('subgroup_effects',subgroup),
                       ('interaction_family',family),('revenue_interactions',gap[gap.outcome=='spend'])]:
        frame.to_csv(out/f'{name}.csv',index=False,float_format='%.12g')
    manifest={'raw_sha256':cfg['original_sha256'],'scope':'Retrospective focus; original results retained',
        'original_evaluation_lock_sha256':sha256(root/'outputs/tables/evaluation_lock.json'),
        'history_cutoffs':state['history_medians'],'conversion_family_size':4,
        'holm_pvalue_method':'two-sided normal tests, Holm step-down',
        'simultaneous_interval_method':'normal Bonferroni family-wise 95%',
        'source_checksums':{str(p.relative_to(root)):sha256(p)
            for p in sorted((root/'src/incrementality/stage_one').glob('*.py'))}}
    write_json(out/'manifest.json',manifest)
    return average,subgroup,family,gap[gap.outcome=='spend']
