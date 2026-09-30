"""Fairness & XAI - SHAP explainability.

The reference Fairness & XAI lab method used shap.TreeExplainer on a Random Forest. SentinelAI's deployed model is a
multinomial Logistic Regression, so shap.LinearExplainer is the matching exact explainer. SHAP
values are in log-odds (logit) space of each priority tier. One-hot columns are summed back to their
source feature (valid because linear SHAP values are additive).
"""
import numpy as np
import pandas as pd
import shap

import config
from core.feature_engineering import original_feature
from core.preprocessing import FEATURE_COLUMNS


def _explain_sample(test_df: pd.DataFrame) -> pd.DataFrame:
    """Stratified by true tier so rare CRITICAL incidents are represented."""
    per_tier = config.SHAP_EXPLAIN_SIZE // len(config.PRIORITY_ORDER)
    parts = [g.sample(min(len(g), per_tier), random_state=config.RANDOM_STATE)
             for _, g in test_df.groupby("priority")]
    return pd.concat(parts).sort_values("incident_id")


def explain(model, train_df: pd.DataFrame, test_df: pd.DataFrame) -> dict:
    clf = model.pipeline.named_steps["model"]
    classes = list(clf.classes_)
    names = model.feature_names_out()
    source = [original_feature(n) for n in names]

    background = model.transform(train_df.sample(config.SHAP_BACKGROUND_SIZE,
                                                 random_state=config.RANDOM_STATE))
    explainer = shap.LinearExplainer(clf, shap.maskers.Independent(background,
                                                                    max_samples=len(background)))

    # ---- global: mean |SHAP| over a random test sample -----------------------------------------
    global_sample = test_df.sample(2000, random_state=config.RANDOM_STATE)
    sv_global = np.asarray(explainer.shap_values(model.transform(global_sample)))   # (n, f, k)
    rows = []
    for k, tier in enumerate(classes):
        per_feat = pd.DataFrame(sv_global[:, :, k], columns=source).T.groupby(level=0).sum().T
        imp = per_feat.abs().mean()
        for feat, v in imp.items():
            rows.append({"feature": feat, "tier": tier, "mean_abs_shap": float(v)})
    global_imp = pd.DataFrame(rows)
    overall = (global_imp.groupby("feature")["mean_abs_shap"].mean().rename("mean_abs_shap")
               .reset_index().assign(tier="ALL (mean over tiers)"))
    global_imp = pd.concat([global_imp, overall], ignore_index=True)
    global_imp["rank"] = global_imp.groupby("tier")["mean_abs_shap"].rank(ascending=False, method="first").astype(int)

    # ---- local: stored explanations for a stratified sample of incidents -------------------------
    sample = _explain_sample(test_df)
    Xs = model.transform(sample)
    sv = np.asarray(explainer.shap_values(Xs))
    logits = clf.decision_function(Xs)
    proba = model.predict_proba(sample)
    pred = proba.idxmax(axis=1).to_numpy()
    expected = np.asarray(explainer.expected_value)
    additivity_error = float(np.abs(sv.sum(axis=1) + expected - logits).max())

    incident_rows, local_rows = [], []
    for i, (_, rec) in enumerate(sample.iterrows()):
        k = classes.index(pred[i])
        contrib = pd.Series(sv[i, :, k], index=source).groupby(level=0).sum()
        incident_rows.append({
            "incident_id": rec["incident_id"], "group": rec[config.AUDIT_GROUP_COLUMN],
            "attack_label": rec["attack_label"], "true_priority": rec["priority"],
            "pred_priority": pred[i], "pred_probability": float(proba.iloc[i][pred[i]]),
            "selection_score": float(proba.iloc[i][config.SELECTED_TIERS].sum()),
            "base_logit": float(expected[k]), "pred_logit": float(logits[i, k]),
        })
        for feat, v in contrib.items():
            local_rows.append({"incident_id": rec["incident_id"], "explained_tier": pred[i],
                               "feature": feat, "feature_value": str(rec[feat]) if feat in FEATURE_COLUMNS else "",
                               "shap_value": float(v)})
    local = pd.DataFrame(local_rows)
    local["abs_rank"] = local.groupby("incident_id")["shap_value"].transform(
        lambda s: s.abs().rank(ascending=False, method="first")).astype(int)

    return {
        "global_importance": global_imp.sort_values(["tier", "rank"]),
        "incidents": pd.DataFrame(incident_rows),
        "local": local.sort_values(["incident_id", "abs_rank"]),
        "meta": {"explainer": "shap.LinearExplainer (interventional, independent masker)",
                 "output_space": "log-odds (logit) of the explained priority tier",
                 "background_size": config.SHAP_BACKGROUND_SIZE,
                 "global_sample_size": int(len(global_sample)),
                 "explained_incidents": int(len(sample)),
                 "additivity_max_error": additivity_error,
                 "shap_version": shap.__version__},
    }
