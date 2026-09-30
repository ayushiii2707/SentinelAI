"""Data Integrity runner: analyse -> mitigate -> persist."""
from core import result_store
from audit.data_integrity.analyzer import analyze
from audit.data_integrity.mitigation import run_mitigation

EXP = "data_integrity"


def run(system: dict) -> dict:
    res = analyze(system["train_df"], system["test_df"], system["novel_df"])
    mit = run_mitigation(system["train_df"], system["test_df"], system["model"])

    tables = {k: res[k] for k in ["class_distribution", "group_distribution", "group_tier_distribution",
                                  "group_base_rates", "missing", "group_missing", "feature_histograms",
                                  "feature_group_stats", "sparsity", "category_shift", "indicators"]}
    tables.update({"mitigation_comparison": mit["comparison"],
                   "mitigation_group_comparison": mit["group_comparison"],
                   "mitigation_effective_distribution": mit["effective_distribution"]})
    for name, df in tables.items():
        result_store.save_csv(EXP, name, df)

    cmp_ = mit["comparison"].set_index("variant")
    best = cmp_["critical_recall"].idxmax()
    summary = {
        "overview": res["overview"],
        "independence_test": res["independence_test"],
        "measurement": res["measurement"],
        "novel_only_attacks": res["novel_only_attacks"],
        "attack_category_counts": res["attack_category_counts"],
        "imbalance_ratio": float(res["class_distribution"]["count"].max()
                                 / res["class_distribution"]["count"].min()),
        "critical_share_pct": float(res["class_distribution"].set_index("tier").loc["CRITICAL", "pct"]),
        "smallest_group": res["group_distribution"].iloc[-1]["group"],
        "smallest_group_pct": float(res["group_distribution"]["pct"].min()),
        "indicators_flagged": int(res["indicators"]["flagged"].sum()),
        "indicators_total": int(len(res["indicators"])),
        "mitigation": {
            "variants": list(cmp_.index),
            "best_critical_recall_variant": best,
            "baseline_critical_recall": float(cmp_.loc["baseline", "critical_recall"]),
            "best_critical_recall": float(cmp_.loc[best, "critical_recall"]),
            "baseline_tier_accuracy": float(cmp_.loc["baseline", "tier_accuracy"]),
            "best_tier_accuracy": float(cmp_.loc[best, "tier_accuracy"]),
            "status": "Demonstrated (not deployed)",
        },
        "note": "Bias does not automatically imply unfairness; this audit identifies potential "
                "sources of bias that require further evaluation.",
    }
    result_store.save_json(EXP, "summary", summary)
    result_store.mark_complete(EXP, [f"{n}.csv" for n in tables] + ["summary.json"])
    return summary
