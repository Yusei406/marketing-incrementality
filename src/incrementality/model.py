"""T-learner: three fitted arm models; the control is shared across comparisons."""
import warnings

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, brier_score_loss, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from .data import FEATURES


def features(df):
    """Explicit allowlist; IDs, assignment, and post-treatment columns never enter."""
    return df.loc[:, FEATURES].copy()


def pipeline(C=1.0):
    transform = ColumnTransformer([
        ('history', Pipeline([('log1p', FunctionTransformer(np.log1p, feature_names_out='one-to-one')),
                              ('scale', StandardScaler())]), ['history']),
        ('recency', StandardScaler(), ['recency']),
        ('binary', 'passthrough', ['mens', 'womens', 'newbie']),
        ('categorical', OneHotEncoder(handle_unknown='ignore', sparse_output=False),
         ['zip_code', 'channel']),
    ], remainder='drop')
    return Pipeline([('preprocess', transform),
                     ('model', LogisticRegression(C=C, solver='lbfgs', max_iter=2000,
                                                   tol=1e-8, class_weight=None))])


def tune_arm(df, cfg):
    X, y = features(df), df.conversion.to_numpy()
    cv = StratifiedKFold(cfg['cv_folds'], shuffle=True, random_state=cfg['seed'])
    search = GridSearchCV(pipeline(), {'model__C': cfg['C_grid']},
                          scoring={'log_loss': 'neg_log_loss', 'brier': 'neg_brier_score'},
                          refit='log_loss', cv=cv, n_jobs=1, error_score='raise')
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        search.fit(X, y)
    oof = cross_val_predict(search.best_estimator_, X, y, cv=cv, method='predict_proba')[:, 1]
    baseline = np.empty(len(y))
    for tr, va in cv.split(X, y):
        baseline[va] = y[tr].mean()
    metrics = {'C': float(search.best_params_['model__C']), 'n': len(y), 'events': int(y.sum()),
               'oof_log_loss': float(log_loss(y, oof)), 'oof_brier': float(brier_score_loss(y, oof)),
               'oof_auc': float(roc_auc_score(y, oof)),
               'baseline_log_loss': float(log_loss(y, baseline)),
               'baseline_brier': float(brier_score_loss(y, baseline)),
               'observed_rate': float(y.mean()), 'oof_mean_probability': float(oof.mean()),
               'note': 'Development diagnostics reuse C-selection folds; not independent performance.'}
    candidates = [{'C': float(p['model__C']),
                   'mean_cv_log_loss': float(-search.cv_results_['mean_test_log_loss'][i]),
                   'mean_cv_brier': float(-search.cv_results_['mean_test_brier'][i])}
                  for i, p in enumerate(search.cv_results_['params'])]
    return search.best_estimator_, metrics, candidates


def score_pair(models, campaign, df):
    X = features(df)
    mu0 = models['No E-Mail'].predict_proba(X)[:, 1]
    mu1 = models[campaign].predict_proba(X)[:, 1]
    return mu0, mu1, mu1 - mu0
