"""Drift Monitor - drift simulation and drift detection (KS + PSI).

Adapted from the reference drift-audit method (make_drifted_window / compute_psi):
  kept    - seeded windows (RandomState(100 + w)), minority-subgroup share rising by
            SUBGROUP_SHIFT per window, mild measurement noise growing with w (BASE_NOISE_SCALE),
            KS vs the TRAINING distribution, PSI with decile buckets from the reference.
  changed - the original added extra noise to one hand-picked target group ("targeted
            degradation"). That forces a chosen group to fail, so it is removed. Instead, each
            window draws a growing share of records from KDDTest+ — real traffic collected later
            that contains attack types never seen in training (changing attack patterns).
            Noise is applied only to [0, 1] rate features (clipped, 2 d.p. like the source data):
            additive Gaussian noise on byte counts would create impossible negative values.
The timeline itself is SIMULATED; only the records are real.
"""
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

import config
from core.feature_engineering import DRIFT_FEATURES, RATE_FEATURES

GROUP = config.AUDIT_GROUP_COLUMN


def _sample_pool(pool: pd.DataFrame, n: int, minority: str, minority_prop: float, rng) -> pd.DataFrame:
    if n <= 0:
        return pool.iloc[0:0]
    mino_idx = pool.index[pool[GROUP] == minority]
    rest_idx = pool.index[pool[GROUP] != minority]
    n_min = int(round(n * minority_prop))
    idx = np.concatenate([rng.choice(mino_idx, size=n_min, replace=True),
                          rng.choice(rest_idx, size=n - n_min, replace=True)])
    return pool.loc[idx]


def make_drifted_window(reference: pd.DataFrame, novel: pd.DataFrame, window_idx: int,
                        n: int = config.WINDOW_SIZE) -> tuple:
    rng = np.random.RandomState(100 + window_idx)
    shares = reference[GROUP].value_counts(normalize=True)
    minority, base_prop = shares.idxmin(), float(shares.min())
    minority_prop = min(0.95, base_prop + config.SUBGROUP_SHIFT * window_idx)
    novel_share = config.NOVEL_MAX_SHARE * window_idx / config.N_DRIFT_WINDOWS
    n_novel = int(round(n * novel_share))

    win = pd.concat([
        _sample_pool(reference, n - n_novel, minority, minority_prop, rng),
        _sample_pool(novel, n_novel, minority, minority_prop, rng),
    ])
    win = win.iloc[rng.permutation(len(win))].reset_index(drop=True).copy()

    for col in RATE_FEATURES:
        std = reference[col].std()
        noise = rng.normal(0, config.BASE_NOISE_SCALE * window_idx * std, size=len(win))
        # Only fractional rates are measured quantities; exact 0 / 1 are structural
        # ("no errors seen", "all connections to same service") and stay unchanged.
        fractional = (win[col] > 0) & (win[col] < 1)
        win.loc[fractional, col] = np.clip(win.loc[fractional, col] + noise[fractional.to_numpy()],
                                           0.01, 0.99).round(2)

    info = {"window": window_idx, "rows": int(len(win)), "novel_share": novel_share,
            "minority_group": minority, "minority_share_target": minority_prop,
            "minority_share_actual": float((win[GROUP] == minority).mean()),
            "noise_scale": config.BASE_NOISE_SCALE * window_idx}
    return win, info


def ks_per_feature(reference: pd.DataFrame, current: pd.DataFrame, features=DRIFT_FEATURES) -> pd.DataFrame:
    rows = []
    for col in features:
        r = ks_2samp(reference[col], current[col])
        rows.append({"feature": col, "ks_stat": float(r.statistic), "p_value": float(r.pvalue)})
    return pd.DataFrame(rows)


def compute_psi(expected, actual, buckets: int = config.PSI_BUCKETS) -> float:
    """PSI with bucket edges from the reference (expected) quantiles, as in the reference drift-audit method.
    np.unique() is added because many NSL-KDD features have repeated values, which would
    otherwise produce duplicate edges."""
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    edges = np.unique(np.percentile(expected, np.linspace(0, 100, buckets + 1)))
    if len(edges) < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, bins=edges)[0] / len(expected)
    a = np.histogram(actual, bins=edges)[0] / len(actual)
    e = np.where(e == 0, 1e-6, e)
    a = np.where(a == 0, 1e-6, a)
    return float(np.sum((a - e) * np.log(a / e)))
