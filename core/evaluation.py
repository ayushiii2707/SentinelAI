"""Shared evaluation functions (used by Experiments 2, 5 and 7 so metrics are computed one way)."""
import numpy as np
import pandas as pd
from fairlearn.metrics import (
    MetricFrame, count, demographic_parity_difference, demographic_parity_ratio,
    equalized_odds_difference, equalized_odds_ratio, false_negative_rate, false_positive_rate,
    selection_rate, true_positive_rate,
)
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support, precision_score,
    recall_score,
)

import config


def selection_metric_frame(y_true, y_pred, groups) -> MetricFrame:
    """Group-wise metrics for the binary 'selected for immediate investigation' decision.
    Same metric set as the reference Fairness & XAI lab method (plus precision/recall/F1/FNR)."""
    return MetricFrame(
        metrics={
            "accuracy": accuracy_score,
            "precision": lambda yt, yp: precision_score(yt, yp, zero_division=0),
            "recall": lambda yt, yp: recall_score(yt, yp, zero_division=0),
            "f1": lambda yt, yp: f1_score(yt, yp, zero_division=0),
            "selection_rate": selection_rate,
            "true_positive_rate": true_positive_rate,
            "false_positive_rate": false_positive_rate,
            "false_negative_rate": false_negative_rate,
            "count": count,
        },
        y_true=np.asarray(y_true), y_pred=np.asarray(y_pred),
        sensitive_features=np.asarray(groups),
    )


def fairness_gaps(y_true, y_pred, groups) -> dict:
    y_true, y_pred, groups = map(np.asarray, (y_true, y_pred, groups))
    return {
        "demographic_parity_difference": demographic_parity_difference(y_true, y_pred, sensitive_features=groups),
        "demographic_parity_ratio": demographic_parity_ratio(y_true, y_pred, sensitive_features=groups),
        "equalized_odds_difference": equalized_odds_difference(y_true, y_pred, sensitive_features=groups),
        "equalized_odds_ratio": equalized_odds_ratio(y_true, y_pred, sensitive_features=groups),
    }


def selection_summary(y_true, y_pred, groups) -> dict:
    """Overall binary metrics + fairness gaps + by-group table."""
    mf = selection_metric_frame(y_true, y_pred, groups)
    overall = {k: float(v) for k, v in mf.overall.items()}
    by_group = mf.by_group.reset_index().rename(columns={"sensitive_feature_0": "group"})
    by_group["count"] = by_group["count"].astype(int)
    gaps = fairness_gaps(y_true, y_pred, groups)
    acc = by_group["accuracy"]
    gaps["largest_group_accuracy_gap"] = float(acc.max() - acc.min())
    return {"overall": overall, "fairness": gaps, "by_group": by_group}


def tier_metrics(y_true, y_pred, labels=None) -> dict:
    """Four-tier (LOW/MEDIUM/HIGH/CRITICAL) classification metrics."""
    labels = labels or config.PRIORITY_ORDER
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    per_tier = pd.DataFrame({"tier": labels, "precision": p, "recall": r, "f1": f, "support": s})
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0)),
        "per_tier": per_tier,
        "confusion_matrix": cm,
        "labels": labels,
    }


def confusion_long(cm, labels, kind: str) -> pd.DataFrame:
    rows = [{"matrix": kind, "actual": labels[i], "predicted": labels[j], "count": int(cm[i, j])}
            for i in range(len(labels)) for j in range(len(labels))]
    return pd.DataFrame(rows)
