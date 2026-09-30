"""Risk & Impact runner: gather evidence from other experiments -> risk register -> governance."""
import pandas as pd

import config
from core import result_store
from audit.risk_impact.governance import (governance_status,
                                                                    principle_mapping,
                                                                    stakeholders_table)
from audit.risk_impact.risks import build_register

EXP = "risk_impact"


def gather_evidence() -> dict:
    e2 = result_store.load_json("data_integrity", "summary")
    e3 = result_store.load_json("threat_surface", "summary")
    e4 = result_store.load_json("procurement_audit", "summary")
    e5 = result_store.load_json("fairness_xai", "fairness_metrics")
    e7 = result_store.load_json("drift_monitor", "summary")
    tiers = result_store.load_csv("fairness_xai", "per_tier_metrics").set_index("tier")
    windows = result_store.load_csv("drift_monitor", "window_results")
    w = windows[windows["window"] > 0]
    return {
        "tier_error_rate": 1 - e5["tier"]["accuracy"],
        "critical_miss_rate": 1 - float(tiers.loc["CRITICAL", "recall"]),
        "selection_fpr": e5["overall_selection"]["false_positive_rate"],
        "imbalance_ratio": e2["imbalance_ratio"], "bias_flags": e2["indicators_flagged"],
        "bias_total": e2["indicators_total"],
        "fairness_flag_fraction": float(w["fairness_flag"].mean()),
        "drift_or_perf_fraction": float((w["drift_flag"] | w["performance_flag"]).mean()),
        "accuracy_drop": e7["accuracy_degradation"], "baseline_eod": e7["baseline"]["eod"],
        "deepfake_avg_likelihood": e3["average_likelihood"], "deepfake_scenarios": e3["scenarios_evaluated"],
        "r2l_critical_later_pct": e3["r2l_critical_later_pct"],
        "cost_bias_verdict": e4["cost_bias_indicator"]["verdict"],
        "explained_incidents": e5["explainability"]["explained_incidents"],
        "mitigation_variant": e2["mitigation"]["best_critical_recall_variant"],
        "baseline_critical_recall": e2["mitigation"]["baseline_critical_recall"],
        "mitigated_critical_recall": e2["mitigation"]["best_critical_recall"],
    }


def run(system: dict = None) -> dict:
    evidence = gather_evidence()
    register = pd.DataFrame(build_register(evidence)).sort_values("risk_score", ascending=False)
    stakeholders = stakeholders_table()
    gov = governance_status(register)
    summary = {
        "stakeholders": int(len(stakeholders)), "total_risks": int(len(register)),
        "severity_counts": register["severity"].value_counts().to_dict(),
        "residual_severity_counts": register["residual_severity"].value_counts().to_dict(),
        "high_risks": int((register["severity"] == "High").sum()),
        "critical_risks": int((register["severity"] == "Critical").sum()),
        "mitigation_actions": int(register["mitigation"].nunique()),
        "measured_likelihoods": int(register["likelihood_basis"].str.startswith("measured").sum()),
        "top_risk": register.iloc[0]["risk"], "top_risk_score": int(register.iloc[0]["risk_score"]),
        "evidence_used": evidence, **gov,
        "scale": {"likelihood": "1 rare - 5 almost certain", "impact": "1 negligible - 5 severe",
                  "score": "likelihood x impact (1-25)", "bands": config.SEVERITY_BANDS},
    }
    result_store.save_csv(EXP, "risk_register", register)
    result_store.save_csv(EXP, "stakeholders", stakeholders)
    result_store.save_csv(EXP, "unesco_mapping", principle_mapping(register, "unesco_principles"))
    result_store.save_csv(EXP, "ieee_mapping", principle_mapping(register, "ieee_principles"))
    result_store.save_json(EXP, "summary", summary)
    result_store.mark_complete(EXP, ["risk_register.csv", "stakeholders.csv", "unesco_mapping.csv",
                                     "ieee_mapping.csv", "summary.json"])
    return summary
