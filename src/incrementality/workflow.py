"""Separated development, freeze, and evaluation stages."""
import json
import platform
import subprocess
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import chisquare, norm, spearmanr
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from .data import FEATURES, digest_ids, read_split, sha256, write_json
from .model import features, pipeline, score_pair, tune_arm
from .statistics import (difference_in_means, ipw_scores, paired_stratified_bootstrap,
                         rough_mde, summarize_bootstrap, top_fraction)


def table(root, name, rows):
    pd.DataFrame(rows).to_csv(Path(root) / f'outputs/tables/{name}.csv', index=False,
                              float_format='%.12g')


def fit_development(root, cfg):
    start = time.perf_counter()
    root = Path(root)
    df, split = read_split(root, cfg)
    dev = df.loc[split == 'development'].copy()
    models, metrics, candidates = {}, [], []
    with threadpool_limits(limits=1):
        for arm in cfg['arms']:
            model, metric, cv = tune_arm(dev[dev.segment == arm], cfg)
            models[arm] = model
            metrics.append({'arm': arm, **metric})
            candidates.extend({'arm': arm, **row} for row in cv)
        joblib.dump(models, root / 'artifacts/models.joblib')
        stability = []
        power = []
        medians = {}
        for campaign in cfg['comparisons']:
            pair = dev[dev.segment.isin([campaign, cfg['control']])]
            ids = pair.internal_id.to_numpy()
            mu0, mu1, tau = score_pair(models, campaign, pair)
            baseline_tau = top_fraction(tau, ids, cfg['primary_q'])
            baseline_mu1 = top_fraction(mu1, ids, cfg['primary_q'])
            medians[campaign] = float(pair.history.median())
            rates = pair.groupby('segment').conversion.mean()
            n1 = int(((df.segment == campaign) & (split == 'final')).sum())
            n0 = int(((df.segment == cfg['control']) & (split == 'final')).sum())
            disagreement = float(np.mean(baseline_tau != baseline_mu1))
            # Illustrative homogeneous-rate scenario, not a promised power bound.
            policy_se = np.sqrt(disagreement * (rates[campaign]/.5 + rates[cfg['control']]/.5)/(n1+n0))
            power.append({'campaign': campaign, 'development_n': len(pair),
                'development_events_treated': int(pair.loc[pair.segment == campaign, 'conversion'].sum()),
                'development_events_control': int(pair.loc[pair.segment == cfg['control'], 'conversion'].sum()),
                'expected_final_n': n1+n0, 'development_rate_treated': float(rates[campaign]),
                'development_rate_control': float(rates[cfg['control']]),
                'ate_mde_per_1000': 1000 * rough_mde(rates[campaign], rates[cfg['control']], n1, n0),
                'policy_disagreement_share_development': disagreement,
                'policy_difference_mde_homogeneous_scenario_per_1000': float(1000*(norm.ppf(.975)+norm.ppf(.8))*policy_se),
                'interpretation': 'Approximation: alpha .05, power .8; policy scenario assumes homogeneous arm rates.'})
            for r in range(cfg['stability_replicates']):
                refit = {}
                for arm in [campaign, cfg['control']]:
                    sample = dev[dev.segment == arm]
                    subset, _ = train_test_split(sample, train_size=cfg['stability_fraction'],
                        stratify=sample.conversion, random_state=cfg['seed'] + 100 + r)
                    C = models[arm].named_steps['model'].C
                    refit[arm] = pipeline(C).fit(features(subset), subset.conversion)
                _, p1, te = score_pair(refit, campaign, pair)
                for label, base, score in [('uplift', baseline_tau, te), ('purchase', baseline_mu1, p1)]:
                    chosen = top_fraction(score, ids, cfg['primary_q'])
                    stability.append({'campaign': campaign, 'repeat': r+1, 'policy': label,
                        'selected_overlap_fraction': float(np.sum(base*chosen)/base.sum()),
                        'jaccard': float(np.sum(base*chosen)/np.sum((base+chosen)>0)),
                        'evaluation_set': 'development features; not held-out performance'})
    table(root, 'development_metrics', metrics)
    table(root, 'cv_candidates', candidates)
    table(root, 'stability', stability)
    table(root, 'power_diagnostics', power)
    state = {'features': FEATURES, 'fit_id_sha256': digest_ids(dev.internal_id),
             'final_id_sha256': digest_ids(df.loc[split == 'final', 'internal_id']),
             'history_medians': medians, 'model_sha256': sha256(root / 'artifacts/models.joblib'),
             'selected_C': {m['arm']: m['C'] for m in metrics},
             'development_seconds': time.perf_counter()-start,
             'python': platform.python_version(), 'platform': platform.platform()}
    manifest_path = root / 'outputs/tables/development_manifest.json'
    # Timings/platform descriptions must not invalidate a deterministic rerun.
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text())
        stable_keys = ['features','fit_id_sha256','final_id_sha256','history_medians','model_sha256','selected_C']
        if all(previous[k] == state[k] for k in stable_keys):
            write_json(root / 'artifacts/latest_development_runtime.json', state)
        else:
            if (root / 'outputs/tables/evaluation_lock.json').exists():
                raise RuntimeError('Retraining changed a frozen model or its provenance; original manifest retained.')
            write_json(manifest_path, state)
    else:
        write_json(manifest_path, state)
    return state


def lock_files(root):
    root = Path(root)
    paths = [root / 'config/analysis.json', root / 'docs/analysis_plan.md',
             root / 'outputs/tables/development_manifest.json',
             root / 'outputs/tables/split_summary.json']
    paths += sorted((root / 'src/incrementality').glob('*.py'))
    paths += sorted((root / 'scripts').glob('*.py'))
    paths += sorted((root / 'tests').glob('*.py'))
    return {str(p.relative_to(root)): sha256(p) for p in paths}


def freeze(root):
    root = Path(root)
    if (root / 'outputs/tables/evaluation_manifest.json').exists():
        raise RuntimeError('Evaluation already exists: do not redefine the original lock')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    lock = {'pre_evaluation_parent_commit': revision, 'files': lock_files(root),
            'model_sha256': sha256(root / 'artifacts/models.joblib'),
            'status': 'Specification and fitted models locked before final evaluation'}
    write_json(root / 'outputs/tables/evaluation_lock.json', lock)
    return lock


def verify_lock(root):
    root = Path(root)
    lock = json.loads((root / 'outputs/tables/evaluation_lock.json').read_text())
    current = lock_files(root)
    if lock['files'] != current:
        # Preserve the original numerical specification. This release permits only
        # the audited figure-layout fix and this verification-path change.
        amendment_path = root / 'outputs/tables/post_evaluation_amendments.json'
        if not amendment_path.exists():
            raise RuntimeError('Frozen source/configuration differs without an audited amendment')
        amendment = json.loads(amendment_path.read_text())
        differing = {p for p in set(current) | set(lock['files'])
                     if current.get(p) != lock['files'].get(p)}
        allowed = {'src/incrementality/presentation.py', 'src/incrementality/workflow.py'}
        if differing != set(amendment['files']) or not differing <= allowed:
            raise RuntimeError('Unapproved change to the numerical analysis or locked file set')
        for p in differing:
            if amendment['files'][p] != {'before_sha256':lock['files'][p], 'after_sha256':current[p]}:
                raise RuntimeError('Amendment hashes do not match the original and current files')
        saved = subprocess.check_output(['git','show','presentation-corrected:outputs/tables/post_evaluation_amendments.json'],cwd=root)
        if saved != amendment_path.read_bytes():
            raise RuntimeError('Correction must be recorded at the presentation-corrected Git tag')
    if sha256(root / 'artifacts/models.joblib') != lock['model_sha256']:
        raise RuntimeError('Fitted models differ from the frozen model')
    # A visible Git checkpoint must contain the exact lock before outcomes are evaluated.
    locked_bytes = subprocess.check_output(['git', 'show', 'evaluation-locked:outputs/tables/evaluation_lock.json'], cwd=root)
    if locked_bytes != (root / 'outputs/tables/evaluation_lock.json').read_bytes():
        raise RuntimeError('evaluation-locked Git tag must contain this exact lock')
    return lock


def build_policies(df, mu1, tau, cfg):
    ids = df.internal_id.to_numpy()
    columns, metadata = [], []
    for q in cfg['q_grid']:
        q_eff = np.floor(len(df)*q)/len(df)
        for name, weights in [
            ('random', np.full(len(df), q_eff)),
            ('history', top_fraction(df.history, ids, q)),
            ('purchase', top_fraction(mu1, ids, q)),
            ('uplift', top_fraction(tau, ids, q))]:
            columns.append(weights)
            metadata.append({'policy': name, 'q': q, 'q_effective': q_eff,
                             'selected_n': int(round(weights.sum()))})
    columns.append(np.zeros(len(df)))
    metadata.append({'policy': 'none', 'q': 0., 'q_effective': 0., 'selected_n': 0})
    return np.column_stack(columns), metadata


def evaluate_policies(root, df, split, models, cfg):
    values, contrasts, overlaps, bins, checks, predictions = [], [], [], [], [], []
    for arm_index, campaign in enumerate(cfg['comparisons']):
        final = df.loc[(split == 'final') & df.segment.isin([campaign, cfg['control']])].copy()
        t = (final.segment == campaign).to_numpy().astype(int)
        mu0, mu1, tau = score_pair(models, campaign, final)
        policies, meta = build_policies(final, mu1, tau, cfg)
        n_policies = policies.shape[1]
        outcomes = ['conversion', 'spend']
        contributions = np.column_stack([policies * ipw_scores(final[y], t, cfg['propensity'])[:, None]
                                         for y in outcomes])
        draws = paired_stratified_bootstrap(contributions, t, cfg['bootstrap_replicates'], cfg['seed']+arm_index)
        points = contributions.mean(axis=0)
        for o, outcome in enumerate(outcomes):
            scale = 1000. if outcome == 'conversion' else 1.
            unit = 'incremental_purchases_per_1000_candidates' if outcome == 'conversion' else 'USD_per_candidate'
            for j, m in enumerate(meta):
                column = o*n_policies+j
                values.append({'campaign': campaign, 'outcome': outcome, 'unit': unit,
                    'sample': 'final_only', 'n_candidates': len(final), 'n_treated': int(t.sum()),
                    'n_control': int((1-t).sum()), **m,
                    **summarize_bootstrap(points[column]*scale, draws[:, column]*scale)})
            for q in cfg['q_grid']:
                for baseline in ['purchase', 'history', 'random']:
                    a = next(i for i,m in enumerate(meta) if m['q']==q and m['policy']=='uplift') + o*n_policies
                    b = next(i for i,m in enumerate(meta) if m['q']==q and m['policy']==baseline) + o*n_policies
                    contrasts.append({'campaign': campaign, 'outcome': outcome, 'q': q,
                        'contrast': f'uplift_minus_{baseline}', 'unit': unit,
                        'primary': campaign == cfg['comparisons'][0] and outcome == 'conversion' and q == cfg['primary_q'] and baseline == 'purchase',
                        **summarize_bootstrap((points[a]-points[b])*scale, (draws[:, a]-draws[:, b])*scale)})
            all_j = next(i for i,m in enumerate(meta) if m['q']==1. and m['policy']=='uplift') + o*n_policies
            all_ipw = ipw_scores(final[outcome], t, cfg['propensity']).mean()
            none_j = next(i for i,m in enumerate(meta) if m['policy']=='none') + o*n_policies
            assert np.isclose(points[all_j], all_ipw)
            assert points[none_j] == 0
            checks.append({'campaign': campaign, 'outcome': outcome, 'sample': 'final_only',
                'all_ipw_unscaled': float(points[all_j]), 'direct_ipw_unscaled': float(all_ipw),
                'group_mean_difference_unscaled': difference_in_means(final[outcome], t)['estimate'],
                'none_unscaled': float(points[none_j]), 'propensity': cfg['propensity'],
                'n_candidates': len(final)})
        a = top_fraction(mu1, final.internal_id, cfg['primary_q'])
        b = top_fraction(tau, final.internal_id, cfg['primary_q'])
        overlaps.append({'campaign': campaign, 'sample': 'final_features_only', 'q': cfg['primary_q'],
                         'selected_n': int(a.sum()), 'overlap_n': int((a*b).sum()),
                         'overlap_fraction': float((a*b).sum()/a.sum()),
                         'jaccard': float((a*b).sum()/((a+b)>0).sum()),
                         'spearman_mu1_tau': float(spearmanr(mu1, tau).statistic)})
        # Aggregated ranking plot only; no individual scores leave private artifacts.
        r1 = pd.Series(mu1).rank(method='first', pct=True)
        rt = pd.Series(tau).rank(method='first', pct=True)
        d1 = np.minimum(np.ceil(r1*10).astype(int), 10)
        dt = np.minimum(np.ceil(rt*10).astype(int), 10)
        counts = pd.crosstab(d1, dt).reindex(index=range(1,11), columns=range(1,11), fill_value=0)
        for i in range(1,11):
            for j in range(1,11):
                bins.append({'campaign': campaign, 'purchase_decile': i, 'uplift_decile': j,
                             'n': int(counts.loc[i,j])})
        for arm in [campaign, cfg['control']]:
            mask = (final.segment == arm).to_numpy()
            y = final.conversion.to_numpy()[mask]
            p = (mu1 if arm == campaign else mu0)[mask]
            predictions.append({'campaign': campaign, 'arm': arm, 'n': int(mask.sum()),
                'events': int(y.sum()), 'log_loss': float(log_loss(y,p)),
                'brier': float(brier_score_loss(y,p)), 'auc': float(roc_auc_score(y,p)),
                'observed_rate': float(y.mean()), 'predicted_mean': float(p.mean())})
    for name, rows in [('policy_values', values), ('policy_contrasts', contrasts),
                       ('ranking_overlap', overlaps), ('ranking_bins', bins),
                       ('full_policy_checks', checks), ('final_prediction_metrics', predictions)]:
        table(root, name, rows)


def population_summaries(root, df, cfg, state):
    groups = []
    concentration = []
    for arm, frame in df.groupby('segment'):
        groups.append({'arm': arm, 'sample': 'full', 'n': len(frame),
            'purchase_events': int(frame.conversion.sum()), 'visit_events': int(frame.visit.sum()),
            'purchase_rate': frame.conversion.mean(), 'visit_rate': frame.visit.mean(),
            'mean_spend_usd': frame.spend.mean(), 'total_spend_usd': frame.spend.sum()})
        ordered = frame.spend.sort_values(ascending=False)
        concentration.append({'arm': arm, 'sample': 'full', 'n_purchasers': int(frame.conversion.sum()),
            'maximum_spend_usd': ordered.max(), 'top_1_share': ordered.head(1).sum()/ordered.sum(),
            'top_5_share': ordered.head(5).sum()/ordered.sum(), 'top_10_share': ordered.head(10).sum()/ordered.sum(),
            'purchaser_median_usd': frame.loc[frame.conversion == 1, 'spend'].median()})
    effects, balances, subgroups, interactions = [], [], [], []
    for campaign in cfg['comparisons']:
        pair = df[df.segment.isin([campaign, cfg['control']])].copy()
        t = (pair.segment == campaign).to_numpy().astype(int)
        for y in ['conversion','spend','visit']:
            effect = difference_in_means(pair[y], t)
            effects.append({'campaign': campaign, 'outcome': y, 'sample': 'full',
                            'ci_method': 'Welch t, difference in means', **effect})
        X = pd.get_dummies(pair[FEATURES], columns=['zip_code','channel'], dtype=float)
        for c in X:
            a,b = X.loc[t==1,c].to_numpy(), X.loc[t==0,c].to_numpy()
            denom = np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
            balances.append({'campaign': campaign, 'feature': c, 'mean_treated': a.mean(),
                             'mean_control': b.mean(), 'smd': (a.mean()-b.mean())/denom})
        for name, indicator in [('history', (pair.history > state['history_medians'][campaign]).astype(int)),
                                ('newbie', pair.newbie)]:
            cells = {}
            for level in [0,1]:
                mask = (indicator == level).to_numpy()
                effect = difference_in_means(pair.conversion.to_numpy()[mask], t[mask])
                cells[level] = effect
                subgroups.append({'campaign': campaign, 'sample': 'full', 'group': name, 'level': level,
                    'history_cutoff_development': state['history_medians'][campaign], **effect})
            diff = cells[1]['estimate']-cells[0]['estimate']
            se = np.sqrt(cells[1]['standard_error']**2+cells[0]['standard_error']**2)
            interactions.append({'campaign': campaign,'group':name, 'contrast':'level_1_minus_0',
                'estimate':diff,'ci_low':diff-1.96*se,'ci_high':diff+1.96*se,
                'standard_error':se,'sample':'full','multiplicity':'unadjusted secondary comparisons'})
    for name, rows in [('group_summary', groups),('spending_concentration', concentration),
                       ('average_effects', effects),('balance', balances),('subgroups', subgroups),
                       ('subgroup_interactions', interactions)]:
        table(root, name, rows)
    test = chisquare(df.segment.value_counts().sort_index().to_numpy())
    write_json(Path(root)/'outputs/tables/assignment_diagnostic.json',
               {'chi_square':float(test.statistic),'p_value':float(test.pvalue),
                'interpretation':'Allocation-count diagnostic, not proof of randomization.'})


def evaluate(root, cfg):
    start = time.perf_counter()
    root = Path(root)
    lock = verify_lock(root)
    df, split = read_split(root, cfg)
    state = json.loads((root/'outputs/tables/development_manifest.json').read_text())
    if state['fit_id_sha256'] != digest_ids(df.loc[split=='development','internal_id']):
        raise RuntimeError('Fitting provenance does not match development IDs')
    models = joblib.load(root/'artifacts/models.joblib')
    with threadpool_limits(limits=1):
        evaluate_policies(root, df, split, models, cfg)
        population_summaries(root, df, cfg, state)
    manifest_path = root/'outputs/tables/evaluation_manifest.json'
    result = {'evaluation_lock_sha256': sha256(root/'outputs/tables/evaluation_lock.json'),
        'model_sha256': lock['model_sha256'], 'seed':cfg['seed'],
        'bootstrap_replicates':cfg['bootstrap_replicates'],
        'evaluation_seconds':time.perf_counter()-start,
        'python':platform.python_version(), 'threads':1,
        'note':'CPU, fixed trained policies, conditional evaluation uncertainty.'}
    # Preserve first-evaluation timing during reproducibility reruns.
    if not manifest_path.exists():
        write_json(manifest_path, result)
    return result
