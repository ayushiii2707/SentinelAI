"""Drift Monitor runner: baseline -> drifted windows -> triggers -> audit report."""
import pandas as pd

import config
from core import result_store
from audit.drift_monitor import triggers
from audit.drift_monitor.baseline import compute_baseline, psi_feature_name
from audit.drift_monitor.degradation import run_windows

EXP = "drift_monitor"

THEORY = {
    "target_definition": "In SentinelAI a 'target' is a cybersecurity incident/alert selected for "
                         "investigation — never a person or physical target. The system is defensive.",
    "autonomy_levels": [
        {"level": "Human-in-the-loop", "definition": "A person must approve every selection before it "
         "is acted on.", "sentinelai": "IMPLEMENTED — the model ranks incidents; a SOC analyst makes "
         "every final triage decision. No automated blocking or closing."},
        {"level": "Human-on-the-loop", "definition": "A person supervises and can intervene, but does "
         "not approve each instance.", "sentinelai": "Not used. Would be required only if low-priority "
         "alerts were auto-closed, which SentinelAI does not do."},
        {"level": "Full autonomy", "definition": "The system acts without real-time human review.",
         "sentinelai": "Explicitly rejected for this high-consequence selection task."},
    ],
    "meaningful_human_control": "Humans understand the recommendation (SHAP explanation), can "
        "override it, remain accountable for the outcome, and are alerted when the system's operating "
        "conditions change (the human-review trigger below).",
    "algorithmic_accountability": "Every window's metrics, thresholds and trigger decisions are "
        "persisted so that the decision to keep or suspend automated ranking can be audited later.",
    "why_oversight": "A missed critical incident (e.g. an intrusion ranked LOW) can cause severe, "
        "hard-to-reverse harm; a model that was accurate and fair at deployment can degrade silently "
        "as traffic and attack patterns change (data and concept drift).",
}


def run(system: dict) -> dict:
    model, train_df, test_df, novel_df = (system[k] for k in ["model", "train_df", "test_df", "novel_df"])
    try:
        top = result_store.load_json("fairness_xai", "fairness_metrics").get("top_global_features", [])
    except result_store.ResultsNotFound:
        top = []
    psi_feat = psi_feature_name(top)

    baseline, train_scores = compute_baseline(model, train_df, test_df, psi_feat)
    t = triggers.thresholds(baseline)
    windows, groups, ks, comp = run_windows(model, train_df, test_df, novel_df, train_scores, psi_feat)

    # False-alarm control: same window size, pure resampling of the reference, no drift at all.
    from audit.drift_monitor.degradation import audit_window
    from audit.drift_monitor.drift import make_drifted_window
    ctrl_win, _ = make_drifted_window(test_df, novel_df, 0)
    ctrl_row, _, _ = audit_window(model, train_df, train_scores, ctrl_win, 0, psi_feat)
    ctrl_row.update(triggers.evaluate_window(ctrl_row, t))

    evals = pd.DataFrame([triggers.evaluate_window(r, t) for r in windows.to_dict("records")])
    windows = pd.concat([windows, evals], axis=1)

    base_row = {k: baseline[k] for k in ["accuracy", "precision", "recall", "f1", "selection_rate",
                                          "tier_accuracy", "critical_recall", "max_ks", "mean_ks", "psi",
                                          "psi_feature", "dpd", "eod"]}
    base_row.update({"window": 0, "novel_share": 0.0, "status": "BASELINE", "reasons": "",
                     "drift_flag": False, "fairness_flag": False, "performance_flag": False,
                     "review_flag": False})
    window_results = pd.concat([pd.DataFrame([base_row]), windows], ignore_index=True)

    base_groups = pd.DataFrame({
        "group": list(baseline["group_accuracy"]),
        "accuracy": list(baseline["group_accuracy"].values()),
        "selection_rate": [baseline["group_selection_rate"][g] for g in baseline["group_accuracy"]],
        "recall": [baseline["group_recall"][g] for g in baseline["group_accuracy"]],
        "count": [baseline["group_count"][g] for g in baseline["group_accuracy"]],
        "window": 0})
    group_results = pd.concat([base_groups, groups], ignore_index=True)

    # Most affected group: final-window accuracy vs that group's OWN baseline (the reference drift-audit method).
    last = groups[groups["window"] == config.N_DRIFT_WINDOWS].set_index("group")["accuracy"]
    base_acc = pd.Series(baseline["group_accuracy"])
    drop = (base_acc - last).dropna().sort_values(ascending=False)
    most_affected, most_drop = drop.index[0], float(drop.iloc[0])
    last_recall = groups[groups["window"] == config.N_DRIFT_WINDOWS].set_index("group")["recall"]
    recall_drop = (pd.Series(baseline["group_recall"]) - last_recall).dropna().sort_values(ascending=False)

    def first(flag):
        w = windows.loc[windows[flag], "window"]
        return int(w.min()) if not w.empty else None

    first_drift, first_fair, first_perf = first("drift_flag"), first("fairness_flag"), first("performance_flag")
    flagged = windows.loc[windows["review_flag"], "window"].astype(int).tolist()
    latest = windows.iloc[-1]
    action = triggers.governance_action(first_drift, first_fair, first_perf, most_affected)

    summary = {
        "baseline": baseline, "thresholds": t,
        "n_windows": config.N_DRIFT_WINDOWS, "window_size": config.WINDOW_SIZE,
        "current_window": int(latest["window"]),
        "current_status": latest["status"], "current_reasons": latest["reasons"].split("; ") if latest["reasons"] else [],
        "current_accuracy": float(latest["accuracy"]),
        "accuracy_degradation": float(baseline["accuracy"] - latest["accuracy"]),
        "max_ks_observed": float(windows["max_ks"].max()),
        "max_psi_observed": float(windows["psi"].max()),
        "current_dpd": float(latest["dpd"]), "current_eod": float(latest["eod"]),
        "first_drift_window": first_drift, "first_fairness_window": first_fair,
        "first_performance_window": first_perf,
        "first_flagged_window": min(flagged) if flagged else None,
        "flagged_windows": flagged, "n_flagged": len(flagged),
        "status_counts": windows["status"].value_counts().to_dict(),
        "most_affected_group": most_affected, "most_affected_accuracy_drop": most_drop,
        "group_accuracy_drop": drop.to_dict(),
        "group_recall_drop": recall_drop.to_dict(),
        "largest_recall_drop_group": recall_drop.index[0],
        "largest_recall_drop": float(recall_drop.iloc[0]),
        "baseline_critical_recall": baseline["critical_recall"],
        "final_critical_recall": float(latest["critical_recall"]),
        "governance_action": action,
        "control_window": {k: ctrl_row[k] for k in ["accuracy", "max_ks", "psi", "dpd", "eod", "status", "reasons"]},
        "psi_feature_name": psi_feat,
        "simulation": {
            "method": "Each window resamples the held-out test set (seeded RandomState(100+w)), raises the "
                      "minority protocol's share by SUBGROUP_SHIFT per window, draws a growing share of "
                      "records from KDDTest+ (later traffic with unseen attack types), and adds mild "
                      "measurement noise to rate features.",
            "subgroup_shift": config.SUBGROUP_SHIFT, "noise_scale_per_window": config.BASE_NOISE_SCALE,
            "novel_max_share": config.NOVEL_MAX_SHARE,
            "label": "SIMULATED deployment timeline built from real NSL-KDD records",
            "assumption": "Ground-truth labels for each window are assumed available after analyst "
                          "review (delayed labels), so accuracy and fairness can be recomputed.",
        },
        "theory": THEORY,
    }

    report = (
        "SENTINELAI — EXPERIMENT 7 AUDIT REPORT\n======================================\n"
        f"Task: selection of incidents for immediate investigation (HIGH/CRITICAL) on NSL-KDD\n"
        f"Audit grouping: {config.AUDIT_GROUP_DESCRIPTION}\n\n"
        f"Baseline accuracy: {baseline['accuracy']:.3f}\nBaseline DPD: {baseline['dpd']:.3f}\n"
        f"Baseline EOD: {baseline['eod']:.3f}\nBaseline max KS: {baseline['max_ks']:.3f}\n"
        f"Baseline PSI (score): {baseline['psi']:.3f}\n\nThresholds (baseline-relative):\n"
        f"  Drift (max KS) > {t['ks']['review']:.3f}; PSI > {t['psi']['review']:.3f}\n"
        f"  DPD > {t['dpd']['review']:.3f}; EOD > {t['eod']['review']:.3f}\n"
        f"  Accuracy < {t['accuracy']['review']:.3f}\n\n"
        f"First drift window: {first_drift}\nFirst fairness breach: {first_fair}\n"
        f"First performance breach: {first_perf}\n"
        f"Most affected group: {most_affected} (accuracy dropped {most_drop:.3f} vs its own baseline)\n"
        f"Windows flagged for human review: {flagged}\n\nGovernance recommendation:\n{action}\n")

    result_store.save_json(EXP, "summary", summary)
    result_store.save_json(EXP, "thresholds", t)
    result_store.save_csv(EXP, "window_results", window_results)
    result_store.save_csv(EXP, "group_window_results", group_results)
    result_store.save_csv(EXP, "drift_results", ks)
    result_store.save_csv(EXP, "window_composition", comp)
    result_store.save_csv(EXP, "comparison_table", window_results[
        ["window", "accuracy", "dpd", "eod", "max_ks", "mean_ks", "psi", "drift_flag",
         "fairness_flag", "performance_flag", "review_flag", "status"]])
    result_store.save_text(EXP, "audit_report.txt", report)
    result_store.mark_complete(EXP, ["summary.json", "thresholds.json", "window_results.csv",
                                     "group_window_results.csv", "drift_results.csv",
                                     "window_composition.csv", "comparison_table.csv", "audit_report.txt"])
    return summary
