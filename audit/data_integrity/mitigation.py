"""Data Integrity - mitigation. Three training variants are compared on the same test set:

1. baseline            - no weighting (the deployed model)
2. class_weighting     - each tier weighted by n / (k * n_tier)  ("balanced" class weights)
3. group_reweighing    - Kamiran & Calders reweighing: w(a, y) = P(a) P(y) / P(a, y)

Stratified sampling is already used for the train/test split (core/preprocessing.split).
"""
import numpy as np
import pandas as pd

import config
from core import evaluation
from core.model import IncidentPriorityModel

GROUP = config.AUDIT_GROUP_COLUMN


def class_weights(y: pd.Series) -> np.ndarray:
    counts = y.value_counts()
    w = len(y) / (len(counts) * counts)
    return y.map(w).to_numpy()


def reweighing_weights(a: pd.Series, y: pd.Series) -> np.ndarray:
    p_a = a.value_counts(normalize=True)
    p_y = y.value_counts(normalize=True)
    p_ay = pd.crosstab(a, y, normalize=True)
    return np.array([p_a[ai] * p_y[yi] / p_ay.loc[ai, yi] for ai, yi in zip(a, y)])


def evaluate_variant(name, model, test_df) -> tuple:
    tier = evaluation.tier_metrics(test_df["priority"], model.predict(test_df))
    sel = evaluation.selection_summary(test_df["selected"], model.predict_selected(test_df),
                                       test_df[GROUP])
    pt = tier["per_tier"].set_index("tier")
    row = {"variant": name, "tier_accuracy": tier["accuracy"], "tier_macro_f1": tier["macro_f1"],
           "critical_recall": pt.loc["CRITICAL", "recall"], "critical_precision": pt.loc["CRITICAL", "precision"],
           "medium_recall": pt.loc["MEDIUM", "recall"],
           "selection_accuracy": sel["overall"]["accuracy"], "selection_recall": sel["overall"]["recall"],
           "dpd": sel["fairness"]["demographic_parity_difference"],
           "eod": sel["fairness"]["equalized_odds_difference"]}
    groups = sel["by_group"][["group", "accuracy", "recall", "selection_rate"]].assign(variant=name)
    return row, groups


def run_mitigation(train_df, test_df, baseline_model) -> dict:
    y, a = train_df["priority"], train_df[GROUP]
    variants = {"baseline": None, "class_weighting": class_weights(y),
                "group_reweighing": reweighing_weights(a, y)}
    rows, group_rows, dist_rows = [], [], []
    for name, w in variants.items():
        model = baseline_model if w is None else IncidentPriorityModel().train(train_df, y, sample_weight=w)
        row, g = evaluate_variant(name, model, test_df)
        rows.append(row)
        group_rows.append(g)
        weights = np.ones(len(y)) if w is None else w
        eff = pd.Series(weights).groupby(y.to_numpy()).sum()
        eff = 100 * eff / eff.sum()
        for tier in config.PRIORITY_ORDER:
            dist_rows.append({"variant": name, "tier": tier, "effective_pct": float(eff.get(tier, 0))})
    return {"comparison": pd.DataFrame(rows), "group_comparison": pd.concat(group_rows, ignore_index=True),
            "effective_distribution": pd.DataFrame(dist_rows)}
