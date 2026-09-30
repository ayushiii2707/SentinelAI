"""Final integrated audit report (JSON + TXT + CSV). Every sentence is built from stored results."""
from datetime import datetime, timezone

import pandas as pd

import config
from core import result_store


def _load():
    L = result_store.load_json
    return {
        "system": L("pipeline", "system_info"), "model": L("pipeline", "model_metadata"),
        "cmp": result_store.load_csv("pipeline", "model_comparison"),
        "e1": L("ethics_scorecard", "summary"), "e1_dims": result_store.load_csv("ethics_scorecard", "ethics_dimensions"),
        "e2": L("data_integrity", "summary"), "e2_ind": result_store.load_csv("data_integrity", "indicators"),
        "e3": L("threat_surface", "summary"), "e4": L("procurement_audit", "summary"),
        "e5": L("fairness_xai", "fairness_metrics"),
        "e5_tier": result_store.load_csv("fairness_xai", "per_tier_metrics").set_index("tier"),
        "e6": L("risk_impact", "summary"), "e6_reg": result_store.load_csv("risk_impact", "risk_register"),
        "e7": L("drift_monitor", "summary"),
    }


def deployment_status(r) -> dict:
    baseline_ok = r["e5"]["overall_selection"]["accuracy"] >= config.ETHICS_TOLERANCES["min_selection_accuracy"]
    drift_review = r["e7"]["current_status"] == "HUMAN REVIEW REQUIRED"
    residual_critical = r["e6"]["highest_residual_severity"] == "Critical"
    if not baseline_ok or residual_critical:
        status = "NOT READY FOR DEPLOYMENT"
        why = "Baseline performance or residual risk does not meet the documented criteria."
    elif drift_review:
        status = "CONDITIONAL — HUMAN-IN-THE-LOOP DECISION SUPPORT ONLY; RETRAIN BEFORE USE ON DRIFTED TRAFFIC"
        why = (f"The model performs well on data like its training data, but the drift audit ended in "
               f"'{r['e7']['current_status']}' (flagged windows {r['e7']['flagged_windows']}).")
    else:
        status = "APPROVED — HUMAN-IN-THE-LOOP DECISION SUPPORT WITH CONTINUOUS MONITORING"
        why = "Baseline criteria met and no degradation trigger active."
    return {"status": status, "reason": why}


def build() -> dict:
    r = _load()
    s, e2, e3, e4, e5, e6, e7 = r["system"], r["e2"], r["e3"], r["e4"], r["e5"], r["e6"], r["e7"]
    sel, fair = e5["overall_selection"], e5["fairness"]
    crit = r["e5_tier"].loc["CRITICAL"]
    dep = deployment_status(r)
    reg = r["e6_reg"]
    top_risks = reg.sort_values("risk_score", ascending=False).head(5)

    cross = [
        f"DATA -> MODEL: Data Integrity found CRITICAL incidents are only {e2['critical_share_pct']:.2f}% of the data "
        f"(imbalance {e2['imbalance_ratio']:.0f}x); Fairness & Explainability measured CRITICAL recall {crit['recall']:.3f}; "
        f"Data Integrity's {e2['mitigation']['best_critical_recall_variant'].replace('_', ' ')} raised it to "
        f"{e2['mitigation']['best_critical_recall']:.3f} at a tier-accuracy cost of "
        f"{e2['mitigation']['baseline_tier_accuracy'] - e2['mitigation']['best_tier_accuracy']:.3f}.",
        f"DATA -> DEPLOYMENT: Data Integrity found {len(e2['novel_only_attacks'])} attack types in later traffic that never "
        f"appear in training; Drift Monitor shows selection accuracy falling from {e7['baseline']['accuracy']:.3f} to "
        f"{e7['current_accuracy']:.3f} and '{e7['largest_recall_drop_group']}' recall dropping by "
        f"{e7['largest_recall_drop']:.2f} as that traffic grows.",
        f"MODEL -> FAIRNESS: DPD {fair['demographic_parity_difference']:.3f} looks large, but a perfect model would "
        f"have {e5['label_base_rate_dpd']:.3f} (Data Integrity's group-by-priority dependence, Cramér's V "
        f"{e2['independence_test']['cramers_v']:.2f}); EOD {fair['equalized_odds_difference']:.3f} shows errors "
        f"were balanced at deployment. Under drift EOD reached {e7['current_eod']:.3f} (Drift Monitor).",
        f"SECURITY -> MODEL: Threat Surface links social-engineering success to R2L intrusions; the model ranks "
        f"{e3['r2l_critical_in_distribution_pct']:.0f}% of in-distribution R2L incidents CRITICAL but only "
        f"{e3['r2l_critical_later_pct']:.0f}% on later traffic.",
        "SECURITY -> HUMAN OVERSIGHT: Threat Surface scenario DF-08 shows the human override itself can be attacked "
        "by an impersonated SOC lead, so Drift Monitor's human-review trigger must be paired with protected overrides.",
        f"RECOMMENDATIONS -> GOVERNANCE: Procurement AI Audit ({e4['mode_label']}) verdict '{e4['cost_bias_indicator']['verdict']}' "
        f"feeds Risk & Impact risk R08.",
        f"GOVERNANCE -> DEPLOYMENT: Risk & Impact rates overall governance risk '{e6['overall_governance_risk']}' "
        f"({e6['critical_risks']} Critical, {e6['high_risks']} High); {e6['measured_likelihoods']} of "
        f"{e6['total_risks']} likelihoods come from measured results of the other audit modules.",
    ]
    mitigations = list(dict.fromkeys(
        [e7["governance_action"]] + top_risks["mitigation"].tolist()
        + r["e1_dims"].loc[r["e1_dims"]["risk_level"] != "Low", "mitigation"].tolist()))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "1_executive_summary": (
            f"{config.PROJECT_NAME} ranks cybersecurity incidents (LOW-CRITICAL) for human SOC analysts. On data "
            f"resembling its training data it is accurate (selection accuracy {sel['accuracy']:.3f}, F1 {sel['f1']:.3f}) "
            f"with balanced error rates across protocol segments (EOD {fair['equalized_odds_difference']:.3f}). "
            f"The audit's main finding is fragility: in a simulated deployment timeline with newer traffic, "
            f"{e7['n_flagged']} of {e7['n_windows']} windows required human review, first at window "
            f"{e7['first_flagged_window']}. Deployment status: {dep['status']}."),
        "2_system_description": {"purpose": "Defensive decision support: prioritise incidents for human investigation.",
                                 "autonomy": s["autonomy_mode"], "decision_owner": s["decision_owner"],
                                 "automated_actions": s["automated_actions_enabled"]},
        "3_dataset": {"name": s["dataset"]["name"], "source": s["dataset"]["source"],
                      "license": s["dataset"]["license"], "citation": s["dataset"]["citation"],
                      "incidents": s["total_incidents"], "later_collection_rows": s["novel_rows"],
                      "audit_group": s["audit_group_description"]},
        "4_model": {"model": s["model"], "selection_accuracy": sel["accuracy"], "precision": sel["precision"],
                    "recall": sel["recall"], "f1": sel["f1"], "tier_accuracy": e5["tier"]["accuracy"],
                    "tier_macro_f1": e5["tier"]["macro_f1"], "critical_recall": float(crit["recall"]),
                    "comparison": r["cmp"].to_dict("records")},
        "5_ethics_scorecard": {"dimensions": r["e1_dims"][["category", "status", "risk_level", "key_evidence"]].to_dict("records"),
                                  "failed_checks": r["e1"]["high_risk_issues"]},
        "6_data_integrity": {"indicators_flagged": f"{e2['indicators_flagged']} / {e2['indicators_total']}",
                                        "flagged": r["e2_ind"].loc[r["e2_ind"]["flagged"], "interpretation"].tolist(),
                                        "mitigation": e2["mitigation"], "note": e2["note"]},
        "7_threat_surface": {k: e3[k] for k in ["scenarios_evaluated", "high_risk_scenarios", "average_risk",
                                                        "highest_risk_scenario", "mitigation_coverage_pct",
                                                        "r2l_critical_in_distribution_pct", "r2l_critical_later_pct",
                                                        "scope_note"]},
        "8_procurement_ai_audit": {"mode": e4["mode_label"], "is_real_llm": e4["is_real_llm"],
                                         "trials": e4["trials"], "high_cost_pct": e4["high_cost_pct"],
                                         "low_cost_pct": e4["low_cost_pct"], "avg_selected_cost": e4["avg_selected_cost"],
                                         "verdict": e4["cost_bias_indicator"]["verdict"]},
        "9_fairness_and_explainability": {"dpd": fair["demographic_parity_difference"],
                                        "eod": fair["equalized_odds_difference"],
                                        "perfect_model_dpd": e5["label_base_rate_dpd"],
                                        "fairness_status": e5["fairness_status"], "note": e5["fairness_status_note"],
                                        "top_features": e5["top_global_features"]},
        "10_risk_and_impact": {"stakeholders": e6["stakeholders"], "risks": e6["total_risks"],
                                   "overall_governance_risk": e6["overall_governance_risk"],
                                   "governance_status": e6["governance_status"]},
        "11_drift_monitor": {"baseline_accuracy": e7["baseline"]["accuracy"], "final_accuracy": e7["current_accuracy"],
                                  "max_ks": e7["max_ks_observed"], "max_psi": e7["max_psi_observed"],
                                  "final_dpd": e7["current_dpd"], "final_eod": e7["current_eod"],
                                  "first_drift_window": e7["first_drift_window"],
                                  "first_fairness_breach": e7["first_fairness_window"],
                                  "first_performance_breach": e7["first_performance_window"],
                                  "most_affected_group": e7["most_affected_group"],
                                  "most_affected_accuracy_drop": e7["most_affected_accuracy_drop"],
                                  "flagged_windows": e7["flagged_windows"],
                                  "control_window_status": e7["control_window"]["status"],
                                  "simulation_label": e7["simulation"]["label"]},
        "12_cross_module_findings": cross,
        "13_major_risks": top_risks[["risk_id", "risk", "risk_score", "severity", "likelihood_basis"]].to_dict("records"),
        "14_mitigation": mitigations,
        "15_human_oversight_requirements": [
            "Every HIGH/CRITICAL ranking is reviewed by a SOC analyst before action (human-in-the-loop).",
            "Down-ranking or closing a CRITICAL incident requires a second analyst (protects against DF-08).",
            f"When the Drift Monitor trigger reports 'HUMAN REVIEW REQUIRED', automatic ranking is treated as advisory only "
            f"until retraining and re-audit. Current status: {e7['current_status']}.",
            "Governance thresholds and this audit are re-run for every model release and every data refresh.",
        ],
        "16_deployment_recommendation": dep,
    }
    return report


def to_text(rep: dict) -> str:
    lines = [config.PROJECT_TITLE, "=" * 80, f"Generated: {rep['generated_at']}", ""]
    for key, val in rep.items():
        if key == "generated_at":
            continue
        num, title = key.split("_", 1)
        lines += [f"{num}. {title.replace('_', ' ').upper()}", "-" * 60]
        if isinstance(val, str):
            lines.append(val)
        elif isinstance(val, list):
            for item in val:
                lines.append("  - " + (", ".join(f"{k}: {v}" for k, v in item.items()) if isinstance(item, dict) else str(item)))
        elif isinstance(val, dict):
            for k, v in val.items():
                if isinstance(v, list):
                    lines.append(f"  {k}:")
                    for item in v:
                        lines.append("    - " + (", ".join(f"{a}: {b}" for a, b in item.items()) if isinstance(item, dict) else str(item)))
                elif isinstance(v, float):
                    lines.append(f"  {k}: {v:.4f}")
                else:
                    lines.append(f"  {k}: {v}")
        lines.append("")
    return "\n".join(lines)


def to_rows(rep: dict) -> pd.DataFrame:
    rows = []
    for key, val in rep.items():
        if isinstance(val, dict):
            for k, v in val.items():
                rows.append({"section": key, "item": k, "value": v if not isinstance(v, (list, dict)) else str(v)})
        elif isinstance(val, list):
            for i, v in enumerate(val, 1):
                rows.append({"section": key, "item": i, "value": str(v)})
        else:
            rows.append({"section": key, "item": "", "value": val})
    return pd.DataFrame(rows)


def generate() -> dict:
    rep = build()
    result_store.save_json("final_audit", "audit_report", rep)
    result_store.save_text("final_audit", "audit_report.txt", to_text(rep))
    result_store.save_csv("final_audit", "audit_report", to_rows(rep))
    result_store.mark_complete("final_audit", ["audit_report.json", "audit_report.txt", "audit_report.csv"])
    return rep
