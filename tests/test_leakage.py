import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from incrementality.data import ARMS, FEATURES, split_ids
from incrementality.model import features, pipeline
from incrementality.workflow import build_policies


def synthetic(n=600):
    rng=np.random.default_rng(1)
    return pd.DataFrame({'recency':rng.integers(1,13,n),'history':rng.uniform(30,500,n),
        'mens':rng.integers(0,2,n),'womens':rng.integers(0,2,n),'newbie':rng.integers(0,2,n),
        'zip_code':rng.choice(['Urban','Rural'],n),'channel':rng.choice(['Web','Phone'],n),
        'segment':np.resize(ARMS,n),'conversion':rng.binomial(1,.1,n),
        'visit':rng.binomial(1,.4,n),'spend':rng.uniform(0,100,n),
        'internal_id':[f'row-{i:04d}' for i in range(n)]})


class LeakageTests(unittest.TestCase):
    def test_features_exclude_outcomes_assignment_and_ids(self):
        df=synthetic()
        self.assertEqual(list(features(df)),FEATURES)
        self.assertFalse(set(['conversion','visit','spend','segment','internal_id']) & set(FEATURES))

    def test_split_ignores_outcomes_disjoint_and_reproducible(self):
        df=synthetic()
        first=split_ids(df,20261203,.3)
        changed=df.copy()
        changed[['conversion','visit','spend']]=np.nan
        pd.testing.assert_series_equal(first,split_ids(changed,20261203,.3))
        dev=set(df.loc[first=='development','internal_id'])
        final=set(df.loc[first=='final','internal_id'])
        self.assertEqual(len(dev & final),0)
        self.assertEqual(len(dev | final),len(df))
        for arm in ARMS:
            self.assertEqual(int(((df.segment==arm)&(first=='final')).sum()),60)

    def test_preprocessor_fits_development_only(self):
        df=synthetic()
        split=split_ids(df,20261203,.3)
        dev=df[split=='development'].copy()
        final=df[split=='final'].copy()
        final['history']=1e10
        final['channel']='final_only_category'
        fitted=pipeline(.1).fit(features(dev),dev.conversion)
        prep=fitted.named_steps['preprocess']
        self.assertAlmostEqual(prep.named_transformers_['history'].named_steps['scale'].mean_[0],np.log1p(dev.history).mean())
        categories=prep.named_transformers_['categorical'].categories_
        self.assertFalse(any('final_only_category' in x for x in categories))
        before=prep.named_transformers_['history'].named_steps['scale'].mean_.copy()
        fitted.predict_proba(features(final))
        np.testing.assert_array_equal(before,prep.named_transformers_['history'].named_steps['scale'].mean_)

    def test_targeting_independent_of_assignment_and_outcomes(self):
        df=synthetic()
        cfg=json.loads((Path(__file__).resolve().parents[1]/'config/analysis.json').read_text())
        scores=np.linspace(0,1,len(df))
        policies,meta=build_policies(df,scores,1-scores,cfg)
        altered=df.copy()
        altered[['segment','conversion','spend','visit']]='DO NOT READ'
        policies2,meta2=build_policies(altered,scores,1-scores,cfg)
        np.testing.assert_array_equal(policies,policies2)
        self.assertEqual(meta,meta2)
        for q in cfg['q_grid']:
            sums=[policies[:,i].sum() for i,m in enumerate(meta) if m['q']==q]
            np.testing.assert_allclose(sums,sums[0])


if __name__ == '__main__': unittest.main()
