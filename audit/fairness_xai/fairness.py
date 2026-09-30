"""Fairness & XAI - fairness audit (same Fairlearn metric set as the reference Fairness & XAI lab method, applied to the
binary 'selected for immediate investigation' decision, grouped by network protocol)."""
import numpy as np
import pandas as pd

import config
from core import evaluation

GROUP = config.AUDIT_GROUP_COLUMN


def audit(test_df: pd.DataFrame, preds: pd.DataFrame) -> dict:
    y_true, y_pred, groups = preds["true_selected"], preds["pred_selected"], preds[GROUP]
    sel = evaluation.selection_summary(y_true, y_pred, groups)
    tier = evaluation.tier_metrics(preds["true_priority"], preds["pred_priority"])

    # How much of the DPD is simply the difference in true base rates between groups?
    # (DPD of a hypothetical perfect model that predicts the true labels.)
    label_dpd = evaluation.fairness_gaps(y_true, y_true, groups)["demographic_parity_difference"]

    tier_by_group = (preds.assign(correct=preds["true_priority"] == preds["pred_priority"])
                     .groupby(GROUP)["correct"].mean().rename("tier_accuracy").reset_index()
                     .rename(columns={GROUP: "group"}))
    by_group = sel["by_group"].merge(tier_by_group, on="group")
    base = preds.groupby(GROUP)["true_selected"].mean().rename("true_base_rate").reset_index()
    by_group = by_group.merge(base.rename(columns={GROUP: "group"}), on="group")

    bin_cm = np.array(pd.crosstab(y_true, y_pred).reindex(index=[0, 1], columns=[0, 1], fill_value=0))
    cms = pd.concat([
        evaluation.confusion_long(tier["confusion_matrix"], tier["labels"], "priority_tier"),
        evaluation.confusion_long(bin_cm, ["Not selected", "Selected"], "selection"),
    ], ignore_index=True)

    f = sel["fairness"]
    dpd, eod = f["demographic_parity_difference"], f["equalized_odds_difference"]
    excess = round(dpd - label_dpd, 3) + 0.0   # + 0.0 turns -0.0 into 0.0
    dpd_note = (f"DPD is {dpd:.3f}; a perfect model would already have DPD {label_dpd:.3f} because "
                f"true base rates differ by protocol, so only {excess:+.3f} is attributable to the model.")
    if eod <= config.ETHICS_TOLERANCES["eod_pass"]:
        status = "ACCEPTABLE"
        status_note = f"Error rates are similar across groups (EOD {eod:.3f}). " + dpd_note
    elif eod <= config.ETHICS_TOLERANCES["eod_partial"]:
        status = "REVIEW"
        status_note = f"Moderate error-rate disparity across groups (EOD {eod:.3f}). " + dpd_note
    else:
        status = "CONCERN"
        status_note = f"Large error-rate disparity across groups (EOD {eod:.3f}). " + dpd_note

    metrics = {
        "overall_selection": sel["overall"],
        "fairness": f,
        "label_base_rate_dpd": label_dpd,
        "dpd_excess_over_base_rate": dpd - label_dpd,
        "tier": {"accuracy": tier["accuracy"], "macro_f1": tier["macro_f1"],
                 "weighted_f1": tier["weighted_f1"]},
        "fairness_status": status,
        "fairness_status_note": status_note,
        "audit_group": GROUP,
        "audit_group_note": config.AUDIT_GROUP_DESCRIPTION,
        "positive_class": "selected for immediate investigation (predicted HIGH or CRITICAL)",
    }
    return {"metrics": metrics, "by_group": by_group, "per_tier": tier["per_tier"],
            "confusion": cms}
