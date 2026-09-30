"""Threat Surface - score scenarios and link them to measured SentinelAI behaviour.

Risk = likelihood x impact (1-25), severity bands from config (same bands as Risk & Impact).
Residual risk = max(1, likelihood - control_strength) x impact.

Evidence link: social-engineering success typically surfaces in network data as remote-to-local
(R2L) activity. We therefore measure how often the deployed model ranks R2L incidents as CRITICAL,
both in-distribution and on the later KDDTest+ collection. This does NOT measure deepfake
detection (the model never sees media) — it measures whether the downstream intrusion is caught.
"""
import numpy as np
import pandas as pd

import config


def score_scenarios(scenarios: list) -> pd.DataFrame:
    rows = []
    for s in scenarios:
        risk = s["likelihood"] * s["impact"]
        res_l = max(1, s["likelihood"] - s["control_strength"])
        residual = res_l * s["impact"]
        rows.append({**{k: v for k, v in s.items() if k != "detection_controls"},
                     "detection_controls": "; ".join(s["detection_controls"]),
                     "risk": risk, "severity": config.severity_for(risk),
                     "residual_likelihood": res_l, "residual_risk": residual,
                     "residual_severity": config.severity_for(residual)})
    return pd.DataFrame(rows).sort_values("risk", ascending=False)


def r2l_detection_evidence(model, test_df: pd.DataFrame, novel_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, df in [("In-distribution test set", test_df), ("Later collection (KDDTest+)", novel_df)]:
        r2l = df[df["attack_category"] == "R2L"]
        pred = model.predict(r2l)
        rows.append({"dataset": name, "r2l_incidents": int(len(r2l)),
                     "ranked_critical_pct": float(100 * np.mean(pred == "CRITICAL")),
                     "ranked_high_or_critical_pct": float(100 * np.mean(np.isin(pred, config.SELECTED_TIERS))),
                     "ranked_low_pct": float(100 * np.mean(pred == "LOW"))})
    return pd.DataFrame(rows)


def summarise(scored: pd.DataFrame, evidence: pd.DataFrame) -> dict:
    high = scored["severity"].isin(["High", "Critical"])
    covered = scored["residual_severity"].isin(["Low", "Moderate"])
    top = scored.iloc[0]
    ev = evidence.set_index("dataset")
    return {
        "scenarios_evaluated": int(len(scored)),
        "high_risk_scenarios": int(high.sum()),
        "critical_scenarios": int((scored["severity"] == "Critical").sum()),
        "average_risk": float(scored["risk"].mean()),
        "average_residual_risk": float(scored["residual_risk"].mean()),
        "average_likelihood": float(scored["likelihood"].mean()),
        "highest_risk_scenario": top["scenario"], "highest_risk_score": int(top["risk"]),
        "mitigation_coverage_pct": float(100 * covered.mean()),
        "mitigation_coverage_definition": "share of scenarios whose residual severity is Low/Moderate "
                                          "after the listed controls",
        "residual_high_or_critical": scored.loc[~covered, "scenario"].tolist(),
        "r2l_critical_in_distribution_pct": float(ev.iloc[0]["ranked_critical_pct"]),
        "r2l_critical_later_pct": float(ev.iloc[1]["ranked_critical_pct"]),
        "r2l_low_later_pct": float(ev.iloc[1]["ranked_low_pct"]),
        "scope_note": "Defensive vulnerability assessment only. No synthetic media is generated. "
                      "SentinelAI analyses network flows and cannot detect deepfake media itself; "
                      "media-level controls are procedural and forensic.",
    }
