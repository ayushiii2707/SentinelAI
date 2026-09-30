"""Data Integrity - dataset bias analysis (adapted from the reference Data Integrity lab method:
describe -> missing values -> class distribution -> group distribution -> bias sources).

Imbalance is NOT the same as unfairness: these are *potential* sources of bias that need
to be checked against model behaviour (Fairness & Explainability) before any fairness claim is made.
"""
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

import config
from core.feature_engineering import DRIFT_FEATURES, RATE_FEATURES
from core.preprocessing import (CATEGORICAL_COLUMNS, FEATURE_COLUMNS, NUMERIC_COLUMNS,
                                missing_summary)

GROUP = config.AUDIT_GROUP_COLUMN
HIST_FEATURES = ["src_bytes", "dst_bytes", "count", "serror_rate", "same_srv_rate", "dst_host_srv_count"]


def overview(df: pd.DataFrame) -> dict:
    dup_rows = int(df.duplicated(subset=FEATURE_COLUMNS + ["attack_label"]).sum())
    return {
        "rows": int(len(df)),
        "features": len(FEATURE_COLUMNS),
        "categorical_features": CATEGORICAL_COLUMNS,
        "numeric_features": NUMERIC_COLUMNS,
        "target": "priority (LOW / MEDIUM / HIGH / CRITICAL) derived from attack_label",
        "binary_decision": "selected = priority in " + str(config.SELECTED_TIERS),
        "audit_group": GROUP,
        "audit_group_note": config.AUDIT_GROUP_DESCRIPTION,
        "duplicate_rows": dup_rows,
        "total_missing_cells": int(df[FEATURE_COLUMNS].isna().sum().sum()),
    }


def class_distribution(df: pd.DataFrame) -> pd.DataFrame:
    counts = df["priority"].value_counts().reindex(config.PRIORITY_ORDER, fill_value=0)
    out = pd.DataFrame({"tier": counts.index, "count": counts.values})
    out["pct"] = 100 * out["count"] / out["count"].sum()
    return out


def category_distribution(train: pd.DataFrame, novel: pd.DataFrame) -> pd.DataFrame:
    """Attack-category mix in the development data vs the later KDDTest+ collection."""
    a = train["attack_category"].value_counts(normalize=True)
    b = novel["attack_category"].value_counts(normalize=True)
    cats = ["normal", "Probe", "DoS", "R2L", "U2R"]
    return pd.DataFrame({"attack_category": cats,
                         "development_pct": [100 * a.get(c, 0) for c in cats],
                         "later_collection_pct": [100 * b.get(c, 0) for c in cats]})


def group_distribution(df: pd.DataFrame) -> tuple:
    counts = df[GROUP].value_counts()
    groups = pd.DataFrame({"group": counts.index, "count": counts.values})
    groups["pct"] = 100 * groups["count"] / groups["count"].sum()
    ct = pd.crosstab(df[GROUP], df["priority"]).reindex(columns=config.PRIORITY_ORDER, fill_value=0)
    chi2, p, dof, _ = chi2_contingency(ct)
    n = ct.values.sum()
    cramers_v = float(np.sqrt(chi2 / (n * (min(ct.shape) - 1))))
    row_pct = (100 * ct.div(ct.sum(axis=1), axis=0)).reset_index().melt(
        id_vars=GROUP, var_name="tier", value_name="pct").rename(columns={GROUP: "group"})
    row_pct["count"] = ct.reset_index().melt(id_vars=GROUP, value_name="c")["c"].values
    base_rate = df.groupby(GROUP)["selected"].mean().rename("true_selection_rate").reset_index()
    base_rate = base_rate.rename(columns={GROUP: "group"})
    test = {"chi2": float(chi2), "p_value": float(p), "dof": int(dof), "cramers_v": cramers_v}
    return groups, row_pct, base_rate, test


def group_missingness(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for g, sub in df.groupby(GROUP):
        rows.append({"group": g, "missing_cells": int(sub[FEATURE_COLUMNS].isna().sum().sum()),
                     "missing_pct": float(100 * sub[FEATURE_COLUMNS].isna().mean().mean())})
    return pd.DataFrame(rows)


def feature_histograms(df: pd.DataFrame, bins: int = 20) -> pd.DataFrame:
    """Histogram of log1p(feature) by audit group (fraction within group) for the dashboard."""
    rows = []
    for feat in HIST_FEATURES:
        vals = np.log1p(df[feat].clip(lower=0)) if feat not in RATE_FEATURES else df[feat]
        edges = np.linspace(vals.min(), vals.max(), bins + 1)
        for g, sub in vals.groupby(df[GROUP]):
            h, _ = np.histogram(sub, bins=edges)
            for i in range(bins):
                rows.append({"feature": feat, "transform": "raw" if feat in RATE_FEATURES else "log1p",
                             "group": g, "bin_left": edges[i], "bin_right": edges[i + 1],
                             "fraction": h[i] / max(len(sub), 1)})
    return pd.DataFrame(rows)


def feature_group_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for feat in HIST_FEATURES:
        for g, sub in df.groupby(GROUP):
            rows.append({"feature": feat, "group": g, "mean": sub[feat].mean(),
                         "median": sub[feat].median(), "std": sub[feat].std(),
                         "zero_fraction": float((sub[feat] == 0).mean())})
    return pd.DataFrame(rows)


def sparsity(df: pd.DataFrame) -> pd.DataFrame:
    z = (df[NUMERIC_COLUMNS] == 0).mean().sort_values(ascending=False)
    return pd.DataFrame({"feature": z.index, "zero_fraction": z.values,
                         "near_constant": z.values >= 0.99})


def measurement_checks(df: pd.DataFrame) -> dict:
    """Measurement inconsistencies: conflicting labels for identical inputs, invalid ranges."""
    key = df[FEATURE_COLUMNS].astype(str).agg("|".join, axis=1)
    labels_per_vector = df.groupby(key)["priority"].nunique()
    conflicting_vectors = labels_per_vector[labels_per_vector > 1]
    rows_in_conflict = int(key.isin(conflicting_vectors.index).sum())
    out_of_range = int(((df[RATE_FEATURES] < 0) | (df[RATE_FEATURES] > 1)).sum().sum())
    constant = [c for c in NUMERIC_COLUMNS if df[c].nunique() <= 1]
    return {"identical_inputs_conflicting_labels": int(len(conflicting_vectors)),
            "rows_with_conflicting_labels": rows_in_conflict,
            "rate_values_out_of_range": out_of_range,
            "constant_features": constant}


def bias_indicators(cls, groups, test, measure, cat_shift, novel_only_attacks, missing_cells) -> pd.DataFrame:
    counts = cls.set_index("tier")["count"]
    imbalance = float(counts.max() / max(counts.min(), 1))
    g = groups.set_index("group")["pct"]
    tvd = float(0.5 * np.abs(cat_shift["development_pct"] - cat_shift["later_collection_pct"]).sum() / 100)
    rows = [
        {"indicator": "Class imbalance (majority / minority tier)", "bias_type": "Class imbalance",
         "value": round(imbalance, 1), "basis": "ratio > 10 treated as severe imbalance",
         "flagged": imbalance > 10,
         "interpretation": f"Largest tier is {imbalance:.0f}x the CRITICAL tier; rare critical "
                           "incidents are under-represented, risking low recall on them."},
        {"indicator": "Smallest audit-group share (%)", "bias_type": "Representation / sampling",
         "value": round(float(g.min()), 2), "basis": "share < 10% treated as under-represented",
         "flagged": float(g.min()) < 10,
         "interpretation": f"Group '{g.idxmin()}' has only {g.min():.1f}% of records; group-level "
                           "metrics for it are estimated from fewer samples."},
        {"indicator": "Group x priority dependence (Cramér's V)", "bias_type": "Representation",
         "value": round(test["cramers_v"], 3), "basis": "chi-square test; V > 0.3 = strong association",
         "flagged": test["cramers_v"] > 0.3,
         "interpretation": "Priority mix differs strongly by protocol, so equal selection rates "
                           "across groups should NOT be expected (base rates differ)."},
        {"indicator": "Identical inputs with conflicting labels", "bias_type": "Measurement",
         "value": measure["identical_inputs_conflicting_labels"], "basis": "any > 0 flagged",
         "flagged": measure["identical_inputs_conflicting_labels"] > 0,
         "interpretation": f"{measure['rows_with_conflicting_labels']} rows share an identical "
                           "feature vector with a record of a different priority (label noise)."},
        {"indicator": "Attack-mix shift vs later collection (TVD)", "bias_type": "Historical / sampling",
         "value": round(tvd, 3), "basis": "total variation distance; > 0.1 flagged",
         "flagged": tvd > 0.1,
         "interpretation": "The development data (1998 DARPA-derived simulation) does not reflect "
                           "the attack mix of the later collection."},
        {"indicator": "Attack types unseen in training", "bias_type": "Historical",
         "value": len(novel_only_attacks), "basis": "any > 0 flagged",
         "flagged": len(novel_only_attacks) > 0,
         "interpretation": "Later data contains attack types never seen in training: "
                           + ", ".join(novel_only_attacks[:8]) + ("..." if len(novel_only_attacks) > 8 else "")},
        {"indicator": "Missing cells", "bias_type": "Missing data", "value": missing_cells,
         "basis": "any > 0 flagged", "flagged": missing_cells > 0,
         "interpretation": ("No missing values; imputation is kept in the pipeline for robustness "
                            "to future data.") if missing_cells == 0 else
                           f"{missing_cells} missing cells; see group-wise missingness."},
    ]
    return pd.DataFrame(rows)


def analyze(train_df, test_df, novel_df) -> dict:
    df = pd.concat([train_df, test_df], ignore_index=True)   # the full development dataset
    cls = class_distribution(df)
    groups, group_tier, base_rate, test = group_distribution(df)
    measure = measurement_checks(df)
    cat_shift = category_distribution(df, novel_df)
    novel_only = sorted(set(novel_df["attack_label"]) - set(df["attack_label"]))
    miss = missing_summary(df)
    indicators = bias_indicators(cls, groups, test, measure, cat_shift, novel_only,
                                 int(miss["missing_count"].sum()))
    return {
        "overview": overview(df), "class_distribution": cls, "group_distribution": groups,
        "group_tier_distribution": group_tier, "group_base_rates": base_rate,
        "independence_test": test, "missing": miss, "group_missing": group_missingness(df),
        "feature_histograms": feature_histograms(df), "feature_group_stats": feature_group_stats(df),
        "sparsity": sparsity(df), "measurement": measure, "category_shift": cat_shift,
        "novel_only_attacks": novel_only, "indicators": indicators,
        "attack_category_counts": df["attack_category"].value_counts().to_dict(),
    }
