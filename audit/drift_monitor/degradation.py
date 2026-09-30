"""Drift Monitor, steps 4-6 - run every deployment window and record drift + degradation."""
import numpy as np
import pandas as pd

import config
from core import evaluation
from audit.drift_monitor.drift import compute_psi, ks_per_feature, make_drifted_window

GROUP = config.AUDIT_GROUP_COLUMN


def audit_window(model, train_df, train_scores, win: pd.DataFrame, window_idx: int, psi_feature: str):
    y_pred = model.predict_selected(win)
    sel = evaluation.selection_summary(win["selected"], y_pred, win[GROUP])
    ks = ks_per_feature(train_df, win).assign(window=window_idx)
    tier_pred = model.predict(win)
    row = {
        "window": window_idx,
        "accuracy": sel["overall"]["accuracy"], "precision": sel["overall"]["precision"],
        "recall": sel["overall"]["recall"], "f1": sel["overall"]["f1"],
        "selection_rate": sel["overall"]["selection_rate"],
        "tier_accuracy": float(np.mean(tier_pred == win["priority"].to_numpy())),
        "critical_recall": float(np.mean(tier_pred[win["priority"].to_numpy() == "CRITICAL"] == "CRITICAL"))
        if (win["priority"] == "CRITICAL").any() else float("nan"),
        "max_ks": float(ks["ks_stat"].max()), "mean_ks": float(ks["ks_stat"].mean()),
        "max_ks_feature": ks.loc[ks["ks_stat"].idxmax(), "feature"],
        "psi": compute_psi(train_scores, model.selection_score(win)),
        "psi_feature": compute_psi(train_df[psi_feature], win[psi_feature]),
        "dpd": sel["fairness"]["demographic_parity_difference"],
        "eod": sel["fairness"]["equalized_odds_difference"],
    }
    groups = sel["by_group"][["group", "accuracy", "selection_rate", "recall", "false_positive_rate",
                              "false_negative_rate", "count"]].assign(window=window_idx)
    return row, groups, ks


def run_windows(model, train_df, test_df, novel_df, train_scores, psi_feature):
    rows, group_rows, ks_rows, compositions = [], [], [], []
    for w in range(1, config.N_DRIFT_WINDOWS + 1):
        win, info = make_drifted_window(test_df, novel_df, w)
        row, groups, ks = audit_window(model, train_df, train_scores, win, w, psi_feature)
        row.update({"novel_share": info["novel_share"], "minority_share": info["minority_share_actual"]})
        rows.append(row)
        group_rows.append(groups)
        ks_rows.append(ks)
        compositions.append(info)
    return (pd.DataFrame(rows), pd.concat(group_rows, ignore_index=True),
            pd.concat(ks_rows, ignore_index=True), pd.DataFrame(compositions))
