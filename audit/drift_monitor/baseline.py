"""Drift Monitor, step 3 - baseline model audit on the unperturbed test set (Fairlearn MetricFrame),
plus the 'resting' drift level between training and unperturbed test data."""
import numpy as np

import config
from core import evaluation
from audit.drift_monitor.drift import compute_psi, ks_per_feature

GROUP = config.AUDIT_GROUP_COLUMN


def psi_feature_name(top_features: list) -> str:
    """PSI is also tracked for the most important continuous feature (from Fairness & XAI SHAP)."""
    from core.feature_engineering import DRIFT_FEATURES
    for f in top_features or []:
        if f in DRIFT_FEATURES:
            return f
    return "src_bytes"


def compute_baseline(model, train_df, test_df, psi_feature: str) -> dict:
    y_pred = model.predict_selected(test_df)
    sel = evaluation.selection_summary(test_df["selected"], y_pred, test_df[GROUP])
    ks = ks_per_feature(train_df, test_df)
    train_scores = model.selection_score(train_df)
    test_scores = model.selection_score(test_df)
    tier_pred, tier_true = model.predict(test_df), test_df["priority"].to_numpy()
    tier_acc = float(np.mean(tier_pred == tier_true))
    critical_recall = float(np.mean(tier_pred[tier_true == "CRITICAL"] == "CRITICAL"))
    by_group = sel["by_group"].set_index("group")
    return {
        "accuracy": sel["overall"]["accuracy"], "precision": sel["overall"]["precision"],
        "recall": sel["overall"]["recall"], "f1": sel["overall"]["f1"],
        "selection_rate": sel["overall"]["selection_rate"], "tier_accuracy": tier_acc,
        "critical_recall": critical_recall,
        "dpd": sel["fairness"]["demographic_parity_difference"],
        "eod": sel["fairness"]["equalized_odds_difference"],
        "max_ks": float(ks["ks_stat"].max()), "mean_ks": float(ks["ks_stat"].mean()),
        "psi": compute_psi(train_scores, test_scores),
        "psi_feature": compute_psi(train_df[psi_feature], test_df[psi_feature]),
        "psi_feature_name": psi_feature,
        "group_accuracy": by_group["accuracy"].to_dict(),
        "group_selection_rate": by_group["selection_rate"].to_dict(),
        "group_recall": by_group["recall"].to_dict(),
        "group_count": by_group["count"].to_dict(),
        "rows": int(len(test_df)),
    }, train_scores
