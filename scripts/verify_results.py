#!/usr/bin/env python3
"""Verify saved aggregate results, prose consistency, links, and publication scope."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from incrementality.presentation import ci, statement


def main():
    values=pd.read_csv(ROOT/'outputs/tables/policy_values.csv')
    contrasts=pd.read_csv(ROOT/'outputs/tables/policy_contrasts.csv')
    checks=pd.read_csv(ROOT/'outputs/tables/full_policy_checks.csv')
    assert len(values)==100 and len(contrasts)==72
    assert int(contrasts.primary.sum())==1
    primary=contrasts[contrasts.primary].iloc[0]
    for path in ['README.md','docs/report_ja.md']:
        text=(ROOT/path).read_text()
        assert ci(primary) in text and statement(primary) in text, path
    for (_,outcome,q),frame in values[values.policy!='none'].groupby(['campaign','outcome','q']):
        assert frame.selected_n.nunique()==1
        assert frame.q_effective.nunique()==1
        if q==1:
            np.testing.assert_allclose(frame.estimate,frame.estimate.iloc[0],atol=1e-10)
    np.testing.assert_array_equal(values.loc[values.policy=='none','estimate'],0)
    np.testing.assert_allclose(checks.all_ipw_unscaled,checks.direct_ipw_unscaled,atol=1e-12)
    for _,r in contrasts.iterrows():
        frame=values[(values.campaign==r.campaign)&(values.outcome==r.outcome)&(values.q==r.q)].set_index('policy')
        baseline=r.contrast.removeprefix('uplift_minus_')
        np.testing.assert_allclose(r.estimate,frame.loc['uplift','estimate']-frame.loc[baseline,'estimate'],atol=1e-10)
    missing=[]
    for file in [ROOT/'README.md',*sorted((ROOT/'docs').glob('*.md'))]:
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text()):
            if '://' in link or link.startswith('#'):
                continue
            target=(file.parent/link.split('#')[0])
            if not target.exists():missing.append((str(file.relative_to(ROOT)),link))
    assert not missing, missing
    tracked=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
    forbidden=[p for p in tracked if (p.startswith(('data/raw/','data/processed/','artifacts/')) and not p.endswith('.gitkeep')) or p.endswith(('.joblib','.pkl'))]
    assert not forbidden, forbidden
    expected=json.loads((ROOT/'outputs/tables/split_summary.json').read_text())
    assert sum(x['development']+x['final'] for x in expected['counts'].values())==64000
    print('PASS: policy units/capacity, primary contrast, all/none identities, README/report values, local links, tracked-file scope.')


if __name__=='__main__':main()
