"""Data provenance, validation, and outcome-independent splitting."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

FEATURES = ['recency', 'history', 'mens', 'womens', 'zip_code', 'newbie', 'channel']
OUTCOMES = ['visit', 'conversion', 'spend']
COLUMNS = ['recency', 'history_segment', 'history', 'mens', 'womens',
           'zip_code', 'newbie', 'channel', 'segment', *OUTCOMES]
ARMS = ['Mens E-Mail', 'Womens E-Mail', 'No E-Mail']


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest_ids(ids):
    return hashlib.sha256('\n'.join(sorted(map(str, ids))).encode()).hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + '\n', encoding='utf-8')


def validate(df):
    if list(df.columns) != COLUMNS or len(df) != 64000:
        raise ValueError('Unexpected Hillstrom schema or row count')
    if df.isna().any().any():
        raise ValueError('Missing values require an explicit plan amendment')
    if set(df.segment) != set(ARMS):
        raise ValueError('Unexpected treatment labels')
    for c in ['mens', 'womens', 'newbie', 'visit', 'conversion']:
        if not df[c].isin([0, 1]).all():
            raise ValueError(f'{c} must be binary')
    if not (df.conversion == (df.spend > 0)).all():
        raise ValueError('Conversion/spend inconsistency')
    if not (df.conversion <= df.visit).all():
        raise ValueError('Purchase without visit')
    if not df.recency.between(1, 12).all() or (df[['history', 'spend']] < 0).any().any():
        raise ValueError('Unexpected numeric ranges')


def load_data(root, cfg):
    path = Path(root) / 'data/raw/hillstrom.csv'
    file_hash = sha256(path)
    if file_hash != cfg['original_sha256']:
        raise ValueError('Raw bytes differ from the locked input')
    df = pd.read_csv(path)
    validate(df)
    # Original 1-based data row (header excluded). No deduplication.
    df['internal_id'] = [f'{file_hash}:{i:05d}' for i in range(1, len(df) + 1)]
    return df


def split_ids(df, seed, test_fraction):
    """Never accesses outcomes; independent RNG for each sorted assignment arm."""
    assignments = pd.Series('development', index=df.index, name='split')
    for arm, child in zip(sorted(ARMS), np.random.SeedSequence(seed).spawn(3)):
        positions = df.index[df.segment == arm].to_numpy()
        perm = np.random.default_rng(child).permutation(positions)
        n_test = int(np.ceil(len(positions) * test_fraction))
        assignments.loc[perm[:n_test]] = 'final'
    return assignments


def audit_and_split(root, cfg):
    root = Path(root)
    df = load_data(root, cfg)
    audit = {'n_rows': len(df), 'n_columns': len(COLUMNS),
             'sha256': cfg['original_sha256'],
             'columns': {c: str(df[c].dtype) for c in COLUMNS},
             'arm_counts': df.segment.value_counts().sort_index().to_dict(),
             'missing_counts': df[COLUMNS].isna().sum().to_dict(),
             'duplicate_complete_rows_retained': int(df[COLUMNS].duplicated().sum()),
             'duplicate_feature_rows_retained': int(df[FEATURES].duplicated().sum()),
             'conversion_spend_mismatches': int((df.conversion != (df.spend > 0)).sum()),
             'purchase_without_visit': int((df.conversion > df.visit).sum()),
             'numeric_ranges': {c: {'min': float(df[c].min()), 'max': float(df[c].max())}
                                for c in COLUMNS if pd.api.types.is_numeric_dtype(df[c])},
             'category_values': {c: sorted(df[c].unique().tolist()) for c in COLUMNS
                                 if not pd.api.types.is_numeric_dtype(df[c])}}
    split = split_ids(df, cfg['seed'], cfg['test_fraction'])
    private = df[['internal_id', 'segment']].assign(split=split)
    private.to_csv(root / 'data/processed/split_manifest.csv', index=False)
    manifest = {'seed': cfg['seed'], 'algorithm': 'per-arm default_rng(SeedSequence.spawn), ceil(n*0.3)',
                'raw_sha256': cfg['original_sha256'],
                'split_manifest_sha256': sha256(root / 'data/processed/split_manifest.csv'),
                'counts': private.groupby(['segment', 'split']).size().unstack().to_dict('index'),
                'id_hashes': {s: digest_ids(df.loc[split == s, 'internal_id'])
                              for s in ['development', 'final']}}
    write_json(root / 'outputs/tables/data_audit.json', audit)
    write_json(root / 'outputs/tables/split_summary.json', manifest)
    return audit, manifest


def read_split(root, cfg):
    df = load_data(root, cfg)
    manifest = pd.read_csv(Path(root) / 'data/processed/split_manifest.csv')
    if not df.internal_id.equals(manifest.internal_id):
        raise ValueError('Split IDs do not match source row order')
    expected = split_ids(df, cfg['seed'], cfg['test_fraction'])
    if not expected.reset_index(drop=True).equals(manifest['split']):
        raise ValueError('Split is inconsistent with the fixed seed and algorithm')
    return df, manifest['split']
