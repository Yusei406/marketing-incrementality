#!/usr/bin/env python3
"""Check the current publication's tables, prose, links, and retained history."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from incrementality.data import sha256
from incrementality.stage_one.analysis import holm


def main():
    d=ROOT/'outputs/tables/stage_one'
    a=pd.read_csv(d/'average_effects.csv');s=pd.read_csv(d/'subgroup_effects.csv')
    f=pd.read_csv(d/'interaction_family.csv');r=pd.read_csv(d/'revenue_interactions.csv')
    assert len(a)==6 and len(f)==4 and len(r)==2 and len(s)==12
    assert set(zip(f.campaign,f.group))=={(c,g) for c in ['Mens E-Mail','Womens E-Mail'] for g in ['history','newbie']}
    np.testing.assert_allclose(f.p_holm,holm(f.p_raw),atol=1e-10)
    for _,row in s.iterrows():
        for arm in ['treated','control']:
            np.testing.assert_allclose(row['mean_'+arm],row['sum_'+arm]/row['n_'+arm],atol=1e-10)
    np.testing.assert_allclose(a.estimate,a.mean_treated-a.mean_control,atol=1e-10)
    for _,row in f.iterrows():
        x=s[(s.campaign==row.campaign)&(s.group==row.group)&(s.outcome=='conversion')].set_index('level')
        np.testing.assert_allclose(row.estimate,x.loc[1,'estimate']-x.loc[0,'estimate'],atol=1e-10)
    m=a.query('campaign == "Mens E-Mail" and outcome == "conversion"').iloc[0]
    g=f.query('campaign == "Mens E-Mail" and group == "history"').iloc[0]
    for p in ['README.md','docs/report_ja.md','docs/interview_notes_ja.md']:
        text=(ROOT/p).read_text()
        for number in [m.estimate*1000,g.estimate*1000,g.simultaneous_ci_low*1000,g.simultaneous_ci_high*1000]:
            assert f'{number:.2f}' in text,(p,number)
        assert '探索的' in text and '購入金額' in text
    for p in [ROOT/'README.md',*sorted((ROOT/'docs').rglob('*.md'))]:
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if '://' in link or link.startswith('#'):continue
            assert (p.parent/link.split('#')[0]).exists(),(str(p),link)
    # These historical artifacts must still match the recorded Git revision.
    for p in ['config/analysis.json','docs/analysis_plan.md','outputs/tables/evaluation_lock.json',
              'outputs/tables/policy_values.csv','outputs/tables/policy_contrasts.csv']:
        committed=subprocess.check_output(['git','show',f'77fa470:{p}'],cwd=ROOT)
        assert committed==(ROOT/p).read_bytes(),p
    manifest=json.loads((d/'manifest.json').read_text())
    for p,h in manifest['source_checksums'].items():assert sha256(ROOT/p)==h
    tracked=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
    assert not [p for p in tracked if p.startswith(('data/raw/','data/processed/','artifacts/')) and not p.endswith('.gitkeep')]
    print('PASS: four-comparison family, estimates and units, current prose, all document links, original history, publication scope.')


if __name__=='__main__':main()
