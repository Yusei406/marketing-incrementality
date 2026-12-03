"""Effect estimands and paired, treatment-stratified bootstrap."""
import numpy as np
from scipy.stats import norm, t as student_t


def difference_in_means(y, treatment):
    y, treatment = np.asarray(y, float), np.asarray(treatment, int)
    a, b = y[treatment == 1], y[treatment == 0]
    if min(len(a), len(b)) < 2:
        raise ValueError('At least two observations in each arm are required for a confidence interval')
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1)) if se else np.inf
    estimate = a.mean() - b.mean()
    half = student_t.ppf(.975, df) * se
    return {'estimate': float(estimate), 'ci_low': float(estimate-half),
            'ci_high': float(estimate+half), 'standard_error': float(se),
            'n_treated': len(a), 'n_control': len(b),
            'mean_treated': float(a.mean()), 'mean_control': float(b.mean()),
            'sum_treated': float(a.sum()), 'sum_control': float(b.sum())}


def ipw_scores(y, treatment, propensity=0.5):
    y, treatment = np.asarray(y, float), np.asarray(treatment)
    if not 0 < propensity < 1 or not np.isin(treatment, [0, 1]).all():
        raise ValueError('Binary assignment and 0 < e < 1 required')
    if y.ndim != 1 or treatment.shape != y.shape or not np.isfinite(y).all():
        raise ValueError('Finite, aligned one-dimensional arrays required')
    return treatment * y / propensity - (1-treatment) * y / (1-propensity)


def top_fraction(score, ids, q):
    score, ids = np.asarray(score, float), np.asarray(ids, str)
    if not 0 <= q <= 1 or len(score) != len(ids) or not np.isfinite(score).all():
        raise ValueError('Invalid scores, IDs, or q')
    # Floor guarantees the capacity is never exceeded. IDs break ties only.
    k = int(np.floor(len(score) * q))
    chosen = np.zeros(len(score))
    chosen[np.lexsort((ids, -score))[:k]] = 1
    return chosen


def paired_stratified_bootstrap(contributions, treatment, replicates, seed):
    """Exactly equivalent to row resampling within arms, with rows compressed.

    Identical *contribution vectors* are multinomial categories (including zeros).
    This is a computational identity, NOT deduplication of customer data.
    A single set of draws covers all policies and outcomes, preserving pairing.
    Policy membership and fitted models remain fixed, including score cutoffs.
    """
    z = np.asarray(contributions, float)
    if z.ndim == 1:
        z = z[:, None]
    t = np.asarray(treatment)
    if len(t) != len(z) or not np.isin(t, [0, 1]).all() or not np.isfinite(z).all():
        raise ValueError('Invalid bootstrap arrays')
    rng = np.random.default_rng(seed)
    estimates = np.zeros((replicates, z.shape[1]))
    for arm in [0, 1]:
        rows = z[t == arm]
        if len(rows) == 0:
            raise ValueError('Both assignment arms required')
        unique, counts = np.unique(rows, axis=0, return_counts=True)
        weights = rng.multinomial(len(rows), counts / len(rows), size=replicates)
        estimates += weights @ unique / len(z)
    return estimates


def summarize_bootstrap(point, draws):
    lo, hi = np.quantile(draws, [.025, .975], axis=0)
    return {'estimate': float(point), 'ci_low': float(lo), 'ci_high': float(hi)}


def rough_mde(p1, p0, n1, n0):
    """Two-sided alpha=.05, 80% power normal approximation; not post-hoc power."""
    return float((norm.ppf(.975) + norm.ppf(.8)) *
                 np.sqrt(p1*(1-p1)/n1 + p0*(1-p0)/n0))
